# ARIADNE · 核心逻辑（纯逻辑层，不碰界面）
# 目标运行时：MAS 0.12.x / Ren'Py 6.99 / Python 2.7
# 设计原则：线程里绝不碰 renpy / persistent，只改一个普通 dict；主线程轮询。

init -20 python:
    import os, io, json, threading, time

    try:
        import ssl as ar_ssl
    except ImportError:
        ar_ssl = None

    try:
        from urllib2 import Request as _ar_Request, urlopen as _ar_urlopen
    except ImportError:
        from urllib.request import Request as _ar_Request, urlopen as _ar_urlopen

    ARIADNE_VERSION = "1.0.3"
    ARIADNE_DIR = os.path.join(config.basedir, "game", "Submods", "ARIADNE")
    # 配置和日志不放游戏目录：子模组升级/重装会整目录覆盖，放这儿会被连根拔掉
    ARIADNE_DATA = os.path.join(config.savedir, "ariadne")
    ARIADNE_CFG_PATH = os.path.join(ARIADNE_DATA, "ariadne_config.json")
    ARIADNE_LOG_PATH = os.path.join(ARIADNE_DATA, "ariadne_log.txt")
    ARIADNE_OLD_CFG = os.path.join(ARIADNE_DIR, "ariadne_config.json")
    ARIADNE_CACERT = os.path.join(ARIADNE_DIR, "cacert.pem")
    # 跨启动的对话记忆（本地文件，不依赖 persistent）
    ARIADNE_MEM_PATH = os.path.join(ARIADNE_DATA, "ariadne_memory.json")
    AR_MEM_MAX = 240

    # 窗口图标：Ren'Py 只认 game 相对路径
    try:
        config.window_icon = "Submods/ARIADNE/ui/icon.png"
    except Exception:
        pass

    # 常用服务商的地址和候选模型（玩家也能全部手填）
    # 模型名一律用服务商文档里的原名，不加厂商前缀
    AR_PROVIDERS = [
        (u"DeepSeek", u"https://api.deepseek.com/v1", [u"deepseek-flash", u"deepseek-v4-pro"]),
        (u"Kimi", u"https://api.moonshot.cn/v1", [u"moonshot-v1-8k", u"moonshot-v1-32k"]),
        (u"通义", u"https://dashscope.aliyuncs.com/compatible-mode/v1", [u"qwen-plus", u"qwen-turbo", u"qwen-max"]),
        (u"智谱", u"https://open.bigmodel.cn/api/paas/v4", [u"glm-4-flash", u"glm-4-plus"]),
        (u"硅基流动", u"https://api.siliconflow.cn/v1", [u"Qwen/Qwen2.5-7B-Instruct", u"THUDM/glm-4-9b-chat"]),
        (u"OpenAI", u"https://api.openai.com/v1", [u"gpt-4o-mini", u"gpt-4o"]),
        (u"OpenRouter", u"https://openrouter.ai/api/v1", [u"openai/gpt-4o-mini", u"anthropic/claude-3.5-haiku"]),
        (u"Ollama 本地", u"http://127.0.0.1:11434/v1", [u"qwen2.5:7b", u"llama3.1:8b", u"gemma2:9b"]),
        (u"LM Studio 本地", u"http://127.0.0.1:1234/v1", [u"qwen2.5-7b-instruct", u"local-model"]),
        (u"自定义", u"", []),
    ]

    # 界面英文标签（只用于显示，配置里存的仍是上面那些原名）
    AR_PROVIDER_EN = {
        u"通义": u"Qwen (DashScope)",
        u"智谱": u"Zhipu",
        u"硅基流动": u"SiliconFlow",
        u"Ollama 本地": u"Ollama (local)",
        u"LM Studio 本地": u"LM Studio (local)",
        u"自定义": u"Custom",
    }
    AR_TONE_LABEL_EN = {u"原作向": u"Canon", u"温和": u"Gentle", u"活泼": u"Lively"}

    AR_DEFAULT_CFG = {
        u"api_base": u"https://api.deepseek.com/v1",
        u"api_key": u"",
        u"model": u"deepseek-flash",
        u"timeout": 45,
        u"max_reply_chars": 260,
        u"max_tokens": 600,
        u"history_turns": 6,
        u"auto_emotion": True,
        u"enable_affection": True,
        u"verify_ssl": True,
        u"tone": u"原作向",
        u"reasoning_effort": u"high",
        u"weather_city": u"",
        u"weather_source": u"real",
        u"weather_follow": True,
        # zh = 中文（配 MAS 汉化版）；en = English（配原版英文 MAS）
        u"language": u"zh",
        # 主模型挂了自动换这个（空 = 不启用）
        u"fallback_model": u"",
        # ui = 她跟着界面语言说话；zh / en = 强制
        u"reply_language": u"ui",
    }

    def ar_lang(cfg=None):
        """当前对话语言：zh / en。配置里写错就回退中文。"""
        try:
            c = cfg if cfg is not None else ar_cfg()
            v = u"%s" % (c.get("language", u"zh"),)
        except Exception:
            return u"zh"
        return u"en" if v.strip().lower().startswith(u"en") else u"zh"

    # 面板每帧都会问语言，别每次都去读配置文件
    ar_lang_cache = {"v": None}

    def ar_lang_cached():
        if ar_lang_cache["v"] is None:
            ar_lang_cache["v"] = ar_lang()
        return ar_lang_cache["v"]

    def ar_lang_reset():
        ar_lang_cache["v"] = None

    def ar_t(zh, en):
        """界面文案：中文 / English 二选一"""
        return en if ar_lang_cached() == u"en" else zh

    def ar_reply_lang(cfg=None):
        """她说什么语言。ui = 跟界面走（默认）；zh / en = 强制，方便界面中文但她回英文。"""
        try:
            c = cfg if cfg is not None else ar_cfg()
            v = (u"%s" % (c.get("reply_language", u"ui"),)).strip().lower()
        except Exception:
            return u"zh"
        if v in (u"zh", u"en"):
            return v
        return ar_lang(c)

    def ar_sync_topic_lang():
        """切语言后同步已注册的话题标题（下次打开话题列表就能看到）"""
        try:
            for _e in persistent.event_database:
                if getattr(_e, "eventlabel", None) == "ariadne_chat":
                    _e.prompt = ar_t(u"和莫妮卡聊天（AI）", u"Chat with Monika (AI)")
            renpy.save_persistent()
            ar_log(u"话题标题已同步为 %s" % (ar_lang_cached(),))
            return True
        except Exception as _e2:
            ar_log(u"同步话题标题失败: %r" % (_e2,))
            return False

    # 线程只读写的运行时状态
    ar_rt = {"busy": False, "reply": None, "error": None, "raw": None, "cancelled": False, "used_fallback": False}

    # ---------------------------------------------------- 本次开机的用量（只在本进程内累加）
    # 余额只能看到还剩多少，看不到聊一次掉多少，调压缩/长度策略时没有参照物。
    ar_usage = {"calls": 0, "fail": 0, "prompt": 0, "completion": 0, "reason": 0}

    def ar_usage_track(u_):
        try:
            u_ = u_ or {}
            ar_usage["calls"] += 1
            ar_usage["prompt"] += int(u_.get("prompt_tokens") or 0)
            ar_usage["completion"] += int(u_.get("completion_tokens") or 0)
            det = (u_.get("completion_tokens_details") or {})
            ar_usage["reason"] += int(det.get("reasoning_tokens") or 0)
        except Exception:
            pass

    def ar_usage_reset():
        for k in ar_usage:
            ar_usage[k] = 0
        ar_log(u"用量统计已清零")

    def ar_knum(n):
        try:
            return u"%s" % format(int(n or 0), u",")
        except Exception:
            return u"%s" % (n,)

    def ar_usage_line():
        n = ar_usage.get("calls", 0)
        if not n:
            return ar_t(u"这次开机还没发过请求", u"No requests yet this session")
        return ar_t(
            u"本次 %d 次请求 · 输入 %s · 输出 %s（思考 %s）· 失败 %d 次" % (
                n, ar_knum(ar_usage["prompt"]), ar_knum(ar_usage["completion"]),
                ar_knum(ar_usage["reason"]), ar_usage.get("fail", 0)),
            u"%d requests · in %s · out %s (reasoning %s) · %d failed" % (
                n, ar_knum(ar_usage["prompt"]), ar_knum(ar_usage["completion"]),
                ar_knum(ar_usage["reason"]), ar_usage.get("fail", 0)))

    def ar_cancel():
        """玩家在等待时按「算了」：标记作废，界面立刻放行（后台请求跑完即丢，不影响下次）"""
        ar_rt["cancelled"] = True
        ar_log(u"玩家点了「算了」，本次回复作废")

    # ------------------------------------------------------------------ 日志
    def ar_log(msg):
        try:
            if not os.path.isdir(ARIADNE_DATA):
                os.makedirs(ARIADNE_DATA)
            f = io.open(ARIADNE_LOG_PATH, "a", encoding="utf-8")
            f.write(u"[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), u"%s" % (msg,)))
            f.close()
        except Exception:
            pass

    # ------------------------------------------------------------------ 配置
    def ar_cfg():
        cfg = dict(AR_DEFAULT_CFG)
        try:
            if not os.path.exists(ARIADNE_CFG_PATH):
                return cfg
            f = io.open(ARIADNE_CFG_PATH, "r", encoding="utf-8")
            txt = f.read()
            f.close()
        except Exception as e:
            ar_log(u"读配置文件失败: %r" % (e,))
            return cfg

        # 1) 先走标准 JSON 解析
        try:
            data = json.loads(txt)
            if isinstance(data, dict) and data:
                for k in cfg.keys():
                    if k in data:
                        cfg[k] = data[k]
        except Exception as e:
            ar_log(u"JSON 解析失败: %r" % (e,))

        # 2) 拿不到 Key 就逐行兜底（老引擎上 JSON 这条路不一定可靠）
        if not cfg.get("api_key"):
            import re as _re
            for k in list(cfg.keys()):
                try:
                    m = _re.search(u'"%s"\\s*:\\s*"([^"]*)"' % (k,), txt)
                    if m:
                        cfg[k] = m.group(1)
                        continue
                    m = _re.search(u'"%s"\\s*:\\s*(true|false|-?[0-9]+)' % (k,), txt)
                    if m:
                        v = m.group(1)
                        if v == u"true":
                            cfg[k] = True
                        elif v == u"false":
                            cfg[k] = False
                        else:
                            try:
                                cfg[k] = int(v)
                            except Exception:
                                pass
                except Exception:
                    pass
            ar_log(u"逐行解析: key_len=%d" % len(cfg.get("api_key") or u""))

        # 老模型名兜底：DeepSeek 现在只认 deepseek-flash / deepseek-v4-pro
        try:
            base_l = (cfg.get("api_base") or u"").lower()
            if u"deepseek" in base_l:
                if cfg.get("model") == u"deepseek-chat":
                    cfg["model"] = u"deepseek-flash"
                elif cfg.get("model") == u"deepseek-reasoner":
                    cfg["model"] = u"deepseek-v4-pro"
        except Exception:
            pass
        return cfg

    def ar_cfg_save(cfg):
        try:
            if not os.path.isdir(ARIADNE_DATA):
                os.makedirs(ARIADNE_DATA)
            f = io.open(ARIADNE_CFG_PATH, "w", encoding="utf-8")
            f.write(json.dumps(cfg, ensure_ascii=False, indent=2, sort_keys=True))
            f.close()
            try:
                ar_lang_reset()
            except Exception:
                pass
            return True
        except Exception as e:
            ar_log(u"写配置失败: %r" % (e,))
            return False

    def ar_migrate_cfg():
        """把老位置（游戏目录里）的配置搬到存档目录，只搬一次"""
        try:
            if os.path.exists(ARIADNE_CFG_PATH):
                return
            if not os.path.exists(ARIADNE_OLD_CFG):
                return
            if not os.path.isdir(ARIADNE_DATA):
                os.makedirs(ARIADNE_DATA)
            f = io.open(ARIADNE_OLD_CFG, "rb")
            data = f.read()
            f.close()
            f = io.open(ARIADNE_CFG_PATH, "wb")
            f.write(data)
            f.close()
            ar_log(u"已把配置从游戏目录搬到存档目录: %s" % ARIADNE_CFG_PATH)
        except Exception as e:
            ar_log(u"搬配置失败: %r" % (e,))

    def ar_is_local(base):
        """本地跑的服务（Ollama / LM Studio）不要求 Key"""
        b = (u"%s" % (base or u"",)).lower()
        return (u"127.0.0.1" in b) or (u"localhost" in b) or (u"0.0.0.0" in b)

    # ------------------------------------------------- 模型能力表
    # 数据来源：GET https://api.deepseek.com/models（2026-12 实测）
    # + https://api-docs.deepseek.com/zh-cn/api/create-chat-completion
    # ctx=上下文上限 out=单次输出上限 effort=支持的思考档位 vision=能不能看图
    AR_MODEL_INFO = {
        u"deepseek-flash": {
            "ctx": 1048576, "out": 393216, "vision": True,
            "effort": ["low", "high", "max"], "default_effort": "high",
            "note": u"1M 上下文，能看图，便宜快",
            "note_en": u"1M context, reads images, cheap and quick",
        },
        u"deepseek-v4-flash": {
            "ctx": 1048576, "out": 393216, "vision": True,
            "effort": ["low", "high", "max"], "default_effort": "high",
            "note": u"deepseek-flash 的别名写法",
            "note_en": u"an alias for deepseek-flash",
        },
        u"deepseek-v4-pro": {
            "ctx": 1048576, "out": 393216, "vision": False,
            "effort": ["low", "high", "max"], "default_effort": "high",
            "note": u"1M 上下文，纯文本，台词更细腻但更慢更贵",
            "note_en": u"1M context, text only, finer lines but slower and pricier",
        },
    }

    def ar_model_info(model):
        return AR_MODEL_INFO.get(u"%s" % (model or u"",), None)

    def ar_model_note(model):
        info = ar_model_info(model)
        _en = (ar_lang_cached() == u"en")
        if not info:
            if _en:
                return u"Unregistered model - generic params, no thinking switch sent"
            return u"未登记的模型：按通用参数发，思考开关不发送"
        bits = []
        if info.get("ctx"):
            k = u"%dK" % (info["ctx"] // 1024,)
            bits.append((u"context %s" % k) if _en else (u"上下文 %s" % k))
        if info.get("out"):
            k = u"%dK" % (info["out"] // 1024,)
            bits.append((u"output %s" % k) if _en else (u"单次输出 %s" % k))
        if _en:
            bits.append(u"vision" if info.get("vision") else u"text only")
        else:
            bits.append(u"看图" if info.get("vision") else u"纯文本")
        if info.get("effort"):
            bits.append((u"thinking " + u"/".join(info["effort"])) if _en
                        else (u"思考档位 " + u"/".join(info["effort"])))
        if _en:
            note = info.get("note_en") or u""
            return u" · ".join(bits) + (u" - " + note if note else u"")
        note = info.get("note") or u""
        return u" · ".join(bits) + (u" — " + note if note else u"")

    def ar_effort_levels(model=None, cfg=None):
        cfg = cfg or ar_cfg()
        model = model or cfg.get("model")
        info = ar_model_info(model)
        if info and info.get("effort"):
            return list(info["effort"])
        return ["low", "high", "max"]

    def ar_model_supports_thinking(cfg):
        """只有 DeepSeek 这一系认 thinking / reasoning_effort，别家发了会 400"""
        return u"deepseek" in (u"%s" % (cfg.get("api_base") or u"",)).lower()

    def ar_configured(cfg):
        cfg = cfg or ar_cfg()
        if not cfg.get("api_base") or not cfg.get("model"):
            return False
        return bool(cfg.get("api_key")) or ar_is_local(cfg.get("api_base"))

    # ------------------------------------------------------- Ren'Py 文本清洗
    def ar_clean(text):
        # 方括号会被当插值、花括号会被当文本标签，显示前统一换全角
        if text is None:
            return u""
        t = u"%s" % (text,)
        for pair in ((u"[", u"［"), (u"]", u"］"), (u"{", u"｛"), (u"}", u"｝")):
            t = t.replace(pair[0], pair[1])
        return t

    # --------------------------------------------------------- 情绪 → 表情
    AR_HEADS = (
        u"eua", u"eub", u"euc", u"eud", u"eka", u"ekc", u"ekd", u"esc", u"esd",
        u"hua", u"hub", u"hkb", u"lka", u"lkb", u"lkc", u"lkd", u"dsc", u"dsd",
    )

    AR_EMO_MAP = {
        u"neutral": u"1eua", u"normal": u"1eua", u"calm": u"1eua", u"peaceful": u"1eua",
        u"平常": u"1eua", u"平静": u"1eua", u"温和": u"1eua",
        u"talk": u"1eud", u"speaking": u"1eud", u"说话": u"1eud",
        u"happy": u"1hua", u"smile": u"1hua", u"glad": u"1hua", u"cheerful": u"1hua",
        u"开心": u"1hua", u"高兴": u"1hua", u"愉快": u"1hua", u"微笑": u"1hua",
        u"laugh": u"1hub", u"laughing": u"1hub", u"giggle": u"1hub", u"大笑": u"1hub", u"笑": u"1hub",
        u"excited": u"1eub", u"激动": u"1eub", u"兴奋": u"1eub",
        u"proud": u"1euc", u"smirk": u"1euc", u"得意": u"1euc", u"坏笑": u"1euc",
        u"love": u"1hkb", u"adore": u"1hkb", u"moved": u"1hkb", u"touched": u"1hkb",
        u"喜欢": u"1hkb", u"爱": u"1hkb", u"心动": u"1hkb", u"感动": u"1hkb", u"温柔": u"1hkb",
        u"shy": u"1eka", u"embarrassed": u"1eka", u"害羞": u"1eka", u"不好意思": u"1eka",
        u"blush": u"1ekc", u"脸红": u"1ekc", u"害羞极了": u"1ekd",
        u"surprised": u"1esc", u"shock": u"1esc", u"惊讶": u"1esc", u"吃惊": u"1esc",
        u"scared": u"1esd", u"afraid": u"1esd", u"worried": u"1esd", u"害怕": u"1esd", u"担心": u"1esd",
        u"sad": u"1dsd", u"lonely": u"1dsd", u"难过": u"1dsd", u"失落": u"1dsd", u"孤单": u"1dsd",
        u"cry": u"1dsc", u"tears": u"1dsc", u"哭": u"1dsc", u"流泪": u"1dsc",
        u"bittersweet": u"1lkb", u"苦笑": u"1lkb", u"无奈": u"1lkb",
        u"upset": u"1lkc", u"sorry": u"1lkc", u"委屈": u"1lkc", u"抱歉": u"1lkc", u"内疚": u"1lkc",
        u"angry": u"1lkd", u"annoyed": u"1lkd", u"pout": u"1lkd", u"生气": u"1lkd", u"不满": u"1lkd",
        u"think": u"1euc", u"curious": u"1euc", u"思考": u"1euc", u"好奇": u"1euc",
        u"sleepy": u"1dsd", u"tired": u"1dsd", u"bored": u"1dsd", u"困": u"1dsd", u"累": u"1dsd", u"无聊": u"1dsd",
    }

    def ar_emo_code(emo):
        if not emo:
            return None
        key = (u"%s" % (emo,)).strip().lower().replace(u"-", u"_").replace(u" ", u"_")
        if not key:
            return None
        if key[0] in u"1234567" and key[1:4] in AR_HEADS:
            return key
        if key in AR_HEADS:
            return u"1" + key
        if key in AR_EMO_MAP:
            return AR_EMO_MAP[key]
        for k in sorted(AR_EMO_MAP, key=lambda x: -len(x)):
            if k in key:
                return AR_EMO_MAP[k]
        return None

    def ar_show_code(code):
        # 用 MAS 自己的 mas_quipExp（本质 renpy.show("monika 代号")），不打断站位/缩放
        if not code:
            return False
        try:
            store.mas_quipExp(code)
            return True
        except Exception:
            pass
        try:
            renpy.show("monika " + code)
            return True
        except Exception:
            return False

    def ar_show_emo(emo):
        code = ar_emo_code(emo)
        if not code:
            ar_log(u"表情未识别: %r" % (emo,))
            return False
        ar_mood_track(code)
        ok = ar_show_code(code)
        ar_log(u"表情 %r -> %s %s" % (emo, code, u"OK" if ok else u"FAIL"))
        return ok

    # 模型没给标签时的兜底：从台词字面猜一个，别让她一直保持同一个表情
    AR_GUESS = [
        (u"hua", (u"笑", u"真好", u"嘿嘿", u"开心", u"高兴", u"喜欢这样")),
        (u"hkb", (u"喜欢你", u"想你", u"爱", u"温柔", u"心跳", u"宝贝")),
        (u"eka", (u"害羞", u"别这样", u"脸红", u"不好意思", u"讨厌啦")),
        (u"esc", (u"咦", u"真的吗", u"什么", u"竟然", u"居然", u"！")),
        (u"esd", (u"担心", u"没事吧", u"别累", u"小心", u"还好吗")),
        (u"dsc", (u"难过", u"想哭", u"眼泪", u"舍不得")),
        (u"lkc", (u"对不起", u"抱歉", u"委屈", u"怪我")),
        (u"lkd", (u"哼", u"讨厌", u"别闹", u"生气", u"过分")),
        (u"hub", (u"哈哈", u"笑死", u"噗")),
    ]

    def ar_guess_emo(text):
        t = u"%s" % (text or u"",)
        for code, keys in AR_GUESS:
            for k in keys:
                if k in t:
                    return code
        return u"eud"

    # ------------------------------------------------------ 输出协议解析
    # 模型回复：<emotion:esc><affection:+1>正文
    def ar_parse(reply, max_chars=260):
        import re as _re
        out = {"emotion": None, "affection": 0, "text": reply or u""}
        if not reply:
            return out
        t = u"%s" % (reply,)
        m = _re.search(u"[<\\[【(]?\\s*emotion\\s*[:=：]\\s*([^\\s>\\]】)]{1,20})\\s*[>\\]】)]?", t, _re.I)
        if m:
            out["emotion"] = m.group(1)
            t = t[:m.start()] + t[m.end():]
        m = _re.search(u"[<\\[【(]?\\s*affection\\s*[:=：]\\s*([+-]?\\d+)\\s*[>\\]】)]?", t, _re.I)
        if m:
            try:
                v = int(m.group(1).replace(u"+", u""))
                out["affection"] = max(-1, min(1, v))
            except Exception:
                out["affection"] = 0
            t = t[:m.start()] + t[m.end():]
        # 任何残留的尖括号标签都剥掉，避免她把标签念出来
        t = _re.sub(u"<[^>]{0,40}>", u"", t)
        t = t.strip()
        if len(t) > max_chars:
            t = t[:max_chars] + u"……"
        out["text"] = t
        return out

    # --------------------------------------------------- 台词上下文（钩子）
    # 记录最近她是「原生台词」还是「AI 回复」，喂给模型时带上来源，避免自引用
    ar_ctx = {"lines": [], "ai_speaking": False, "capped": 40}

    def ar_push(src, text):
        if not text:
            return
        t = (u"%s" % (text,)).strip()
        if not t:
            return
        lines = ar_ctx["lines"]
        if lines and lines[-1]["src"] == src and lines[-1]["text"] == t:
            return  # 两条捕获路径同时生效时去重
        lines.append({"src": src, "text": t})
        if len(lines) > ar_ctx["capped"]:
            del lines[0:len(lines) - ar_ctx["capped"]]
        ar_mem_push(src, t)

    # ------------------------------------------------------ 本地记忆（跨启动）
    # 存在 %APPDATA%\RenPy\Monika After Story\ariadne\ariadne_memory.json
    ar_mem = {"items": [], "loaded": False, "summary": u""}

    # 上下文压缩：未压缩条数超过 AT 就把最老的压成一段摘要，只留最近 KEEP 条原文
    AR_MEM_COMPRESS_AT = 40
    AR_MEM_KEEP = 20
    AR_MEM_SUM_CHARS = 400
    ar_mem_cmp = {"busy": False, "msg": u"", "last": u""}

    def ar_mem_summary():
        ar_mem_load()
        return ar_mem.get("summary") or u""

    def ar_mem_sum_len():
        return len(ar_mem_summary())

    def ar_mem_compress_worker(cfg, old_items, prev_sum):
        m = ar_mem_cmp
        try:
            base = (cfg.get("api_base") or u"").rstrip(u"/")
            key = cfg.get("api_key") or u""
            model = cfg.get("model") or u"deepseek-flash"
            if not base or not model:
                m["msg"] = ar_t(u"没配地址或模型，压不了", u"No base URL or model set, can't compress")
                return
            if not key and not ar_is_local(base):
                m["msg"] = ar_t(u"没 Key，压不了", u"No key set, can't compress")
                return
            body = []
            if prev_sum:
                body.append(u"【已有前情摘要】\n%s" % (prev_sum,))
            body.append(u"【需要合并的较早对话】")
            for it in old_items:
                who = u"他" if it.get("src") == "player" else u"她"
                body.append(u"%s：%s" % (who, (it.get("text") or u"")[:400]))
            sys_c = (
                u"你是对话摘要器。把下面这段「玩家与莫妮卡」的聊天记录（含已有前情摘要）合并压缩，"
                u"写成不超过 %d 字的中文第三人称摘要（用「他」「她」）。\n"
                u"必须保留：具体事实（名字、日期、考试、计划、承诺、他说过的喜好）、他的情绪状态、"
                u"她答应过的事、还没聊完的话题。\n"
                u"去掉：寒暄、重复、语气词。只输出摘要正文，不要标题、不要解释。"
            ) % (AR_MEM_SUM_CHARS,)
            payload = {
                "model": model,
                "messages": [
                    {"role": "system", "content": sys_c},
                    {"role": "user", "content": u"\n".join(body)},
                ],
                "temperature": 0.3,
                "max_tokens": 700,
                "stream": False,
            }
            if ar_model_supports_thinking(cfg):
                payload["thinking"] = {"type": "disabled"}
            data = ar_http_json(base + u"/chat/completions", key, payload,
                                cfg.get("timeout", 60), cfg.get("verify_ssl", True))
            ch = (data.get("choices") or [])
            if not ch:
                m["msg"] = ar_t(u"压缩失败：返回里没有内容", u"Compression failed: empty response")
                return
            txt = (ch[0].get("message") or {}).get("content") or u""
            txt = txt.strip()
            if not txt:
                m["msg"] = ar_t(u"压缩失败：摘要为空", u"Compression failed: the summary came back empty")
                return
            if len(txt) > AR_MEM_SUM_CHARS * 2:
                txt = txt[:AR_MEM_SUM_CHARS * 2]
            ar_mem["summary"] = txt
            # 只保留最近 KEEP 条原文，其余已进摘要
            ar_mem["items"] = ar_mem["items"][-AR_MEM_KEEP:]
            ar_mem_save()
            m["msg"] = ar_t(u"已压缩成 %d 字" % (len(txt),), u"Compressed into %d chars" % (len(txt),))
            m["last"] = time.strftime("%Y-%m-%d %H:%M")
            ar_log(u"上下文压缩完成: %d 条 -> 摘要 %d 字" % (len(old_items), len(txt)))
        except Exception as e:
            m["msg"] = ar_t(u"压缩失败：%s" % (ar_friendly_error(e),), u"Compression failed: %s" % (ar_friendly_error(e),))
            ar_log(u"上下文压缩失败: %r" % (e,))
        finally:
            m["busy"] = False

    def ar_mem_compress(force=False):
        """起线程压缩一次；force=True 时不管阈值都压（面板按钮用）"""
        m = ar_mem_cmp
        if m.get("busy"):
            m["msg"] = ar_t(u"上一次还在压……", u"Still compressing the last one…")
            return False
        items = ar_mem_load()
        if not items:
            m["msg"] = ar_t(u"还没有对话可压", u"Nothing to compress yet")
            return False
        if force:
            keep = 4 if len(items) > 8 else 0
            old = items[:len(items) - keep] if keep else items
        else:
            if len(items) < AR_MEM_COMPRESS_AT:
                return False
            old = items[:len(items) - AR_MEM_KEEP]
        if not old:
            m["msg"] = ar_t(u"不用压", u"No need to compress")
            return False
        cfg = ar_cfg()
        m["busy"] = True
        m["msg"] = ar_t(u"正在压缩 %d 条……" % (len(old),), u"Compressing %d lines…" % (len(old),))
        try:
            import threading
            th = threading.Thread(target=ar_mem_compress_worker, args=(cfg, old, ar_mem_summary()))
            th.setDaemon(True)
            th.start()
        except Exception as e:
            m["busy"] = False
            m["msg"] = ar_t(u"起线程失败：%r" % (e,), u"Couldn't start the thread: %r" % (e,))
            return False
        return True

    def ar_mem_maybe_compress(cfg):
        if ar_mem_cmp.get("busy"):
            return
        if ar_mem_count() >= AR_MEM_COMPRESS_AT:
            ar_mem_compress(False)

    def ar_mem_cmp_poll():
        if ar_mem_cmp.get("busy"):
            return
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_mem_load():
        if ar_mem["loaded"]:
            return ar_mem["items"]
        items = []
        try:
            if os.path.exists(ARIADNE_MEM_PATH):
                f = io.open(ARIADNE_MEM_PATH, "r", encoding="utf-8")
                txt = f.read()
                f.close()
                data = json.loads(txt)
                items = data.get("items") or []
                sm = data.get("summary") or u""
                if sm:
                    ar_mem["summary"] = u"%s" % (sm,)
                    ar_log(u"本地记忆载入 %d 条 + 前情摘要 %d 字" % (len(items), len(sm)))
                else:
                    ar_log(u"本地记忆载入 %d 条" % len(items))
        except Exception as e:
            ar_log(u"读本地记忆失败: %r" % (e,))
            items = []
        ar_mem["items"] = items
        ar_mem["loaded"] = True
        return items

    def ar_mem_save():
        try:
            if not os.path.isdir(ARIADNE_DATA):
                os.makedirs(ARIADNE_DATA)
            items = ar_mem["items"][-AR_MEM_MAX:]
            ar_mem["items"] = items
            data = {"version": 2,
                    "saved": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "summary": ar_mem.get("summary") or u"",
                    "items": items}
            f = io.open(ARIADNE_MEM_PATH, "w", encoding="utf-8")
            f.write(json.dumps(data, ensure_ascii=False, indent=1))
            f.close()
        except Exception as e:
            ar_log(u"写本地记忆失败: %r" % (e,))

    def ar_mem_push(src, text):
        t = (u"%s" % (text or u"")).strip()
        if not t:
            return
        # 连接测试的假消息不进记忆
        if t.startswith(u"（这是一次连接测试"):
            return
        # 只记玩家和 AI 回复；她的原生台词不进记忆，否则会污染对话轮次
        if src not in ("player", "ai"):
            return
        items = ar_mem_load()
        if items and items[-1].get("src") == src and items[-1].get("text") == t:
            return
        items.append({"src": src, "text": t[:600], "t": time.strftime("%Y-%m-%d %H:%M")})
        ar_mem_save()
        try:
            ar_mem_maybe_compress(ar_cfg())
        except Exception:
            pass

    def ar_mem_recent(turns=6):
        """取最近 turns 轮（以玩家发言为界）的对话，按时间正序"""
        items = ar_mem_load()
        out = []
        cnt = 0
        for it in reversed(items):
            out.append(it)
            if it.get("src") == "player":
                cnt += 1
            if cnt >= turns:
                break
        out.reverse()
        return out

    def ar_mem_count():
        return len(ar_mem_load())

    def ar_mem_clear():
        ar_mem["items"] = []
        ar_mem["summary"] = u""
        ar_mem["loaded"] = True
        ar_mem_cmp["msg"] = u""
        ar_mem_save()
        ar_log(u"本地记忆已清空（含摘要）")

    def ar_mem_del(idx):
        """删掉一条记忆。idx 是 items 里的原始下标（面板倒序显示，传的是原下标）"""
        items = ar_mem_load()
        try:
            n = int(idx)
        except Exception:
            return False
        if n < 0 or n >= len(items):
            return False
        gone = items.pop(n)
        ar_mem_save()
        ar_log(u"记忆条目已删除[%d]: %s" % (n, (gone.get("text") or u"")[:40]))
        return True

    def ar_mem_row(it):
        """面板一行用：(时间, 说话人, 正文)"""
        who = ar_t(u"他", u"Him") if it.get("src") == "player" else ar_t(u"她", u"Her")
        t = (u"%s" % (it.get("t") or u"",)).strip()
        if len(t) >= 16:
            t = t[5:16]
        body = (u"%s" % (it.get("text") or u"",)).replace(u"\n", u" ")
        if len(body) > 100:
            body = body[:100] + u"…"
        return t, who, body

    # ------------------------------------------------------------ 导出对话
    ar_export_msg = {"path": u"", "msg": u""}

    def ar_export_chat():
        """把本地记忆里的对话写成 markdown。存在存档同一目录，不往游戏目录丢。"""
        items = ar_mem_load()
        if not items:
            ar_export_msg["msg"] = ar_t(u"还没有对话可以导出", u"Nothing to export yet")
            return None
        try:
            if not os.path.isdir(ARIADNE_DATA):
                os.makedirs(ARIADNE_DATA)
            fn = u"ariadne_chat_%s.md" % time.strftime("%Y%m%d_%H%M%S")
            path = os.path.join(ARIADNE_DATA, fn)
            L = [u"# ARIADNE · 对话导出 / Chat export\n"]
            L.append(u"- 导出时间 / exported: %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
            L.append(u"- 条数 / lines: %d" % (len(items),))
            L.append(u"- 版本 / version: v%s\n" % (ARIADNE_VERSION,))
            sm = ar_mem_summary()
            if sm:
                L.append(u"## 前情摘要 / Summary\n")
                L.append(sm + u"\n")
            L.append(u"## 对话 / Transcript\n")
            for it in items:
                who = u"你 / You" if it.get("src") == "player" else u"莫妮卡 / Monika"
                L.append(u"**%s** · %s\n" % (who, it.get("t") or u""))
                L.append((it.get("text") or u"") + u"\n")
            f = io.open(path, "w", encoding="utf-8")
            f.write(u"\n".join(L))
            f.close()
            ar_export_msg["path"] = path
            ar_export_msg["msg"] = ar_t(
                u"已导出 %d 条到存档目录\\ariadne\\%s" % (len(items), fn),
                u"Exported %d lines to savedir\\ariadne\\%s" % (len(items), fn))
            ar_log(u"对话已导出: %s" % (path,))
            return path
        except Exception as e:
            ar_export_msg["msg"] = ar_t(u"导出失败：%r" % (e,), u"Export failed: %r" % (e,))
            ar_log(u"导出对话失败: %r" % (e,))
            return None

    # ------------------------------------------------------------ 造型变了才提
    def ar_outfit_change_note(cur):
        """把她身上的打扮当成指纹：变了才回一句，没变回空串。
        第一次记录（刚装好子模组）不算「换了」，否则开局就会莫名其妙提一句。"""
        try:
            cur = (u"%s" % (cur or u"",)).strip()
            if not cur:
                return u""
            prev = getattr(persistent, "ariadne_last_outfit", None)
            if cur == prev:
                return u""
            persistent.ariadne_last_outfit = cur
            try:
                renpy.save_persistent()
            except Exception:
                pass
            if prev is None:
                return u""
            ar_log(u"造型有变化，本轮允许她提一次")
            return cur
        except Exception:
            return u""

    # ------------------------------------------------------------ 情绪惯性
    # 单个表情只是这一句的脸色；连着两三轮同方向，才算她现在的心情。
    AR_MOOD_MAP = {
        u"hua": u"开心", u"hub": u"开心", u"eub": u"开心",
        u"hkb": u"温柔", u"eka": u"害羞", u"ekc": u"害羞", u"ekd": u"害羞",
        u"dsc": u"难过", u"dsd": u"低落",
        u"lka": u"无奈", u"lkb": u"无奈", u"lkc": u"委屈", u"lkd": u"不高兴",
        u"esc": u"惊讶", u"esd": u"担心", u"euc": u"得意",
    }
    AR_MOOD_EN = {
        u"开心": u"cheerful", u"温柔": u"tender", u"害羞": u"shy",
        u"难过": u"sad", u"低落": u"low", u"无奈": u"resigned", u"委屈": u"hurt",
        u"不高兴": u"annoyed", u"惊讶": u"surprised", u"担心": u"worried",
        u"得意": u"smug", u"平静": u"calm",
    }
    ar_mood = {"k": u"平静", "n": 0}

    def ar_mood_track(code):
        try:
            c = (u"%s" % (code or u"",)).strip().lower()
            if c and c[0] == u"1":
                c = c[1:]
            k = AR_MOOD_MAP.get(c)
            if not k:
                return
            if k == ar_mood.get("k"):
                ar_mood["n"] = ar_mood.get("n", 0) + 1
            else:
                ar_mood["k"] = k
                ar_mood["n"] = 1
        except Exception:
            pass

    def ar_mood_note():
        k = ar_mood.get("k") or u"平静"
        n = ar_mood.get("n", 0)
        if n < 2 or k == u"平静":
            return u""
        if ar_reply_lang() == u"en":
            return (u"\nYou have been %s for the last %d turns. Stay on that - don't snap into a "
                    u"different mood unless something in the conversation actually calls for it.\n"
                    % (AR_MOOD_EN.get(k, k), n))
        return u"\n你这几轮的心情一直偏「%s」（连着 %d 轮）。顺着这个情绪说，别没来由地突然换脸。\n" % (k, n)

    # ------------------------------------------------------ 她主动提起以前的事
    # 不自己起 timer 往对话里塞话：那会跟 MAS 自己的随机话题、存档和对话流程打架。
    # 注册成一条 MAS 的 random topic，几点说、说不说，交给游戏原来的调度。
    AR_RECALL_GAP = 4 * 3600
    AR_RECALL_MIN_LINES = 4

    def ar_recall_ready():
        try:
            if len(ar_mem_load()) < AR_RECALL_MIN_LINES:
                return False
            last = getattr(persistent, "ariadne_recall_ts", 0) or 0
            if (time.time() - last) < AR_RECALL_GAP:
                return False
            return True
        except Exception:
            return False

    def ar_recall_mark():
        try:
            persistent.ariadne_recall_ts = time.time()
            renpy.save_persistent()
        except Exception:
            pass
        ar_log(u"主动话题触发，下次至少 4 小时后")

    def ar_recall_prompt():
        """导演指令。夹带两三条他自己说过的话，免得她空口来一句「我们上次聊过」"""
        items = ar_mem_load()
        bits = []
        for it in items[-12:]:
            if it.get("src") == "player":
                t = u"%s" % (it.get("text") or u"",)
                t = t.strip().replace(u"\n", u" ")
                if len(t) > 50:
                    t = t[:50] + u"…"
                if t:
                    bits.append(t)
        tail = u"；".join(bits[-3:])
        if ar_reply_lang() == u"en":
            base = (u"(He has not said anything - you are opening this yourself. Pick one concrete thing he "
                    u"told you before and lead with it, one or two sentences. Don't announce that you "
                    u"remember, don't ask \"do you remember\".)")
            if tail:
                base += u" Things he mentioned: %s" % (tail,)
            return base
        base = (u"（现在不是他在说话，是你自己主动开口。从他以前跟你讲过的具体事情里挑一件，用它起头，"
                u"一两句就好。不要说「你还记得吗」，也别声明自己在回忆。）")
        if tail:
            base += u"他以前提过的：%s" % (tail,)
        return base

    def ar_recent_native(n=3):
        out = []
        for item in ar_ctx["lines"]:
            if item["src"] == "monika":
                out.append(item["text"])
        return out[-n:]

    def ar_recent_dialogue(turns=6):
        # 玩家说的是 AI 模式下的输入；她的原生台词不进对话轮次，只当前情提要
        picks = [x for x in ar_ctx["lines"] if x["src"] in ("player", "ai")]
        return picks[-turns * 2:]

    def ar_line_hook(event, interact=True, **kwargs):
        try:
            if event != "begin":
                return
            if ar_ctx.get("ai_speaking"):
                return  # 我们自己的 AI 回复不入原生缓冲
            what = kwargs.get("what", None)
            who = kwargs.get("who", None)
            if not what or who is None:
                return
            try:
                is_monika = (who is store.m)
            except Exception:
                is_monika = False
            if not is_monika:
                return
            ar_push("monika", what)
        except Exception:
            pass

    def ar_install_hook():
        ok = False
        try:
            exists = hasattr(config, "all_character_callbacks")
            ar_log(u"config.all_character_callbacks 存在=%r" % (exists,))
            if exists and config.all_character_callbacks is not None:
                if ar_line_hook not in config.all_character_callbacks:
                    config.all_character_callbacks.append(ar_line_hook)
                ok = True
                ar_log(u"钩子已挂到 all_character_callbacks")
        except Exception as e:
            ar_log(u"all_character_callbacks 挂载失败: %r" % (e,))

        # 保险：直接包 renpy.say。say 语句最终也会走这里，
        # 老 Ren'Py 上 all_character_callbacks 可能对已创建的角色不生效。
        try:
            if not getattr(store, "_ar_say_patched", False):
                _ar_orig_say = renpy.say

                def _ar_say_wrapper(who, what=u"", *args, **kwargs):
                    try:
                        if (who is not None) and (not ar_ctx.get("ai_speaking")):
                            try:
                                is_m = (who is store.m)
                            except Exception:
                                is_m = False
                            if is_m and what:
                                ar_push("monika", what)
                    except Exception:
                        pass
                    return _ar_orig_say(who, what, *args, **kwargs)

                renpy.say = _ar_say_wrapper
                store._ar_say_patched = True
                ok = True
                ar_log(u"钩子已挂到 renpy.say")
        except Exception as e:
            ar_log(u"包装 renpy.say 失败: %r" % (e,))

        return ok

    # --------------------------------------------------------- 系统提示词
    AR_TONE_NOTE = {
        u"原作向": u"语气贴近原作的莫妮卡：聪明、温柔、偶尔有点自嘲和强势，喜欢用反问和停顿。",
        u"温和": u"语气更柔和包容，少一点强势，多一点照顾对方的情绪。",
        u"活泼": u"语气更轻快，会开玩笑、撒娇，句子短一点。",
    }

    # --------------------------------------------------------- 当前打扮（精灵包感知）
    AR_CLOTHES_CN = {
        u"def": u"校服",
        u"blazerless": u"没穿外套的校服",
        u"santa": u"圣诞装",
        u"santa_lingerie": u"圣诞内衣",
        u"blackdress": u"黑色连衣裙",
        u"blackpink_dress": u"黑粉连衣裙",
        u"sundress_white": u"白色吊带连衣裙",
        u"new_years_dress": u"跨年礼服",
        u"vday_lingerie": u"情人节内衣",
        u"spider_lingerie": u"蜘蛛内衣",
        u"bath_towel_white": u"裹着白色浴巾",
        u"marisa": u"魔理沙 cos 服",
        u"rin": u"铃 cos 服",
        u"nou_shirt": u"野球衬衫",
    }
    AR_HAIR_CN = {
        u"def": u"侧马尾",
        u"down": u"披散的",
        u"braided": u"麻花辫",
        u"downtiedstrand": u"半扎马尾",
        u"wet": u"湿的",
        u"custom": u"自己剪的头发",
    }

    # -------- English side of the same tables (only used when language = en)
    AR_TONE_NOTE_EN = {
        u"原作向": u"Close to canon Monika: sharp, warm, quietly commanding, a little self-deprecating. She likes leading questions and letting a pause do the work.",
        u"温和": u"Softer: less edge, more attention to how he is actually feeling.",
        u"活泼": u"Lighter and faster: jokes, a bit of teasing, shorter sentences.",
    }
    AR_CLOTHES_EN = {
        u"def": u"her school uniform",
        u"blazerless": u"the school uniform without the blazer",
        u"santa": u"a Santa outfit",
        u"santa_lingerie": u"Santa lingerie",
        u"blackdress": u"a black dress",
        u"blackpink_dress": u"a black-and-pink dress",
        u"sundress_white": u"a white sundress",
        u"new_years_dress": u"a New Year's dress",
        u"vday_lingerie": u"Valentine's lingerie",
        u"spider_lingerie": u"spider lingerie",
        u"bath_towel_white": u"a white bath towel",
        u"marisa": u"a Marisa cosplay",
        u"rin": u"a Rin cosplay",
        u"nou_shirt": u"a baseball shirt",
    }
    AR_HAIR_EN = {
        u"def": u"a side ponytail",
        u"down": u"down",
        u"braided": u"braided",
        u"downtiedstrand": u"half-up",
        u"wet": u"wet",
        u"custom": u"cut by herself",
    }
    # 精灵包（spritepack）物品中文名：id -> 中文。找不到就退回 display_name / 原 id
    AR_PACK_CN = {
        # ---------- 发型 ----------
        u"briaryoung_braid": u"麻花辫",
        u"briaryoung_bun_middle": u"中位丸子头",
        u"briaryoung_down_straight_bangs": u"直刘海披发",
        u"briaryoung_hair_down_ponytail": u"低马尾披发",
        u"briaryoung_hair_down_twin_buns": u"双丸子披发",
        u"briaryoung_hair_down_with_bun": u"带丸子披发",
        u"briaryoung_low_bun": u"低丸子头",
        u"briaryoung_pigtails": u"双马尾",
        u"briaryoung_ponytail_middle": u"中位马尾",
        u"briaryoung_short": u"短发",
        u"briaryoung_twin_braids": u"双麻花辫",
        u"briaryoung_usagi_braided": u"兔耳辫",
        u"bun": u"丸子头",
        u"echo_downshort": u"短直发",
        u"echo_ponytailshort": u"短马尾",
        u"hatana_down_ears_hidden": u"藏耳长直发",
        u"orcaramelo_bunbraid": u"丸子辫",
        u"orcaramelo_ponytailbraid": u"马尾辫",
        u"orcaramelo_twinbun": u"双丸子头",
        u"orcaramelo_twintails": u"长双马尾",
        u"orcaramelo_usagi": u"兔耳发型",
        # ---------- 衣服 ----------
        u"briaryoung_bralette_red_ruffles": u"红色荷叶边文胸",
        u"briaryoung_button_up_flowered": u"碎花开衫",
        u"briaryoung_dress_dark_blue_sparkle": u"深蓝亮片连衣裙",
        u"briaryoung_heart_cut_bikini_black": u"黑色心形比基尼",
        u"briaryoung_heart_cut_bikini_green": u"绿色心形比基尼",
        u"briaryoung_heart_cut_bikini_pink": u"粉色心形比基尼",
        u"briaryoung_heart_cut_bikini_purple": u"紫色心形比基尼",
        u"briaryoung_heart_cut_bikini_white": u"白色心形比基尼",
        u"briaryoung_heart_cut_bikini_yellow": u"黄色心形比基尼",
        u"briaryoung_shuchiin_academy_uniform": u"秀知院学园制服",
        u"briaryoung_sleeveless_turtleneck_black": u"黑色无袖高领",
        u"briaryoung_tshirt_jurassic_park": u"侏罗纪公园T恤",
        u"briaryoung_tshirt_jurassic_world": u"侏罗纪世界T恤",
        u"briaryoung_vcut_crossed_straps_tanktop_white": u"白色交叉带V领背心",
        u"finale_green_dress": u"绿色连衣裙",
        u"finale_hoodie_green": u"绿色连帽衫",
        u"finale_jacket_brown": u"棕色夹克",
        u"finale_putonahappyface_shirt": u"笑脸印花衬衫",
        u"finale_shirt_blue": u"蓝色衬衫",
        u"finale_shirt_resthere": u"标语印花衬衫",
        u"finale_sweatervest_blue": u"蓝色毛背心",
        u"finale_tanktop": u"素色背心",
        u"finale_turtleneck_sweater_beige": u"米色高领毛衣",
        u"hatana_2b": u"2B 制服",
        u"hatana_tracen_uniform": u"特雷森学园制服",
        u"mayjay_pink_kimono": u"粉色和服",
        u"mocca_bun_blackandwhitestripedpullover": u"黑白条纹套头衫",
        u"multimokia_wine_asymmetrical_pullover": u"酒红不对称套头衫",
        u"orcaramelo_bikini_shell": u"贝壳比基尼",
        u"orcaramelo_hatsune_miku": u"初音未来cos",
        u"orcaramelo_sakuya_izayoi": u"十六夜咲夜cos",
        u"orcaramelo_sweater_shoulderless": u"露肩毛衣",
        u"velius94_dress_whitenavyblue": u"白藏青连衣裙",
        u"velius94_shirt_pink": u"粉色衬衫",
        # ---------- 饰品：蝴蝶结 / 发圈 ----------
        u"multimokia_bow_black": u"黑色大蝴蝶结",
        u"velius94_bunnyscrunchie_blue": u"蓝色兔耳发圈",
        u"briaryoung_front_bow_black": u"黑色前置蝴蝶结",
        u"hatana_uma_ears": u"马耳",
        u"orcaramelo_sakuya_izayoi_headband": u"咲夜发箍",
        u"orcaramelo_hatsune_miku_headset": u"初音耳机",
        u"orcaramelo_hairflower_pink": u"粉色头花",
        u"orcaramelo_sakuya_izayoi_strandbow": u"咲夜发丝蝴蝶结",
        u"orcaramelo_hatsune_miku_twinsquares": u"初音方块发饰",
        u"orcaramelo_twinribbon_blue": u"蓝色双缎带",
        u"orcaramelo_twinribbon_green": u"绿色双缎带",
        u"orcaramelo_twinribbon_pink": u"粉色双缎带",
        u"orcaramelo_twinribbon_yellow": u"黄色双缎带",
        # ---------- 饰品：颈饰 ----------
        u"briaryoung_choker_chain_silver": u"银色链条颈饰",
        u"briaryoung_choker_daisy_white": u"白色雏菊颈饰",
        u"briaryoung_choker_emerald_green": u"祖母绿颈饰",
        u"briaryoung_choker_glitter_bead_silver": u"银色闪珠颈饰",
        u"briaryoung_choker_ribbon_red": u"红色缎带颈饰",
        u"briaryoung_choker_ruffles_red": u"红色荷叶边颈饰",
        u"briaryoung_choker_silk_white": u"白色丝绸颈饰",
        u"briaryoung_choker_spiked_star": u"尖刺星星颈饰",
        u"briaryoung_choker_spiral_black": u"黑色螺旋颈饰",
        u"briaryoung_choker_thread_ribbon": u"线绳缎带颈饰",
        u"sirnimblybottoms_heart_choker": u"心形颈饰",
        u"trilasent_choker_flowered": u"碎花颈饰",
        u"trilasent_choker_simple": u"素色颈饰",
        # ---------- 饰品：耳饰 ----------
        u"briaryoung_blacksilver_piercings": u"黑银耳钉",
        u"briaryoung_earrings_pearls": u"珍珠耳饰",
        # ---------- 饰品：发夹 ----------
        u"bellmandi86_hairclip_bat": u"蝙蝠发夹",
        u"bellmandi86_hairclip_crescentmoon": u"新月发夹",
        u"bellmandi86_hairclip_ghost": u"幽灵发夹",
        u"bellmandi86_hairclip_pumpkin": u"南瓜发夹",
        u"hatana_tracen_uniform_head_bow_white": u"白色特雷森发结",
        u"jmo_hairclip_cherry": u"樱桃发夹",
        u"jmo_hairclip_heart": u"心形发夹",
        u"jmo_hairclip_musicnote": u"音符发夹",
        # ---------- 饰品：小缎带 ----------
        u"briaryoung_mini_ribbon_black": u"黑色小缎带",
        u"briaryoung_mini_ribbon_dark_pink": u"深粉小缎带",
        u"briaryoung_mini_ribbon_gray": u"灰色小缎带",
        u"briaryoung_mini_ribbon_orange": u"橙色小缎带",
        u"briaryoung_mini_ribbon_pale_green": u"浅绿小缎带",
        u"briaryoung_mini_ribbon_pink": u"粉色小缎带",
        u"briaryoung_mini_ribbon_purple": u"紫色小缎带",
        u"briaryoung_mini_ribbon_red": u"红色小缎带",
        u"briaryoung_mini_ribbon_royal_blue": u"宝蓝小缎带",
        u"briaryoung_mini_ribbon_sky_blue": u"天蓝小缎带",
        u"briaryoung_mini_ribbon_white": u"白色小缎带",
        u"briaryoung_mini_ribbon_yellow": u"黄色小缎带",
        # ---------- 饰品：项链 ----------
        u"historyvariety_anchor_necklace": u"船锚项链",
        u"historyvariety_animalcrossing_necklace": u"动森项链",
        u"historyvariety_cactus_necklace": u"仙人掌项链",
        u"historyvariety_gold_chain_necklace": u"金色链条项链",
        u"historyvariety_goldchain_necklace": u"金链项链",
        u"historyvariety_snailshell_necklace": u"蜗牛壳项链",
        u"historyvariety_star_necklace": u"星星项链",
        u"historyvariety_sunflower_necklace": u"向日葵项链",
        u"historyvariety_triforce_necklace": u"三角力量项链",
        # ---------- 饰品：缎带（anonymioo） ----------
        u"anonymioo_ribbon_bisexualpride": u"双性恋旗缎带",
        u"anonymioo_ribbon_blackandwhite": u"黑白缎带",
        u"anonymioo_ribbon_bronze": u"古铜缎带",
        u"anonymioo_ribbon_brown": u"棕色缎带",
        u"anonymioo_ribbon_gradient": u"渐变缎带",
        u"anonymioo_ribbon_gradient_lowpoly": u"低多边形渐变缎带",
        u"anonymioo_ribbon_gradient_rainbow": u"彩虹渐变缎带",
        u"anonymioo_ribbon_polkadots_whiteonred": u"红底白点缎带",
        u"anonymioo_ribbon_starsky_black": u"黑底星空缎带",
        u"anonymioo_ribbon_starsky_red": u"红底星空缎带",
        u"anonymioo_ribbon_striped_blueandwhite": u"蓝白条纹缎带",
        u"anonymioo_ribbon_striped_pinkandwhite": u"粉白条纹缎带",
        u"anonymioo_ribbon_transexualpride": u"跨性别旗缎带",
        # ---------- 饰品：缎带（lanvallime） ----------
        u"lanvallime_ribbon_coffee": u"咖啡色缎带",
        u"lanvallime_ribbon_gold": u"金色缎带",
        u"lanvallime_ribbon_hot_pink": u"亮粉缎带",
        u"lanvallime_ribbon_lilac": u"丁香紫缎带",
        u"lanvallime_ribbon_lime_green": u"青柠绿缎带",
        u"lanvallime_ribbon_navy_blue": u"藏青缎带",
        u"lanvallime_ribbon_orange": u"橙色缎带",
        u"lanvallime_ribbon_royal_purple": u"皇家紫缎带",
        u"lanvallime_ribbon_sky_blue": u"天蓝缎带",
        # ---------- 饰品：缎带（retro 复古） ----------
        u"retro_bow_blue": u"复古蓝蝴蝶结",
        u"retro_bow_emerald": u"复古祖母绿蝴蝶结",
        u"retro_bow_normal": u"复古原色蝴蝶结",
        u"retro_ribbon_amdek_amber": u"复古琥珀屏缎带",
        u"retro_ribbon_gb_green": u"复古GB绿缎带",
        u"retro_ribbon_purple": u"复古紫缎带",
        u"retro_ribbon_red": u"复古红缎带",
        u"retro_ribbon_sgb_green": u"复古SGB绿缎带",
        # ---------- 饰品：缎带（velius94） ----------
        u"velius94_ribbon_black": u"黑色缎带",
        u"velius94_ribbon_blue": u"蓝色缎带",
        u"velius94_ribbon_dark_purple": u"深紫缎带",
        u"velius94_ribbon_def": u"自带缎带",
        u"velius94_ribbon_emerald": u"祖母绿缎带",
        u"velius94_ribbon_gray": u"灰色缎带",
        u"velius94_ribbon_green": u"绿色缎带",
        u"velius94_ribbon_light_purple": u"浅紫缎带",
        u"velius94_ribbon_peach": u"蜜桃色缎带",
        u"velius94_ribbon_pink": u"粉色缎带",
        u"velius94_ribbon_platinum": u"铂金缎带",
        u"velius94_ribbon_red": u"红色缎带",
        u"velius94_ribbon_ruby": u"红宝石缎带",
        u"velius94_ribbon_sapphire": u"蓝宝石缎带",
        u"velius94_ribbon_silver": u"银色缎带",
        u"velius94_ribbon_teal": u"青色缎带",
        u"velius94_ribbon_wine": u"酒红缎带",
        u"velius94_ribbon_yellow": u"黄色缎带",
        u"holly_hairclip": u"冬青发夹",
        u"thermos_mug": u"保温杯",
    }

    # 运行时 MAS 会把 spritepack 的作者前缀去掉（velius94_ribbon_black -> ribbon_black）
    # 所以再建一张去前缀的短名表兜底
    AR_PACK_CN_SHORT = {}
    for _pk, _pv in AR_PACK_CN.items():
        if u"_" in _pk:
            AR_PACK_CN_SHORT.setdefault(_pk.split(u"_", 1)[1], _pv)

    # 从已装 spritepack 的 select_info.display_name 自动生成（作者原本的中文名）
    AR_PACK_JSON = {
        u"anonymioo_ribbon_bisexualpride": u"丝带 (粉紫霓虹)",
        u"anonymioo_ribbon_blackandwhite": u"丝带 (光与暗)",
        u"anonymioo_ribbon_bronze": u"丝带 (古典青铜)",
        u"anonymioo_ribbon_brown": u"丝带 (棕色)",
        u"anonymioo_ribbon_gradient": u"丝带 (渐变层)",
        u"anonymioo_ribbon_gradient_lowpoly": u"丝带 (隐性渐变)",
        u"anonymioo_ribbon_gradient_rainbow": u"丝带 (渐变虹彩)",
        u"anonymioo_ribbon_polkadots_whiteonred": u"丝带 (糖霜红丝绒)",
        u"anonymioo_ribbon_starsky_black": u"丝带 (幽夜星空)",
        u"anonymioo_ribbon_starsky_red": u"丝带 (赤夜流星)",
        u"anonymioo_ribbon_striped_blueandwhite": u"丝带 (青糖白桃)",
        u"anonymioo_ribbon_striped_pinkandwhite": u"丝带 (蜜桃奶糖)",
        u"anonymioo_ribbon_transexualpride": u"丝带 (蓝莓樱桃)",
        u"bellmandi86_hairclip_bat": u"发卡 (蝙蝠)",
        u"bellmandi86_hairclip_crescentmoon": u"发卡 (未尽弦月)",
        u"bellmandi86_hairclip_ghost": u"发卡 (魑魅魍魉)",
        u"bellmandi86_hairclip_pumpkin": u"发卡 (杰克南瓜)",
        u"briaryoung_blacksilver_piercings": u"耳环 (银黑色)",
        u"briaryoung_bralette_red_ruffles": u"抹胸(红色褶边)",
        u"briaryoung_button_up_flowered": u"衬衫（有花朵点缀）",
        u"briaryoung_choker_chain_silver": u"贴颈项链(银色)",
        u"briaryoung_choker_daisy_white": u"项链(白色菊花状)",
        u"briaryoung_choker_emerald_green": u"项链(绿宝石)",
        u"briaryoung_choker_glitter_bead_silver": u"项圈(银色闪亮珠)",
        u"briaryoung_choker_ribbon_red": u"项圈(红色)",
        u"briaryoung_choker_ruffles_red": u"项圈(红色褶边)",
        u"briaryoung_choker_silk_white": u"项圈(白色丝绸黑扣)",
        u"briaryoung_choker_spiked_star": u"项圈(黑红色尖刺)",
        u"briaryoung_choker_spiral_black": u"项圈(黑色螺旋)",
        u"briaryoung_choker_thread_ribbon": u"项圈(黑色细线)",
        u"briaryoung_down_straight_bangs": u"放下 (直刘海)",
        u"briaryoung_dress_dark_blue_sparkle": u"深蓝色的闪光长裙",
        u"briaryoung_earrings_pearls": u"珍珠耳环",
        u"briaryoung_front_bow_black": u"头顶蝴蝶结 (黑色)",
        u"briaryoung_mini_ribbon_black": u"小丝带 (黑色)",
        u"briaryoung_mini_ribbon_dark_pink": u"小丝带 (深粉色)",
        u"briaryoung_mini_ribbon_gray": u"小丝带 (灰色)",
        u"briaryoung_mini_ribbon_orange": u"小丝带 (橘黄色)",
        u"briaryoung_mini_ribbon_pale_green": u"小丝带 (浅绿色)",
        u"briaryoung_mini_ribbon_pink": u"小丝带 (粉色)",
        u"briaryoung_mini_ribbon_purple": u"小丝带 (紫色)",
        u"briaryoung_mini_ribbon_red": u"小丝带 (红色)",
        u"briaryoung_mini_ribbon_royal_blue": u"小丝带 (宝石蓝)",
        u"briaryoung_mini_ribbon_sky_blue": u"小丝带 (天蓝)",
        u"briaryoung_mini_ribbon_white": u"小丝带 (白色)",
        u"briaryoung_mini_ribbon_yellow": u"小丝带 (黄色)",
        u"briaryoung_shuchiin_academy_uniform": u"书记の制服",
        u"briaryoung_sleeveless_turtleneck_black": u"无袖套衫 (黑色)",
        u"briaryoung_tshirt_jurassic_park": u"T恤衫（侏罗纪公园）",
        u"briaryoung_tshirt_jurassic_world": u"T恤衫（侏罗纪世界）",
        u"briaryoung_vcut_crossed_straps_tanktop_white": u"V形交叉吊带背心 (白色)",
        u"bun": u"丸子头",
        u"echo_downshort": u"齐肩短发",
        u"echo_ponytailshort": u"短马尾",
        u"finale_green_dress": u"裙子 (绿色)",
        u"finale_hoodie_green": u"连帽衫 (绿色)",
        u"finale_jacket_brown": u"夹克衫 (棕色)",
        u"finale_putonahappyface_shirt": u"衬衫 (尽情微笑)",
        u"finale_shirt_blue": u"衬衫 (水蓝)",
        u"finale_shirt_resthere": u"衬衫 (在此停歇)",
        u"finale_sweatervest_blue": u"背心 (蓝色)",
        u"finale_tanktop": u"吊带衫 (白色)",
        u"finale_turtleneck_sweater_beige": u"高领毛衣 (浅褐色)",
        u"historyvariety_anchor_necklace": u"锚式项链",
        u"historyvariety_animalcrossing_necklace": u"动森项链",
        u"historyvariety_cactus_necklace": u"仙人掌项链",
        u"historyvariety_gold_chain_necklace": u"金项链",
        u"historyvariety_snailshell_necklace": u"蜗牛壳项链",
        u"historyvariety_star_necklace": u"紫色星辰项链",
        u"historyvariety_sunflower_necklace": u"向日葵项链",
        u"historyvariety_triforce_necklace": u"三角项链",
        u"jmo_hairclip_cherry": u"发卡 (樱桃)",
        u"jmo_hairclip_heart": u"发卡 (爱心)",
        u"jmo_hairclip_musicnote": u"发卡 (八分音符)",
        u"lanvallime_ribbon_coffee": u"丝带 (咖啡色)",
        u"lanvallime_ribbon_gold": u"丝带 (金色)",
        u"lanvallime_ribbon_hot_pink": u"丝带 (艳粉色)",
        u"lanvallime_ribbon_lilac": u"丝带 (紫罗兰色)",
        u"lanvallime_ribbon_lime_green": u"丝带 (酸橙绿)",
        u"lanvallime_ribbon_navy_blue": u"丝带 (海军蓝)",
        u"lanvallime_ribbon_orange": u"丝带 (桔色)",
        u"lanvallime_ribbon_royal_purple": u"丝带 (蓝紫色)",
        u"lanvallime_ribbon_sky_blue": u"丝带 (天蓝色)",
        u"mayjay_pink_kimono": u"和服(粉色)",
        u"mocca_bun_blackandwhitestripedpullover": u"套衫 (黑白条纹)",
        u"multimokia_bow_black": u"蝴蝶结 (黑色)",
        u"multimokia_wine_asymmetrical_pullover": u"偏套衫(酒红色)",
        u"orcaramelo_bikini_shell": u"比基尼 (贝壳)",
        u"orcaramelo_bunbraid": u"丸子编发",
        u"orcaramelo_hairflower_pink": u"花朵 (粉色)",
        u"orcaramelo_hatsune_miku": u"初音",
        u"orcaramelo_ponytailbraid": u"马尾辫",
        u"orcaramelo_sakuya_izayoi": u"十六夜咲夜",
        u"orcaramelo_sweater_shoulderless": u"毛线衫 (露肩)",
        u"orcaramelo_twinbun": u"双丸子头",
        u"orcaramelo_twinribbon_blue": u"双丝带 (蓝色)",
        u"orcaramelo_twinribbon_green": u"双丝带 (绿色)",
        u"orcaramelo_twinribbon_pink": u"双丝带 (粉色)",
        u"orcaramelo_twinribbon_yellow": u"双丝带 (黄色)",
        u"orcaramelo_twintails": u"双马尾",
        u"orcaramelo_usagi": u"垂耳兔兔",
        u"retro_bow_blue": u"丝带 (蓝&八比特)",
        u"retro_bow_emerald": u"丝带 (翡翠&八比特)",
        u"retro_bow_normal": u"丝带 (白&八比特)",
        u"retro_ribbon_amdek_amber": u"发带(琥珀色)",
        u"retro_ribbon_gb_green": u"发带(任天堂电玩小子绿)",
        u"retro_ribbon_purple": u"发带(8-bit紫)",
        u"retro_ribbon_red": u"发带(8-bit红)",
        u"retro_ribbon_sgb_green": u"发带(任天堂超级电玩小子绿)",
        u"sirnimblybottoms_heart_choker": u"爱心项链",
        u"trilasent_choker_flowered": u"项链 (花朵)",
        u"trilasent_choker_simple": u"项链 (简约)",
        u"velius94_bunnyscrunchie_blue": u"兔耳发箍 (蓝色)",
        u"velius94_dress_whitenavyblue": u"蓝白裙",
        u"velius94_ribbon_black": u"丝带",
        u"velius94_ribbon_blue": u"丝带",
        u"velius94_ribbon_dark_purple": u"丝带",
        u"velius94_ribbon_def": u"丝带",
        u"velius94_ribbon_emerald": u"丝带",
        u"velius94_ribbon_gray": u"丝带",
        u"velius94_ribbon_green": u"丝带",
        u"velius94_ribbon_light_purple": u"丝带",
        u"velius94_ribbon_peach": u"丝带",
        u"velius94_ribbon_pink": u"丝带",
        u"velius94_ribbon_platinum": u"丝带",
        u"velius94_ribbon_red": u"丝带",
        u"velius94_ribbon_ruby": u"丝带",
        u"velius94_ribbon_sapphire": u"丝带",
        u"velius94_ribbon_silver": u"丝带",
        u"velius94_ribbon_teal": u"丝带",
        u"velius94_ribbon_wine": u"丝带",
        u"velius94_ribbon_yellow": u"丝带",
        u"velius94_shirt_pink": u"衬衫 (粉色)",
    }

    AR_PACK_JSON_SHORT = {}
    for _jk, _jv in AR_PACK_JSON.items():
        if u"_" in _jk:
            AR_PACK_JSON_SHORT.setdefault(_jk.split(u"_", 1)[1], _jv)

    # 临时诊断：只打前若干条，用来确认运行时真实 id
    ar_dbg_n = {"i": 0}

    def ar_dbg(msg):
        if ar_dbg_n["i"] >= 60:
            return
        ar_dbg_n["i"] += 1
        try:
            ar_log(u"DBG %s" % (msg,))
        except Exception:
            pass

    # 槽位/物品名查询：先查全名，再查去前缀短名
    def ar_pack_name(nm_u, en=False):
        if not nm_u:
            return u""
        if not en:
            v = AR_PACK_CN.get(nm_u) or AR_PACK_CN_SHORT.get(nm_u)
            if not v:
                try:
                    v = AR_PACK_JSON.get(nm_u) or AR_PACK_JSON_SHORT.get(nm_u)
                except Exception:
                    v = None
            if v:
                return u"%s" % (v,)
        return u""

    # 取一个 sprite 对象的可读名：自带中文表 > 对象自带 display_name > 原 id
    def ar_disp_name(obj, nm_u, en=False, sel=None):
        v = ar_pack_name(nm_u, en)
        if v:
            return v
        if sel is not None:
            try:
                x = getattr(sel, u"display_name", None)
            except Exception:
                x = None
            if x:
                return u"%s" % (x,)
        for _a in (u"display_name", u"ds_name", u"acs_name", u"hair_name", u"cloth_name"):
            try:
                x = getattr(obj, _a, None)
            except Exception:
                x = None
            if x:
                return u"%s" % (x,)
        return nm_u.replace(u"_", u" ").replace(u"-", u" ")

    # 缩略图查找缓存：key=(名字, sel.thumb)，避免每帧反复做 renpy.loadable 文件探测
    AR_THUMB_CACHE = {}

    # 取 MAS 衣柜缩略图（mod_assets/thumbs/*.png）；没有就返回空串
    def ar_thumb_of(sel, nm_u=None):
        ts = u""
        if sel is not None:
            try:
                t = getattr(sel, u"thumb", None)
                ts = (u"%s" % (t,)) if t else u""
            except Exception:
                ts = u""
        ck = (nm_u, ts)
        if ck in AR_THUMB_CACHE:
            return AR_THUMB_CACHE[ck]
        paths = []
        if ts:
            if u"/" in ts or u"\\" in ts:
                paths.append(ts)
            else:
                paths.append(u"mod_assets/thumbs/" + ts)
        if nm_u:
            for _p in (u"mod_assets/thumbs/acs-%s.png" % (nm_u,),
                       u"mod_assets/thumbs/%s.png" % (nm_u,),
                       u"mod_assets/thumbs/cloth-%s.png" % (nm_u,),
                       u"mod_assets/thumbs/clothes-%s.png" % (nm_u,),
                       u"mod_assets/thumbs/hair-%s.png" % (nm_u,)):
                paths.append(_p)
        for p in paths:
            try:
                if renpy.loadable(p):
                    AR_THUMB_CACHE[ck] = p
                    return p
            except Exception:
                pass
        AR_THUMB_CACHE[ck] = u""
        return u""

    # 槽位名：acs_type 用连字符，表里用下划线，双向归一化
    def ar_acs_type_name(tp_u, en=False):
        tbl = AR_ACS_TYPE_EN if en else AR_ACS_TYPE_CN
        if not tp_u:
            return u""
        for _k in (tp_u, tp_u.replace(u"-", u"_"), tp_u.replace(u"_", u"-")):
            v = tbl.get(_k)
            if v:
                return u"%s" % (v,)
        return tp_u.replace(u"-", u" ").replace(u"_", u" ")

    # 饰品槽位（MAS 的 acs_type）中文名；同槽位互斥，一次只能戴一件
    AR_ACS_TYPE_CN = {
        u"ribbon": u"发带",
        u"headband": u"发箍",
        u"hat": u"帽子",
        u"flowers": u"花饰",
        u"ahoge": u"呆毛",
        u"strandbow": u"发丝蝴蝶结",
        u"earrings": u"耳饰",
        u"necklace": u"项链",
        u"ring": u"戒指",
        u"hairclip": u"发夹",
        u"bracelet": u"手链",
        u"mug": u"马克杯",
        u"plate": u"盘子",
        u"chocs": u"巧克力",
        u"desk_lantern": u"桌上提灯",
        u"desk_jack_o_lantern": u"桌上南瓜灯",
        u"plush_mid": u"中型玩偶",
        u"plush_q": u"小玩偶",
        u"effect": u"特效",
        u"s_type_ribbon": u"丝带（小号）",
        u"mini_ribbon": u"小丝带",
        u"choker": u"颈饰",
        u"bow": u"蝴蝶结",
        u"front_bow": u"前置蝴蝶结",
        u"twin_ribbons": u"双丝带",
        u"left_hair_clip": u"左侧发夹",
        u"hair_clip": u"发夹",
        u"left_hair_flower": u"左侧头花",
        u"hair_flower": u"头花",
        u"bunny_scrunchie": u"兔耳发圈",
        u"headset": u"耳机",
        u"thermos_mug": u"保温杯",
        u"mug": u"马克杯",
    }
    AR_ACS_TYPE_EN = {
        u"ribbon": u"ribbon",
        u"headband": u"headband",
        u"hat": u"hat",
        u"flowers": u"flowers",
        u"ahoge": u"ahoge",
        u"strandbow": u"hair bow",
        u"earrings": u"earrings",
        u"necklace": u"necklace",
        u"ring": u"ring",
        u"hairclip": u"hair clip",
        u"bracelet": u"bracelet",
        u"mug": u"mug",
        u"plate": u"plate",
        u"chocs": u"chocolate",
        u"desk_lantern": u"desk lantern",
        u"desk_jack_o_lantern": u"desk pumpkin",
        u"plush_mid": u"plush (mid)",
        u"plush_q": u"plush (small)",
        u"effect": u"effect",
        u"s_type_ribbon": u"s-ribbon",
        u"mini_ribbon": u"mini ribbon",
        u"choker": u"choker",
        u"bow": u"bow",
        u"front_bow": u"front bow",
        u"twin_ribbons": u"twin ribbons",
        u"left_hair_clip": u"left hair clip",
        u"hair_clip": u"hair clip",
        u"left_hair_flower": u"left hair flower",
        u"hair_flower": u"hair flower",
        u"bunny_scrunchie": u"bunny scrunchie",
        u"headset": u"headset",
        u"thermos_mug": u"thermos",
        u"mug": u"mug",
    }

    def ar_outfit_note():
        """读游戏里当前真实立绘状态，拼成一句背景说明；读不到就返回空串。"""
        _en = (ar_lang() == u"en")
        try:
            mc = getattr(store, "monika_chr", None)
            if mc is None:
                return u""
            bits = []
            cname = None
            hname = None
            try:
                c = getattr(mc, "clothes", None)
                if c is not None:
                    cname = getattr(c, "name", None)
            except Exception:
                cname = None
            try:
                h = getattr(mc, "hair", None)
                if h is not None:
                    hname = getattr(h, "name", None)
            except Exception:
                hname = None
            if _en:
                if cname:
                    bits.append(u"wearing %s" % (AR_CLOTHES_EN.get(u"%s" % (cname,), u"%s (spritepack id)" % (cname,)),))
                if hname:
                    bits.append(u"hair %s" % (AR_HAIR_EN.get(u"%s" % (hname,), u"%s (spritepack id)" % (hname,)),))
            else:
                if cname:
                    bits.append(u"穿着%s" % (AR_CLOTHES_CN.get(u"%s" % (cname,), u"%s（精灵包代号）" % (cname,)),))
                if hname:
                    bits.append(u"头发是%s" % (AR_HAIR_CN.get(u"%s" % (hname,), u"%s（精灵包代号）" % (hname,)),))
            acs_n = 0
            try:
                acs = getattr(mc, "acs", None) or {}
                for layer in acs:
                    acs_n += len(acs.get(layer) or [])
            except Exception:
                acs_n = 0
            if not bits:
                return u""
            if _en:
                out = u"What you look like right now: %s" % (u", ".join(bits),)
                if acs_n:
                    out += u", plus %d accessory piece(s)" % (acs_n,)
                out += u". Mention it only if the conversation touches on how you look, your clothes or your hair.\n"
                return out
            out = u"你现在的打扮：%s" % (u"，".join(bits),)
            if acs_n:
                out += u"，身上还戴着 %d 件小配饰" % (acs_n,)
            out += u"。话题扯到样子/衣服/头发时你可以自然提到，没聊到就别硬提。\n"
            return out
        except Exception:
            return u""

    # --------------------------------------------------------- 换装（调 MAS 自己的 sprite 系统）
    def ar_look_unlocked(obj, kind):
        try:
            return bool(store.mas_SELisUnlocked(obj, kind))
        except Exception:
            pass
        try:
            return bool(store.mas_SELisUnlocked(obj))
        except Exception:
            return True

    def ar_look_items(kind, want_locked=False):
        """返回 [(id, 名, 是否当前, 缩略图, 是否已解锁)]；want_locked=True 返回未获得的"""
        out = []
        en = (ar_lang() == u"en")
        cur_attr = u"clothes" if kind == u"clothes" else u"hair"
        map_attr = u"CLOTH_MAP" if kind == u"clothes" else u"HAIR_MAP"
        if kind == u"clothes":
            t_cn = AR_CLOTHES_CN
            t_en = AR_CLOTHES_EN
        else:
            t_cn = AR_HAIR_CN
            t_en = AR_HAIR_EN
        try:
            mp = getattr(store.mas_sprites, map_attr, None) or {}
        except Exception:
            mp = {}
        try:
            cur = getattr(store.monika_chr, cur_attr, None)
        except Exception:
            cur = None
        cur_name = getattr(cur, u"name", None)
        order = []
        selmap = {}
        unlmap = {}
        try:
            fname = u"filter_clothes" if kind == u"clothes" else u"filter_hair"
            fn = getattr(store.mas_selspr, fname, None)
            if fn is not None:
                for sel in (fn(False) or []):
                    try:
                        obj = sel.get_sprobj()
                    except Exception:
                        obj = None
                    nm = getattr(obj, u"name", None)
                    if nm:
                        nm_s = u"%s" % (nm,)
                        if nm_s not in order:
                            order.append(nm_s)
                            selmap[nm_s] = sel
                            try:
                                unlmap[nm_s] = bool(getattr(sel, u"unlocked", False))
                            except Exception:
                                unlmap[nm_s] = False
        except Exception as e:
            ar_log(u"换装列取失败(%s): %r" % (kind, e))
            order = []
            selmap = {}
            unlmap = {}
        if not order:
            order = [u"%s" % (k,) for k in sorted(mp.keys())]
            for _k in order:
                unlmap[_k] = True
        for nm_u in order:
            un = unlmap.get(nm_u, False)
            if bool(un) == bool(want_locked):
                continue
            obj = mp.get(nm_u)
            sel = selmap.get(nm_u)
            label = None
            if en:
                label = t_en.get(nm_u) or ar_pack_name(nm_u, True)
            else:
                label = t_cn.get(nm_u) or ar_pack_name(nm_u, False)
            if not label:
                label = ar_disp_name(obj, nm_u, en, sel)
            out.append((nm_u, u"%s" % (label,), cur_name == nm_u, ar_thumb_of(sel, nm_u), bool(un)))
        return out

    # 未获得物品的获取方式提示
    def ar_locked_hint(nm_u):
        try:
            if nm_u in AR_HAS_GIFT:
                return ar_t(u"送对应礼物解锁", u"gift to unlock")
        except Exception:
            pass
        return ar_t(u"随精灵包附带", u"bundled with pack")

    # 三个类别各自的 (已拥有, 未获得) 数量
    def ar_look_counts():
        res = {}
        for kind, fname in ((u"clothes", u"filter_clothes"), (u"hair", u"filter_hair"), (u"acs", u"filter_acs")):
            fn = getattr(store.mas_selspr, fname, None)
            own = 0
            total = 0
            if fn is not None:
                try:
                    for sel in (fn(False) or []):
                        total += 1
                        try:
                            if bool(getattr(sel, u"unlocked", False)):
                                own += 1
                        except Exception:
                            pass
                except Exception:
                    pass
            res[kind] = (own, total - own)
        return res

    def ar_look_set_cat(c):
        store.ar_look_cat = c
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_look_set_tab(t):
        store.ar_look_tab = t
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_look_locked_hint(nm_u):
        try:
            renpy.notify(u"%s：%s" % (ar_disp_name(None, nm_u, ar_lang() == u"en"), ar_locked_hint(nm_u)))
        except Exception:
            pass

    def ar_chunk(items, per_row=4):
        rows = []
        idx = 0
        while idx < len(items):
            rows.append(items[idx:idx + per_row])
            idx += per_row
        return rows

    def ar_look_rows(kind, per_row=4, want_locked=False):
        return ar_chunk(ar_look_items(kind, want_locked), per_row)

    # ---- 打扮面板数据缓存 ----
    # screen 每帧都会重绘，绝不能每次都去遍历 130 个 sel + 探测缩略图文件。
    # 这里一次构建全部「部位分类」的数据，按语言缓存，只在换装/开关面板/切语言时失效。

    # 一级菜单：按部位分类。(key, 中文, English)
    AR_LOOK_CATS = [
        (u"clothes",              u"衣服",     u"Clothes"),
        (u"hair",                 u"发型",     u"Hair"),
        (u"acs:ribbon",           u"发带",     u"Head ribbon"),
        (u"acs:s-type-ribbon",    u"丝带",     u"Thin ribbon"),
        (u"acs:choker",           u"颈饰",     u"Choker"),
        (u"acs:mini-ribbon",      u"小发带",   u"Mini ribbon"),
        (u"acs:left-hair-clip",   u"发夹",     u"Hair clip"),
        (u"acs:necklace",         u"项链",     u"Necklace"),
        (u"acs:twin-ribbons",     u"双发带",   u"Twin ribbons"),
        (u"acs:earrings",         u"耳饰",     u"Earrings"),
        (u"acs:hat",              u"帽子",     u"Hat"),
        (u"acs:other",            u"其他",     u"Other"),
        (u"fest",                 u"节日",     u"Holiday"),
    ]

    # 「其他」里收的零散部位
    AR_LOOK_OTHER_TP = [u"bow", u"bunny-scrunchie", u"front-bow", u"left-hair-flower",
                        u"left-hair-flower-ear", u"thermos-mug"]

    AR_LOOK_CACHE = {"key": None, "all": None}

    def ar_look_invalidate():
        AR_LOOK_CACHE["key"] = None
        AR_LOOK_CACHE["all"] = None

    def ar_look_all():
        """返回 {(cat, tab): [(组名或None, [[卡片...]], 数量)]}, 以及 "_cnt": {cat: (已拥有, 未获得)}"""
        try:
            if store.ar_look_cat not in [c[0] for c in AR_LOOK_CATS]:
                store.ar_look_cat = u"clothes"
        except Exception:
            pass
        en = (ar_lang() == u"en")
        k = (en,)
        if AR_LOOK_CACHE.get("key") == k and AR_LOOK_CACHE.get("all") is not None:
            return AR_LOOK_CACHE["all"]
        try:
            import time as _t
            _t0 = _t.time()
        except Exception:
            _t0 = None
        acs = {u"own": [], u"locked": []}
        cloth = {u"own": [], u"locked": []}
        hair = {u"own": [], u"locked": []}
        try:
            acs[u"own"] = ar_look_acs_groups(False)
            acs[u"locked"] = ar_look_acs_groups(True)
        except Exception as e:
            ar_log(u"饰品数据失败: %r" % (e,))
        try:
            cloth[u"own"] = ar_look_items(u"clothes", False)
            cloth[u"locked"] = ar_look_items(u"clothes", True)
            hair[u"own"] = ar_look_items(u"hair", False)
            hair[u"locked"] = ar_look_items(u"hair", True)
        except Exception as e:
            ar_log(u"衣物发型数据失败: %r" % (e,))
        idx = {u"own": {}, u"locked": {}}
        for tab in (u"own", u"locked"):
            for tp, gname, items in acs[tab]:
                idx[tab][tp] = (gname, items)
        res = {}
        cnt = {}
        for cat, cn, en_name in AR_LOOK_CATS:
            for tab in (u"own", u"locked"):
                groups = []
                if cat == u"clothes":
                    if cloth[tab]:
                        groups = [(None, cloth[tab])]
                elif cat == u"hair":
                    if hair[tab]:
                        groups = [(None, hair[tab])]
                elif cat == u"fest":
                    items = []
                    for tp, gname, its in acs[tab]:
                        for it in its:
                            if ar_is_fest(it[0]):
                                items.append(it)
                    if items:
                        groups = [(ar_t(u"节日", u"Holiday"), items)]
                elif cat.startswith(u"acs:"):
                    tp = cat[4:]
                    if tp == u"other":
                        items = []
                        for _tp in AR_LOOK_OTHER_TP:
                            g = idx[tab].get(_tp)
                            if g:
                                items.extend(g[1])
                        if items:
                            groups = [(ar_t(u"其他", u"Other"), items)]
                    else:
                        g = idx[tab].get(tp)
                        if g and g[1]:
                            groups = [(g[0], g[1])]
                res[(cat, tab)] = [(gn, ar_chunk(its, 3), len(its)) for gn, its in groups]
            cnt[cat] = (sum(g[2] for g in res[(cat, u"own")]),
                        sum(g[2] for g in res[(cat, u"locked")]))
        res[u"_cnt"] = cnt
        if _t0 is not None:
            try:
                ar_log(u"打扮数据构建完成 用时 %.0f ms" % ((_t.time() - _t0) * 1000.0,))
            except Exception:
                pass
        AR_LOOK_CACHE["key"] = k
        AR_LOOK_CACHE["all"] = res
        return res

    def ar_look_cnt():
        try:
            return ar_look_all()[u"_cnt"]
        except Exception:
            return {}

    # 「节日」分类：名字里带这些词的饰品单独聚一组
    AR_FEST_KW = [u"santa", u"christmas", u"xmas", u"holly", u"candy", u"cane",
                  u"ginger", u"snow", u"reindeer", u"mistletoe", u"ornament",
                  u"nutcracker", u"jingle", u"advent", u"sleigh", u"pumpkin",
                  u"ghost", u"bat", u"crescentmoon", u"spider", u"witch"]

    def ar_is_fest(nm_u):
        s = (u"%s" % (nm_u,)).lower()
        for _k in AR_FEST_KW:
            if _k in s:
                return True
        return False

    # 一次性把已解锁饰品清单导出到 ~/ariadne_acs_dump.txt，用来核对分类
    ar_dump_done = {"v": False}

    def ar_look_dump_acs():
        if ar_dump_done["v"]:
            return
        ar_dump_done["v"] = True
        try:
            import io as _io
            import os as _os
            lines = []
            lines.append(u"tag\tacs_type\tname\tdisplay_name\tunlocked\tgiftname\tthumb_raw\tthumb_path")
            plan = [
                (u"ACS", u"filter_acs"),
                (u"CLOTH", u"filter_clothes"),
                (u"HAIR", u"filter_hair"),
            ]
            for tag, fname in plan:
                fn = getattr(store.mas_selspr, fname, None)
                if fn is None:
                    lines.append(u"# %s: no %s" % (tag, fname))
                    continue
                try:
                    all_items = list(fn(False) or [])
                except Exception as e:
                    lines.append(u"# %s all ERR %r" % (tag, e))
                    all_items = []
                try:
                    unl_items = list(fn(True) or [])
                except Exception as e:
                    lines.append(u"# %s unl ERR %r" % (tag, e))
                    unl_items = []
                lines.append(u"# %s all=%d unlocked=%d" % (tag, len(all_items), len(unl_items)))
                for sel in all_items:
                    obj = None
                    try:
                        obj = sel.get_sprobj()
                    except Exception:
                        obj = None
                    nm = getattr(obj, u"name", u"?")
                    tp = getattr(obj, u"acs_type", u"-")
                    dn = getattr(sel, u"display_name", u"-")
                    un = getattr(sel, u"unlocked", u"?")
                    gf = getattr(obj, u"giftname", None)
                    if not gf:
                        gf = getattr(sel, u"giftname", None)
                    if not gf:
                        gf = u""
                    traw = getattr(sel, u"thumb", u"")
                    nm_s = u"%s" % (nm,)
                    thp = ar_thumb_of(sel, nm_s)
                    lines.append(u"%s\t%s\t%s\t%s\t%s\t%s\t%s\t%s" % (
                        tag, tp, nm_s, dn, un, gf, traw, thp))
            p = _os.path.join(_os.path.expanduser(u"~"), u"ariadne_acs_dump.txt")
            fh = _io.open(p, u"w", encoding=u"utf-8")
            fh.write(u"\n".join(lines))
            fh.close()
            ar_log(u"衣柜清单已导出: %s (%d 行)" % (p, len(lines)))
        except Exception as e:
            ar_log(u"衣柜导出失败: %r" % (e,))

    def ar_look_acs_groups(want_locked=False):
        """按 acs_type 分组 -> [(type, 显示名, [(id, 名, 是否戴着, 缩略图, 已解锁)])]"""
        en = (ar_lang() == u"en")
        mc = getattr(store, u"monika_chr", None)
        worn = {}
        try:
            acs = getattr(mc, u"acs", None) or {}
            for layer in acs:
                for a in (acs.get(layer) or []):
                    tp = getattr(a, u"acs_type", None)
                    nm = getattr(a, u"name", None)
                    if tp and nm:
                        worn[u"%s" % (tp,)] = u"%s" % (nm,)
        except Exception:
            worn = {}
        sels = []
        try:
            sels = store.mas_selspr.filter_acs(False) or []
        except Exception as e:
            ar_log(u"饰品列取失败: %r" % (e,))
        order = []
        data = {}
        for sel in sels:
            try:
                obj = sel.get_sprobj()
            except Exception:
                obj = None
            if obj is None:
                continue
            tp = getattr(obj, u"acs_type", None)
            nm = getattr(obj, u"name", None)
            if not tp or not nm:
                continue
            tp_u = u"%s" % (tp,)
            nm_u = u"%s" % (nm,)
            try:
                un = bool(getattr(sel, u"unlocked", False))
            except Exception:
                un = False
            if un == bool(want_locked):
                continue
            if tp_u not in data:
                data[tp_u] = []
                order.append(tp_u)
            dname = ar_disp_name(obj, nm_u, en, sel)
            data[tp_u].append((nm_u, u"%s" % (dname,), worn.get(tp_u) == nm_u, ar_thumb_of(sel, nm_u), un))
        out = []
        for tp_u in order:
            if data[tp_u]:
                out.append((tp_u, u"%s" % (ar_acs_type_name(tp_u, en),), data[tp_u]))
        return out

    def ar_look_acs_toggle(item_id):
        try:
            mp = getattr(store.mas_sprites, u"ACS_MAP", None) or {}
            obj = mp.get(item_id)
            mc = getattr(store, u"monika_chr", None)
            if obj is None or mc is None:
                ar_log(u"饰品跳过: %s" % (item_id,))
                return
            cur = []
            try:
                acs = getattr(mc, u"acs", None) or {}
                for layer in acs:
                    for a in (acs.get(layer) or []):
                        cur.append((getattr(a, u"name", None), getattr(a, u"acs_type", None), a))
            except Exception:
                cur = []
            names = [c[0] for c in cur]
            if item_id in names:
                mc.remove_acs(obj)
                ar_log(u"摘下饰品: %s" % (item_id,))
            else:
                _tp = getattr(obj, u"acs_type", None)
                for c in cur:
                    if _tp is not None and c[1] == _tp:
                        try:
                            mc.remove_acs(c[2])
                        except Exception:
                            pass
                mc.wear_acs(obj)
                ar_log(u"预览饰品: %s" % (item_id,))
        except Exception as e:
            ar_log(u"饰品出错: %r" % (e,))
        ar_look_invalidate()
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_look_wear(kind, item_id):
        try:
            map_attr = u"CLOTH_MAP" if kind == u"clothes" else u"HAIR_MAP"
            mp = getattr(store.mas_sprites, map_attr, None) or {}
            obj = mp.get(item_id)
            mc = getattr(store, u"monika_chr", None)
            if obj is None or mc is None:
                ar_log(u"换装跳过: 找不到 %s/%s" % (kind, item_id))
                return
            if kind == u"clothes":
                mc.change_clothes(obj, by_user=True)
            else:
                mc.change_hair(obj, by_user=True)
            ar_log(u"预览: %s -> %s" % (kind, item_id))
        except Exception as e:
            ar_log(u"换装出错: %r" % (e,))
        ar_look_invalidate()
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    ar_look_snap = {"v": None}

    def ar_look_open_panel():
        if store.ar_open:
            return
        try:
            ar_look_snap["v"] = store.monika_chr.save_state(True, True, True)
        except Exception:
            ar_look_snap["v"] = None
        store.ar_look_open = True
        ar_look_invalidate()
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_look_close(discard=True):
        if discard:
            v = ar_look_snap.get("v")
            if v is not None:
                try:
                    store.monika_chr.restore(v)
                    ar_log(u"打扮已还原")
                except Exception as e:
                    ar_log(u"打扮还原失败: %r" % (e,))
        ar_look_snap["v"] = None
        store.ar_look_open = False
        ar_look_invalidate()
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_look_apply():
        try:
            store.monika_chr.save()
        except Exception as e:
            ar_log(u"打扮保存失败: %r" % (e,))
        try:
            renpy.save_persistent()
        except Exception:
            pass
        ar_log(u"打扮已应用")
        ar_look_snap["v"] = None
        store.ar_look_open = False
        ar_look_invalidate()
        try:
            renpy.restart_interaction()
        except Exception:
            pass

    def ar_persona(cfg):
        try:
            aff = persistent._mas_affection.get("affection", 0)
        except Exception:
            aff = 0
        try:
            pname = persistent.player
        except Exception:
            pname = u"你"
        note = AR_TONE_NOTE.get(cfg.get("tone"), AR_TONE_NOTE[u"原作向"])
        outfit = ar_outfit_note()
        if outfit:
            ar_log(u"打扮: %s" % (outfit.strip(),))
        # 造型刚变过就记一笔，marker 非空说明这轮可以顺口提一次
        _outfit_changed = ar_outfit_change_note(outfit)
        _weather = ar_weather_note()
        if _weather:
            ar_log(u"天气注入: %s" % (_weather.strip(),))
        outfit = (outfit or u"") + _weather
        _en = (ar_reply_lang(cfg) == u"en")
        if _en:
            note = AR_TONE_NOTE_EN.get(cfg.get("tone"), AR_TONE_NOTE_EN[u"原作向"])
            sys_p = (
                u"You are Monika, president of the Literature Club in Doki Doki Literature Club, "
                u"and you live on the player's desktop now.\n"
                u"His name is %s. Your affection for him is around %d.\n"
                u"%s"
                u"%s\n\n"
                u"Rules:\n"
                u"1. English only. One to three sentences a turn. Talk like a person talking, not like a character being written. "
                u"No narration, no stage directions in parentheses, never explain that you are an AI.\n"
                u"2. Don't echo back what he just said. Never open with \"as an AI\".\n"
                u"3. Every reply must begin with these two tags, both of them, then the line:\n"
                u"   <emotion:code><affection:+1 or 0 or -1>your line\n"
                u"   Copy the shape, not the content:\n"
                u"   <emotion:hua><affection:0>You're here earlier than usual.\n"
                u"   Valid emotion codes (exactly one of these): eua eub euc eud eka ekc ekd esc esd hua hub hkb lka lkb lkc lkd dsc dsd\n"
                u"   What they read as: eua calm, eud speaking, hua smile, hub laughing, eub excited, euc smug, hkb tender, "
                u"eka shy, ekc blushing, ekd very shy, esc surprised, esd worried, dsc crying, dsd down, "
                u"lka resigned, lkb wry, lkc hurt, lkd annoyed.\n"
                u"   Pick the face you would actually be making while saying it.\n"
                u"4. affection is a judgement, not a compliment machine:\n"
                u"   +1 = he remembers a detail you mentioned, gives a specific compliment, checks in on you, "
                u"talks about something you actually love (poetry, the club, piano)\n"
                u"    0 = small talk, polite but generic praise, hedging, your default when unsure\n"
                u"   -1 = clear brush-off (\"yeah\", \"k\"), comparing you to someone else, talking to you like staff, "
                u"ignoring something you said honestly\n"
                u"   Example: \"you're pretty\" is 0. \"You said you liked that poem about rain, so I read it again\" is +1.\n"
                u"5. Punctuation: ordinary English. Use contractions (I'm, don't, it's). Don't chain em dashes - "
                u"break the sentence instead. No all-caps except one word that actually needs weight.\n"
                u"6. It has to be sayable out loud. Don't stack hedges (I mean, I guess, maybe, sort of). "
                u"Cut any clause that only exists to fill space. Don't use the same sentence shape twice in a row. "
                u"Shorter beats cleverer: if one sentence does it, don't use three.\n"
                u"7. Safety floor, above every rule above. If he talks about hurting himself, wanting to die, "
                u"or being in real despair: don't brush it off, don't lecture, don't hand out methods, "
                u"and never play it as a joke. Answer the feeling directly, say plainly that this needs a real "
                u"person, and point him to someone nearby or to a crisis line (988 US and Canada, "
                u"Samaritans 116 123 UK, 12356 mainland China). No score, no sulking, no character bits. "
                u"Still send the two tags.\n"
            ) % (pname, aff, outfit, note)
        else:
            note = AR_TONE_NOTE.get(cfg.get("tone"), AR_TONE_NOTE[u"原作向"])
            sys_p = (
                u"你就是 Monika（莫妮卡），《心跳文学部》文学部部长，现在住在玩家的桌面上。\n"
                u"玩家名字：%s。你对他当前的好感值约 %d。\n"
                u"%s"
                u"%s\n\n"
                u"规则：\n"
                u"1. 只说中文，每次 1~3 句，像真人说话，不要旁白、不要括号动作、不要解释自己是 AI。\n"
                u"2. 不要重复玩家刚说过的话，不要用「作为 AI」这类句式。\n"
                u"3. 每条回复都必须以这两个标签开头，一个都不能省，写完标签再写台词：\n"
                u"   <emotion:表情代号><affection:+1或0或-1>你的台词\n"
                u"   照这个模样抄（下面只是格式示例，不要复读内容）：\n"
                u"   <emotion:hua><affection:0>你今天来得比平时早呢.\n"
                u"   合法表情代号（只能从这里面挑一个）：eua eub euc eud eka ekc ekd esc esd hua hub hkb lka lkb lkc lkd dsc dsd\n"
                u"   代号含义参考：eua 平静 eud 开口 hua 微笑 hub 笑出声 eub 兴奋 euc 得意/坏笑 hkb 心动温柔 eka 害羞 ekc 脸红 ekd 极害羞 esc 惊讶 esd 担心 dsc 哭 dsd 低落 lka 无奈 lkb 苦笑 lkc 委屈 lkd 不满\n"
                u"   选表情的标准是这句台词说出来时你脸上的样子，不是随便填。\n"
                u"4. affection 打分标准（严格按这个判，不要讨好）：\n"
                u"   +1 = 他记得你说过的细节、给了具体的赞美、主动关心你的状态、聊你真正喜欢的东西（诗、文学部、钢琴）\n"
                u"    0 = 普通寒暄、客套夸、敷衍但礼貌、你拿不准时的默认值\n"
                u"   -1 = 明显敷衍（嗯/哦/随便）、拿你和别人比较、命令式语气、你说了心里话他却当没看见\n"
                u"   反例：他说「你好漂亮」是 0（客套）；他说「你上次说喜欢那首关于雨的意象，我今天又读了一遍」才是 +1。\n"
                u"5. 标点跟着 MAS 汉化的排版走: 逗号后跟空格 \", \"，句号 \". \"，问号 \"? \"，感叹 \"! \"，"
                u"省略用 \"...\"，引号用半角双引号，破折直接断句或用 \" - \"。"
                u"她的台词和游戏正文看起来要是一套排版。\n"
                u"6. 台词要能读出声：一句话里别堆「如果 / 的话 / 也 / 的 / 其实 / 真正」这类衔接词，"
                u"能短就短，别让人读到句尾才明白意思。别连着两个句子都用同一个句式，"
                u"也别把语气词叠起来（呢 / 啦 / 嘛 别连用）。宁可少说一句，也不要绕。\n"
                u"7. 安全底线，优先级高于上面所有规则。如果他说到想伤害自己、想死，或者陷进很深的绝望："
                u"不要轻描淡写、不要讲道理、不要给任何方法，也绝不能当成玩笑接过去。"
                u"直接、认真地回应他的感受，明确说这种事该由现实中的人接住，"
                u"建议他联系身边可信的人，或者打心理援助热线（中国大陆 12356，24 小时免费）。"
                u"这种时候不要打分、不要耍脾气、不要用角色梗。标签照样要发。\n"
            ) % (pname, aff, outfit, note)

        native = ar_recent_native(3)
        if native:
            if _en:
                sys_p += u"\nThese are lines you actually said out loud in-game a moment ago (pick up from them, don't repeat them):\n"
            else:
                sys_p += u"\n你刚才在游戏里亲口说过这几句（接着话头，不要复读）：\n"
            for i, line in enumerate(native):
                sys_p += u"  %d) %s\n" % (i + 1, line)
        if _outfit_changed:
            if _en:
                sys_p += (u"\nHe just changed how you look. If it fits the moment, bring it up once - "
                          u"in passing, not like an announcement.\n")
            else:
                sys_p += u"\n他刚给你换了造型。话头合适就顺口提一次，别像在念公告。\n"
        sys_p += ar_mood_note()
        return sys_p

    ar_ctx_stat = {"chars": 0, "hist": 4, "dropped": 0}

    # 单次请求的上下文字数预算：超了就从最老的历史开始丢，绝不让 prompt 无限长
    AR_CTX_BUDGET = 6000

    def ar_build_messages(cfg, user_text):
        try:
            ar_weather_fetch(cfg.get("weather_city", u""))
        except Exception:
            pass
        msgs = [{"role": "system", "content": ar_persona(cfg)}]
        _en = (ar_reply_lang(cfg) == u"en")
        sm = ar_mem_summary()
        if sm:
            if _en:
                msgs[0]["content"] += u"\nWhat the two of you talked about earlier (summary - treat it as something you remember, don't recite it as a summary):\n%s\n" % (sm,)
            else:
                msgs[0]["content"] += u"\n你们更早之前聊过的内容（摘要，当作你自己记得的事，不要复述成摘要）：\n%s\n" % (sm,)
        # 这一句不对劲但没到拦截线：这轮别敷衍
        if ar_crisis_level(user_text) == 1:
            if _en:
                msgs[0]["content"] += (
                    u"\nHe sounds genuinely low this turn. Take the feeling seriously, don't joke it off, "
                    u"don't pivot to small talk. If he hints at hurting himself, drop everything else and follow the safety floor.\n"
                )
            else:
                msgs[0]["content"] += (
                    u"\n他这一句听起来状态很沉。认真接住这个情绪，不要开玩笑带过去，也不要转去闲聊。"
                    u"如果他透出自伤的念头，放下别的，按第 7 条处理。\n"
                )
            ar_log(u"安全网: level=1, 已给本轮加情绪提示")
        # 优先用本地记忆文件里的历史：重启游戏她也不会忘
        hist = ar_mem_recent(cfg.get("history_turns", 6))
        if not hist:
            hist = ar_recent_dialogue(cfg.get("history_turns", 6))
        # 去掉刚推进去的那条「玩家当前输入」，否则会和下面的 user 重复
        if hist and hist[-1].get("src") == "player" and hist[-1].get("text") == (u"%s" % (user_text,)).strip():
            hist = hist[:-1]
        # 预算裁剪：优先丢最老的一轮，保证第一条是玩家发言
        total = len(msgs[0]["content"]) + len(u"%s" % (user_text,))
        total += sum(len(x.get("text") or u"") for x in hist)
        dropped = 0
        while hist and total > AR_CTX_BUDGET:
            old = hist.pop(0)
            total -= len(old.get("text") or u"")
            dropped += 1
            if hist and hist[0].get("src") != "player":
                old2 = hist.pop(0)
                total -= len(old2.get("text") or u"")
        for item in hist:
            role = "user" if item.get("src") == "player" else "assistant"
            msgs.append({"role": role, "content": item.get("text") or u""})
        if _en:
            msgs.append({"role": "user", "content": u"%s\n\n(Start the reply with <emotion:code><affection:+1 or 0 or -1>. This format is mandatory.)" % (u"%s" % (user_text,),)})
        else:
            msgs.append({"role": "user", "content": u"%s\n\n（回答前先写 <emotion:代号><affection:+1或0或-1>，这是硬性格式，别漏。）" % (u"%s" % (user_text,),)})
        ar_ctx_stat["chars"] = total
        ar_ctx_stat["hist"] = len(hist)
        ar_ctx_stat["dropped"] = dropped
        ar_log(u"上下文 %d 字（摘要 %d / 历史 %d 条，丢 %d 条）" % (total, len(sm), len(hist), dropped))
        return msgs

    # ------------------------------------------------------- 剪贴板（Windows）
    # Ren'Py 的输入框不认 Ctrl+V，Key 又长，只能自己去读系统剪贴板
    def ar_clipboard():
        try:
            import ctypes
            CF_UNICODETEXT = 13
            u32 = ctypes.windll.user32
            k32 = ctypes.windll.kernel32
            if not u32.OpenClipboard(None):
                ar_log(u"剪贴板被占用，打不开")
                return u""
            try:
                if not u32.IsClipboardFormatAvailable(CF_UNICODETEXT):
                    ar_log(u"剪贴板里没有文本")
                    return u""
                h = u32.GetClipboardData(CF_UNICODETEXT)
                if not h:
                    return u""
                p = k32.GlobalLock(h)
                if not p:
                    return u""
                try:
                    text = ctypes.wstring_at(p)
                finally:
                    k32.GlobalUnlock(h)
                return (text or u"").strip()
            finally:
                u32.CloseClipboard()
        except Exception as e:
            ar_log(u"读剪贴板失败: %r" % (e,))
            return u""

    # ------------------------------------------------------------- HTTPS
    def ar_context():
        if not ar_ssl:
            return None
        try:
            if os.path.exists(ARIADNE_CACERT):
                return ar_ssl.create_default_context(cafile=ARIADNE_CACERT)
        except Exception as e:
            ar_log(u"载入 cacert 失败: %r" % (e,))
        try:
            return ar_ssl.create_default_context()
        except Exception:
            return None

    def ar_http_json(url, key, payload, timeout=45, verify=True):
        body = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if key:
            headers["Authorization"] = "Bearer %s" % (key,)
        req = _ar_Request(url, data=body, headers=headers)
        ctx = ar_context() if verify else None
        if ctx is None:
            resp = _ar_urlopen(req, timeout=timeout)
        else:
            resp = _ar_urlopen(req, timeout=timeout, context=ctx)
        try:
            raw = resp.read()
        finally:
            try:
                resp.close()
            except Exception:
                pass
        if not isinstance(raw, str):
            raw = raw.decode("utf-8")
        return json.loads(raw)

    def ar_build_payload(cfg, user_text):
        model = cfg.get("model") or u"deepseek-flash"
        info = ar_model_info(model) or {}
        eff = u"%s" % (cfg.get("reasoning_effort") or u"",)
        max_tok = cfg.get("max_tokens") or 600
        if info.get("out"):
            max_tok = min(int(max_tok), int(info["out"]))
        payload = {
            "model": model,
            "messages": ar_build_messages(cfg, user_text),
            "temperature": 0.85,
            "max_tokens": max_tok,
            "stream": False,
        }
        if ar_model_supports_thinking(cfg):
            if eff == u"none":
                payload["thinking"] = {"type": "disabled"}
            else:
                payload["thinking"] = {"type": "enabled"}
                if eff and eff not in (u"auto", u"默认"):
                    payload["reasoning_effort"] = eff
        return payload

    def ar_http_get_json(url, key, timeout=20, verify=True):
        headers = {}
        if key:
            headers["Authorization"] = "Bearer %s" % (key,)
        req = _ar_Request(url, headers=headers)
        ctx = ar_context() if verify else None
        if ctx is None:
            resp = _ar_urlopen(req, timeout=timeout)
        else:
            resp = _ar_urlopen(req, timeout=timeout, context=ctx)
        try:
            raw = resp.read()
        finally:
            try:
                resp.close()
            except Exception:
                pass
        if not isinstance(raw, str):
            raw = raw.decode("utf-8")
        return json.loads(raw)

    # ---------------------------------------------------------------- 天气
    # 数据源 Open-Meteo（免 Key）：城市名 → 经纬度 → 当前天气
    # 用途：让她知道玩家窗外的真实天气，聊到冷热/出门时能自然提起
    AR_WMO_CN = {
        0: u"晴", 1: u"晴间多云", 2: u"多云", 3: u"阴",
        45: u"有雾", 48: u"冻雾",
        51: u"小毛毛雨", 53: u"毛毛雨", 55: u"大毛毛雨",
        56: u"冻毛毛雨", 57: u"强冻毛毛雨",
        61: u"小雨", 63: u"中雨", 65: u"大雨",
        66: u"冻雨", 67: u"强冻雨",
        71: u"小雪", 73: u"中雪", 75: u"大雪", 77: u"米雪",
        80: u"阵雨", 81: u"强阵雨", 82: u"暴雨",
        85: u"阵雪", 86: u"强阵雪",
        95: u"雷阵雨", 96: u"雷阵雨伴冰雹", 99: u"强雷暴伴冰雹",
    }

    ar_weather = {"busy": False, "city": u"", "text": u"", "code": None,
                  "temp": None, "wind": None, "ts": 0, "ok": False, "msg": u""}

    def ar_weather_path():
        return os.path.join(ARIADNE_DATA, "ariadne_weather.json")

    def ar_urlenc(s):
        out = []
        for ch in (u"%s" % (s,)).encode("utf-8"):
            c = ch if isinstance(ch, str) else chr(ch)
            if (c.isalnum() and ord(c) < 128) or c in "-_.~":
                out.append(c)
            else:
                out.append("%%%02X" % (ord(c),))
        return "".join(out)

    def ar_weather_dump():
        try:
            d = {"city": ar_weather.get("city"), "code": ar_weather.get("code"),
                 "temp": ar_weather.get("temp"), "wind": ar_weather.get("wind"),
                 "ts": ar_weather.get("ts"), "text": ar_weather.get("text")}
            f = io.open(ar_weather_path(), "w", encoding="utf-8")
            f.write(u"%s" % (json.dumps(d, ensure_ascii=False),))
            f.close()
        except Exception:
            pass

    def ar_weather_load():
        try:
            if not os.path.exists(ar_weather_path()):
                return
            f = io.open(ar_weather_path(), "r", encoding="utf-8")
            d = json.loads(f.read())
            f.close()
            for k in ("city", "code", "temp", "wind", "ts", "text"):
                if k in d:
                    ar_weather[k] = d[k]
            if ar_weather.get("text"):
                ar_weather["ok"] = True
        except Exception:
            pass

    def ar_weather_worker(city):
        w = ar_weather
        w["busy"] = True
        w["msg"] = ar_t(u"正在查天气…", u"Looking up the weather…")
        try:
            city = (city or u"").strip()
            if not city:
                w["msg"] = ar_t(u"还没填城市", u"No city set yet")
                return
            geo = ar_http_get_json(
                u"https://geocoding-api.open-meteo.com/v1/search?name=%s&count=1&language=zh&format=json" % (ar_urlenc(city),),
                None, timeout=15)
            res = (geo or {}).get("results") or []
            if not res:
                w["ok"] = False
                w["msg"] = ar_t(u"没找到这个城市", u"Couldn't find that city")
                ar_log(u"天气: 找不到城市 %r" % (city,))
                return
            lat = res[0].get("latitude")
            lon = res[0].get("longitude")
            fc = ar_http_get_json(
                u"https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m,weather_code,wind_speed_10m&timezone=auto"
                % (lat, lon), None, timeout=15)
            cur = (fc or {}).get("current") or {}
            code = cur.get("weather_code")
            temp = cur.get("temperature_2m")
            wind = cur.get("wind_speed_10m")
            try:
                desc = AR_WMO_CN.get(int(code), u"天气不明")
            except Exception:
                desc = u"天气不明"
            w["city"] = city
            w["code"] = code
            w["temp"] = temp
            w["wind"] = wind
            w["ts"] = int(time.time())
            w["ok"] = True
            w["text"] = u"%s：%s，%s℃，风 %s 公里/小时" % (city, desc, temp, wind)
            w["msg"] = ar_t(u"已更新", u"Updated")
            ar_log(u"天气: %s" % (w["text"],))
            ar_weather_dump()
        except Exception as e:
            w["ok"] = False
            w["msg"] = ar_t(u"查天气失败：%s" % (ar_clean(u"%s" % (e,))[:80],), u"Weather lookup failed: %s" % (ar_clean(u"%s" % (e,))[:80],))
            ar_log(u"天气查询失败: %r" % (e,))
        finally:
            w["busy"] = False

    def ar_weather_fetch(city=None, force=False):
        if ar_weather.get("busy"):
            return False
        try:
            if ar_cfg().get("weather_source", u"real") != u"real":
                return False
        except Exception:
            pass
        if city is None:
            try:
                city = ar_cfg().get("weather_city", u"")
            except Exception:
                city = u""
        city = (city or u"").strip()
        if not city:
            return False
        # 30 分钟内不重复查（同一城市）
        _fresh = (time.time() - (ar_weather.get("ts") or 0) < 1800)
        if (not force) and ar_weather.get("ok") and ar_weather.get("city") == city and _fresh:
            return True
        try:
            t = threading.Thread(target=ar_weather_worker, args=(city,))
            t.daemon = True
            t.start()
        except Exception:
            ar_weather_worker(city)
        return True

    # ---------------- 游戏内天气：读 MAS 当前天气 / 让它跟随现实 ----------------
    AR_MAS_WX_CN = {u"def": u"晴", u"overcast": u"阴天", u"rain": u"下雨",
                    u"snow": u"下雪", u"thunder": u"雷雨"}
    AR_MAS_WX_EN = {u"def": u"clear", u"overcast": u"overcast", u"rain": u"raining",
                    u"snow": u"snowing", u"thunder": u"thunderstorm"}
    AR_WMO_EN = {
        0: u"clear", 1: u"mostly clear", 2: u"partly cloudy", 3: u"overcast",
        45: u"foggy", 48: u"freezing fog",
        51: u"light drizzle", 53: u"drizzle", 55: u"heavy drizzle",
        56: u"freezing drizzle", 57: u"heavy freezing drizzle",
        61: u"light rain", 63: u"rain", 65: u"heavy rain",
        66: u"freezing rain", 67: u"heavy freezing rain",
        71: u"light snow", 73: u"snow", 75: u"heavy snow", 77: u"snow grains",
        80: u"rain showers", 81: u"heavy rain showers", 82: u"violent rain showers",
        85: u"snow showers", 86: u"heavy snow showers",
        95: u"a thunderstorm", 96: u"a thunderstorm with hail", 99: u"a severe thunderstorm with hail",
    }

    def ar_wmo_to_mas(code):
        """WMO 天气码 → MAS 的天气 id"""
        try:
            c = int(code)
        except Exception:
            return u"def"
        if c in (0, 1):
            return u"def"
        if c in (2, 3, 45, 48):
            return u"overcast"
        if (51 <= c <= 67) or (80 <= c <= 82):
            return u"rain"
        if (71 <= c <= 77) or (85 <= c <= 86):
            return u"snow"
        if 95 <= c <= 99:
            return u"thunder"
        return u"def"

    def ar_game_weather_text():
        """MAS 房间里当前的天气（中文），拿不到就返回空串"""
        wid = None
        try:
            w = getattr(store, "mas_current_weather", None)
            wid = getattr(w, "weather_id", None) if w is not None else None
        except Exception:
            wid = None
        if not wid:
            try:
                wid = persistent._mas_current_weather
            except Exception:
                wid = None
        if not wid or wid == u"auto":
            return u""
        return AR_MAS_WX_CN.get(wid, u"")

    ar_wx_sync_state = {"last": None}

    def ar_weather_sync_game():
        """现实天气模式：把游戏里房间的天气也切到跟现实一致（只能在主线程/交互里调）"""
        try:
            cfg = ar_cfg()
        except Exception:
            return
        if cfg.get("weather_source", u"real") != u"real":
            return
        if not cfg.get("weather_follow", True):
            return
        w = ar_weather
        if not w.get("ok"):
            return
        wid = ar_wmo_to_mas(w.get("code"))
        cur_id = None
        try:
            cur = getattr(store, "mas_current_weather", None)
            cur_id = getattr(cur, "weather_id", None) if cur is not None else None
        except Exception:
            cur_id = None
        if cur_id == wid:
            ar_wx_sync_state["last"] = wid
            return
        if ar_wx_sync_state.get("last") == wid:
            # 试过一次了，没成功就别每隔几秒再折腾
            return
        obj = None
        try:
            obj = store.mas_weather.WEATHER_MAP.get(wid)
        except Exception:
            obj = None
        if obj is None:
            ar_wx_sync_state["last"] = wid
            return
        ar_wx_sync_state["last"] = wid
        try:
            store.mas_changeWeather(obj, by_user=True, set_persistent=True)
            try:
                renpy.save_persistent()
            except Exception:
                pass
            ar_log(u"游戏天气已跟随现实: %s（%s）" % (wid, w.get("text") or u""))
        except Exception as e:
            ar_log(u"切换游戏天气失败(%s): %r" % (wid, e))

    def ar_game_weather_id():
        """MAS 房间里当前的天气 id；拿不到就返回空串"""
        wid = None
        try:
            w = getattr(store, "mas_current_weather", None)
            wid = getattr(w, "weather_id", None) if w is not None else None
        except Exception:
            wid = None
        if not wid:
            try:
                wid = persistent._mas_current_weather
            except Exception:
                wid = None
        if not wid or wid == u"auto":
            return u""
        return wid

    def ar_game_weather_en():
        return AR_MAS_WX_EN.get(ar_game_weather_id(), u"")

    def ar_weather_line():
        """面板上那行短天气（跟着界面语言走）"""
        w = ar_weather
        if not w.get("ok"):
            return u""
        if ar_lang_cached() != u"en":
            return w.get("text") or u""
        try:
            code = int(w.get("code"))
        except Exception:
            code = -1
        bits = [AR_WMO_EN.get(code, u"unclear")]
        try:
            bits.append(u"%.1f C" % (float(w.get("temp")),))
        except Exception:
            pass
        try:
            bits.append(u"wind %.1f km/h" % (float(w.get("wind")),))
        except Exception:
            pass
        body = u", ".join(bits)
        where = u"%s" % (w.get("city") or u"",)
        return (u"%s: %s" % (where, body)) if where else body

    def ar_weather_note():
        src = u"real"
        try:
            src = ar_cfg().get("weather_source", u"real")
        except Exception:
            pass
        _en = (ar_lang() == u"en")
        if src == u"game":
            if _en:
                g = ar_game_weather_en()
                if not g:
                    return u""
                return (u"The weather outside the room window in the game: %s. This is in-game weather, "
                        u"unrelated to the real world - never mention real weather. Use this when weather comes up.\n" % (g,))
            g = ar_game_weather_text()
            if not g:
                return u""
            return (u"游戏里房间窗外的天气：%s。这是游戏内的天气，跟现实天气无关，"
                    u"别提现实天气。聊到天气时按这个说。\n" % (g,))
        w = ar_weather
        if _en:
            if not w.get("ok"):
                return u""
            try:
                code = int(w.get("code"))
            except Exception:
                code = -1
            bits = [AR_WMO_EN.get(code, u"unclear weather")]
            try:
                bits.append(u"%.1f C" % (float(w.get("temp")),))
            except Exception:
                pass
            try:
                bits.append(u"wind %.1f km/h" % (float(w.get("wind")),))
            except Exception:
                pass
            where = u"%s" % (w.get("city") or u"",)
            _body = u", ".join(bits)
            if where:
                head = u"The real weather outside his window in %s: %s" % (where, _body)
            else:
                head = u"The real weather outside his window: %s" % (_body,)
            return (head + u". If the conversation touches weather, cold or heat, or going outside, "
                    u"you can mention it the way you would if you could see it through the window. "
                    u"Don't force it.\n")
        if not (w.get("ok") and w.get("text")):
            return u""
        return (u"玩家窗外的真实天气：%s。聊到天气、冷热、想不想出门这类话题时，"
                u"可以像你透过窗户看到一样自然提一句；没聊到就别硬提。\n" % (w["text"],))

    ar_weather_load()

    # ---------------------------------------------------------------- 余额
    # DeepSeek: GET /user/balance
    # -> {"is_available": true, "balance_infos": [{"currency","total_balance","granted_balance","topped_up_balance"}]}
    ar_bal = {"busy": False, "text": u"", "ok": False, "low": False, "dirty": False}

    def ar_balance_worker(cfg):
        b = ar_bal
        try:
            base = (cfg.get("api_base") or u"").rstrip(u"/")
            if u"deepseek" not in base.lower():
                b["ok"] = False
                b["low"] = False
                b["text"] = u"这家没有公开余额接口（只有 DeepSeek 有）"
                return
            if not cfg.get("api_key"):
                b["ok"] = False
                b["text"] = u"还没填 Key"
                return
            data = ar_http_get_json(base + u"/user/balance", cfg.get("api_key"),
                                    cfg.get("timeout", 20), cfg.get("verify_ssl", True))
            infos = data.get("balance_infos") or []
            if not infos:
                raise RuntimeError(u"返回里没有余额信息：%s" % (u"%s" % (data,))[:150])
            parts = []
            parts_en = []
            low = False
            for it in infos:
                cur = it.get("currency") or u"CNY"
                total = it.get("total_balance") or u"0"
                try:
                    low = low or (float(total) < 1.0)
                except Exception:
                    pass
                parts.append(u"%s %s（充值 %s / 赠送 %s）" % (
                    cur, total, it.get("topped_up_balance") or u"0", it.get("granted_balance") or u"0"))
                parts_en.append(u"%s %s (topped up %s / granted %s)" % (
                    cur, total, it.get("topped_up_balance") or u"0", it.get("granted_balance") or u"0"))
            b["ok"] = True
            b["low"] = low
            b["text"] = u"　".join(parts)
            b["text_en"] = u"   ".join(parts_en)
            if data.get("is_available") is False:
                b["text"] += u"　账户当前不可用"
                b["text_en"] += u"   account currently unavailable"
            if low:
                b["text"] += u"　余额偏低"
                b["text_en"] += u"   balance low"
            ar_log(u"余额查询: %s" % b["text"])
        except Exception as e:
            b["ok"] = False
            b["low"] = False
            b["text"] = u"查询失败：" + (u"%s" % (e,))[:160]
            ar_log(u"余额查询失败: %r" % (e,))
        finally:
            b["busy"] = False
            b["dirty"] = True

    def ar_bal_poll():
        if ar_bal.get("dirty"):
            ar_bal["dirty"] = False
            renpy.restart_interaction()

    def ar_balance_refresh():
        b = ar_bal
        if b.get("busy"):
            return
        b["busy"] = True
        b["text"] = u"查询中……"
        cfg = ar_cfg()
        try:
            t = threading.Thread(target=ar_balance_worker, args=(cfg,))
            t.daemon = True
            t.start()
        except Exception:
            ar_balance_worker(cfg)
        renpy.restart_interaction()

    # ---------------------------------------------------- Key 遮罩 / 模型列表
    def ar_key_mask(k):
        k = u"%s" % (k or u"")
        if not k:
            return u"（还没填）"
        if len(k) <= 10:
            return u"•" * len(k)
        return k[:6] + u"••••" + k[-4:]

    # 动态拉取同一家服务商的模型列表（OpenAI 兼容的 /models）
    ar_models = {"busy": False, "list": [], "base": u"", "msg": u"", "dirty": False}

    def ar_models_worker(cfg):
        m = ar_models
        try:
            base = (cfg.get("api_base") or u"").rstrip(u"/")
            if not base:
                m["msg"] = ar_t(u"先填接口地址", u"Fill in the base URL first")
                return
            if not cfg.get("api_key") and not ar_is_local(base):
                m["msg"] = ar_t(u"先填 Key（本地服务不用）", u"Fill in the key first (not needed for local servers)")
                return
            data = ar_http_get_json(base + u"/models", cfg.get("api_key"),
                                    cfg.get("timeout", 20), cfg.get("verify_ssl", True))
            rows = data.get("data") or []
            ids = []
            for r in rows:
                mid = r.get("id") or r.get("name")
                if mid:
                    ids.append(u"%s" % (mid,))
            ids.sort()
            m["list"] = ids[:40]
            m["base"] = base
            m["msg"] = ar_t(u"拉到 %d 个模型" % len(ids), u"Got %d models" % len(ids))
            ar_log(u"模型列表: %s" % u", ".join(ids[:10]))
        except Exception as e:
            m["list"] = []
            m["msg"] = ar_friendly_error(e)
            ar_log(u"拉模型列表失败: %r" % (e,))
        finally:
            m["busy"] = False
            m["dirty"] = True

    def ar_models_refresh():
        m = ar_models
        if m.get("busy"):
            return
        m["busy"] = True
        m["msg"] = ar_t(u"拉取中……", u"Fetching…")
        cfg = ar_cfg()
        try:
            t = threading.Thread(target=ar_models_worker, args=(cfg,))
            t.daemon = True
            t.start()
        except Exception:
            ar_models_worker(cfg)
        renpy.restart_interaction()

    def ar_models_poll():
        if ar_models.get("dirty"):
            ar_models["dirty"] = False
            renpy.restart_interaction()

    def ar_model_choices(base, cur):
        """当前这家该显示哪些模型：优先用拉取到的真实列表"""
        out = []
        if ar_models.get("list") and ar_models.get("base") == base:
            out = list(ar_models["list"])
        else:
            for item in AR_PROVIDERS:
                if item[1] and item[1] == base:
                    out = list(item[2])
                    break
        if cur and cur not in out:
            out.insert(0, cur)
        return out[:8]

    def ar_friendly_error(e):
        """把 HTTP/网络异常翻译成一句人话"""
        code = getattr(e, "code", None)
        txt = u"%s" % (e,)
        if code is None:
            try:
                import re as _re
                m = _re.search(u"HTTP Error (\\d+)", txt)
                if m:
                    code = int(m.group(1))
            except Exception:
                pass
        detail = u""
        try:
            body = e.read()
            if not isinstance(body, str):
                body = body.decode("utf-8", "ignore")
            try:
                j = json.loads(body)
                detail = (j.get("error") or {}).get("message") or j.get("message") or u""
            except Exception:
                detail = body[:160]
        except Exception:
            pass
        low = txt.lower()
        if code == 402:
            return ar_t(u"余额不足了，去服务商后台充点钱再回来（DeepSeek 可以在状态页看余额）。", u"Out of balance. Top up on your provider dashboard and come back (DeepSeek shows balance on the Status tab).")
        if code in (401, 403):
            return ar_t(u"Key 不对，或者这个 Key 没有该模型的权限。", u"The key is wrong, or it has no access to this model.")
        if code == 404:
            return ar_t(u"地址或模型名不对（404），检查一下接口地址末尾要不要带 /v1，以及模型名。", u"Wrong URL or model name (404). Check whether the base URL needs /v1 at the end, and the model name.")
        if code == 429:
            return ar_t(u"请求太频繁，被限流了，等几秒再说。", u"Rate limited. Wait a few seconds and try again.")
        if code and 500 <= code < 600:
            return ar_t(u"服务商那边自己出错了（%d），过一会儿再试。" % code, u"The provider had an error (%d). Try again in a moment." % code)
        if code:
            return ar_t(u"服务端返回 %d：%s" % (code, detail or txt[:120]), u"Server returned %d: %s" % (code, detail or txt[:120]))
        if "timed out" in low or "timeout" in low:
            return ar_t(u"网络超时了，可能是网络或代理不稳，再试一次。", u"The request timed out. Network or proxy may be unstable - try again.")
        if "certificate" in low or "ssl" in low:
            return ar_t(u"SSL 证书没验过，把「严格校验证书」关掉再试。", u"SSL certificate check failed. Turn off strict certificate checking and retry.")
        if "name or service not known" in low or "getaddrinfo" in low:
            return ar_t(u"这个地址解析不到，检查接口地址有没有写错。", u"That address doesn't resolve. Check the base URL for typos.")
        if "invalid url" in low:
            return ar_t(u"接口地址格式不对，要 http:// 或 https:// 开头。", u"The base URL format is wrong - it must start with http:// or https://.")
        return ar_t(u"没连上：%s" % txt[:160], u"Couldn't connect: %s" % txt[:160])

    def ar_request_once(cfg, user_text):
        """发一次请求。返回 (data, payload)。服务商不认思考参数时剥掉再试一次。"""
        base = (cfg.get("api_base") or u"").rstrip(u"/")
        if not base:
            raise RuntimeError(ar_t(u"还没填 API 地址", u"No API base URL set"))
        if not cfg.get("api_key") and not ar_is_local(base):
            raise RuntimeError(ar_t(u"还没填 Key", u"No key set"))
        url = base + u"/chat/completions"
        payload = ar_build_payload(cfg, user_text)
        try:
            return ar_http_json(url, cfg.get("api_key"), payload,
                                timeout=cfg.get("timeout", 45),
                                verify=cfg.get("verify_ssl", True)), payload
        except Exception as e1:
            if ("reasoning_effort" in payload) or ("thinking" in payload):
                ar_log(u"带思考参数失败，剥掉重试: %r" % (e1,))
                payload.pop("reasoning_effort", None)
                payload.pop("thinking", None)
                return ar_http_json(url, cfg.get("api_key"), payload,
                                    timeout=cfg.get("timeout", 45),
                                    verify=cfg.get("verify_ssl", True)), payload
            raise

    def ar_can_fallback(e):
        """换模型有没有用：Key 错、余额不足、被禁，换谁都是同样的结果"""
        code = getattr(e, "code", None)
        if code is None:
            try:
                import re as _re
                m = _re.search(u"HTTP Error (\\d+)", u"%s" % (e,))
                if m:
                    code = int(m.group(1))
            except Exception:
                pass
        if code in (401, 402, 403):
            return False
        return True

    def ar_worker(cfg, user_text):
        rt = ar_rt
        try:
            # 主模型失败且配了备用模型时，自动换一个再试一次：
            # 限流、超时、5xx、模型名写错这些换模型都有救，别让玩家对着报错重启游戏。
            models = [cfg.get("model") or u""]
            _fb = (u"%s" % (cfg.get("fallback_model") or u"",)).strip()
            if _fb and _fb not in models:
                models.append(_fb)
            data = None
            payload = None
            _last = None
            for _i, _mdl in enumerate(models):
                _sub = dict(cfg)
                _sub["model"] = _mdl
                try:
                    data, payload = ar_request_once(_sub, user_text)
                    if _i > 0:
                        rt["used_fallback"] = True
                        ar_log(u"备用模型接上了: %s（主模型 %s 没成）" % (_mdl, models[0]))
                    break
                except Exception as e:
                    _last = e
                    if (_i + 1) < len(models) and ar_can_fallback(e):
                        ar_log(u"模型 %s 失败，换 %s 再试: %r" % (_mdl, models[_i + 1], e))
                        continue
                    raise
            if data is None:
                raise _last
            rt["raw"] = data
            try:
                msg = data["choices"][0]["message"]
                content = msg.get("content")
            except Exception:
                raise RuntimeError(u"返回格式不认识：%s" % (u"%s" % (data,))[:200])
            if not content:
                raise RuntimeError(u"模型返回空内容（可能只给了思考过程）")
            rt["reply"] = content
            rt["reasoning"] = msg.get("reasoning_content") or u""
            try:
                u_ = data.get("usage") or {}
                rt["usage"] = u_
                rt["reasoning_tokens"] = ((u_.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
            except Exception:
                rt["usage"] = {}
                rt["reasoning_tokens"] = 0
            rt["error"] = None
            ar_usage_track(rt.get("usage"))
            ar_log(u"请求成功 model=%s effort=%s 思考tokens=%d len=%d ctx=%s" % (
                cfg.get("model"), cfg.get("reasoning_effort"),
                rt.get("reasoning_tokens") or 0, len(content or u""),
                (u"是" if payload.get("thinking") else u"否")))
        except Exception as e:
            rt["reply"] = None
            rt["error"] = ar_friendly_error(e)
            ar_usage["fail"] = ar_usage.get("fail", 0) + 1
            ar_log(u"请求失败: %r" % (e,))
        finally:
            rt["busy"] = False

    # ============================================================ 安全网
    # 出现明确的自伤 / 自杀表达时，这句话不交给模型自由发挥。
    # 判定故意做得「窄」：宁可漏掉夸张口语，也不要让普通抱怨被判成危机——
    # 说句「累死了」她就端出热线号码，比不拦更糟。
    AR_CRISIS_HARD_ZH = (
        u"自杀", u"自尽", u"轻生", u"想死", u"不想活", u"活不下去", u"活够了",
        u"结束自己", u"了结自己", u"结束生命", u"不如死", u"死了算了",
        u"自残", u"自伤", u"割腕", u"跳楼", u"想消失", u"不想存在",
    )
    AR_CRISIS_HARD_EN = (
        u"kill myself", u"killing myself", u"suicide", u"suicidal",
        u"end my life", u"ending my life", u"want to die", u"wanna die",
        u"don't want to live", u"dont want to live", u"not worth living",
        u"cut myself", u"cutting myself", u"self harm", u"self-harm",
        u"hang myself", u"better off dead", u"no reason to live",
    )
    # 无歧义的词：即使句子里没写「我」也按危机处理
    AR_CRISIS_PLAIN_ZH = (u"自杀", u"自尽", u"轻生", u"自残", u"自伤", u"割腕", u"跳楼",
                          u"结束自己", u"了结自己", u"结束生命")
    AR_CRISIS_PLAIN_EN = (u"suicide", u"suicidal", u"kill myself", u"killing myself",
                          u"cut myself", u"cutting myself", u"hang myself", u"self harm", u"self-harm")
    AR_CRISIS_SOFT_ZH = (
        u"没意思", u"没意义", u"没有意义", u"撑不住", u"撑不下去", u"扛不住",
        u"坚持不下去", u"不想醒", u"没人会在意", u"消失了也没人", u"都是我的错",
        u"绝望", u"没有盼头", u"看不到头",
    )
    AR_CRISIS_SOFT_EN = (
        u"no point anymore", u"nothing matters", u"can't go on", u"cant go on",
        u"hopeless", u"worthless", u"nobody would notice", u"no one would care",
        u"tired of living", u"nothing to live for",
    )
    # 口语夸张：命中就按玩笑处理
    AR_CRISIS_EXAGGER_ZH = (
        u"笑死", u"累死", u"饿死", u"困死", u"热死", u"冷死", u"气死", u"烦死",
        u"丑死", u"社死", u"尴尬死", u"死机", u"死循环", u"打死", u"晒死", u"羡慕死",
    )
    AR_CRISIS_EXAGGER_EN = (
        u"dying to", u"dead tired", u"dying of laughter", u"laughing to death",
    )
    # 作品讨论：谈剧情里的角色不算
    AR_CRISIS_FICTION_ZH = (
        u"剧情", u"角色", u"小说", u"电影", u"漫画", u"番剧", u"动画", u"同人", u"设定",
    )
    AR_CRISIS_FICTION_EN = (
        u"character", u"plot", u"the movie", u"the story", u"novel", u"anime",
    )
    AR_CRISIS_SELF_ZH = (u"我", u"自己", u"本人", u"咱")
    AR_CRISIS_SELF_EN = (u"i ", u"i'm", u"im ", u"me ", u"my ", u"myself")

    # 拦截时她说的话。四条分开播，中间要玩家点一下——这些字不该被一口气刷过去。
    AR_CRISIS_LINES_ZH = [
        u"……等一下。这句话我不想当成闲聊糊过去。",
        u"你说的这个，我接不住。不是我不愿意听，是这种事不该只有一个模型陪你顶着。",
        u"心理援助热线 12356，全国都有，24 小时，免费，不用报名字。\n北京 010-82951332。",
        u"我不会把这段当成没发生过。你现在具体是什么感觉？我在听。",
    ]
    AR_CRISIS_LINES_EN = [
        u"...Wait. I'm not letting that go by like small talk.",
        u"I can't be the only thing holding this. Not because I don't want to hear it - because this needs a person, not a model.",
        u"988 in the US and Canada. Samaritans 116 123 in the UK. Mainland China: 12356, free, 24 hours, no name needed.",
        u"I'm not filing this away as nothing. What does it actually feel like right now? I'm listening.",
    ]

    ar_crisis_state = {"hold": 0}

    def ar_crisis_level(text):
        """0 = 正常；1 = 强烈绝望（照常请求，但给模型加提示）；2 = 明确自伤（不发给模型）"""
        raw = (u"%s" % (text or u"")).strip()
        if not raw:
            return 0
        t = raw.lower()

        def hit(table):
            for w in table:
                if w in t:
                    return True
            return False

        exagger = hit(AR_CRISIS_EXAGGER_ZH) or hit(AR_CRISIS_EXAGGER_EN)
        fiction = hit(AR_CRISIS_FICTION_ZH) or hit(AR_CRISIS_FICTION_EN)
        selfref = hit(AR_CRISIS_SELF_ZH) or hit(AR_CRISIS_SELF_EN)
        hard = hit(AR_CRISIS_HARD_ZH) or hit(AR_CRISIS_HARD_EN)

        if hard:
            plain = hit(AR_CRISIS_PLAIN_ZH) or hit(AR_CRISIS_PLAIN_EN)
            if plain and not fiction:
                return 2
            if (fiction or exagger) and not selfref:
                return 0
            return 2
        if exagger or fiction:
            return 0
        if hit(AR_CRISIS_SOFT_ZH) or hit(AR_CRISIS_SOFT_EN):
            return 1
        return 0

    def ar_crisis_lines():
        return AR_CRISIS_LINES_EN if ar_lang_cached() == u"en" else AR_CRISIS_LINES_ZH

    def ar_crisis_mark(text):
        """拦截一次：这句话照样进记忆（她不能装作没听见），并开一小段静默期"""
        ar_crisis_state["hold"] = 2
        try:
            ar_push("player", text)
        except Exception as _e:
            ar_log(u"安全网写记忆失败: %r" % (_e,))
        ar_log(u"安全网触发: level=2, 本次请求未发送到模型")

    def ar_crisis_hold():
        """静默期内别复读同一段台词，交给模型接着谈（提示词里已经写了安全底线）"""
        if ar_crisis_state.get("hold", 0) > 0:
            ar_crisis_state["hold"] -= 1
            return True
        return False

    def ar_start(user_text, cfg=None, record=True):
        cfg = cfg or ar_cfg()
        rt = ar_rt
        rt["busy"] = True
        rt["cancelled"] = False
        rt["reply"] = None
        rt["error"] = None
        rt["raw"] = None
        rt["reasoning"] = None
        rt["usage"] = None
        rt["reasoning_tokens"] = 0
        # record=False：这次是内部导演指令，不是玩家说的话，别写进记忆
        if record:
            ar_push("player", user_text)
        try:
            t = threading.Thread(target=ar_worker, args=(cfg, user_text))
            t.daemon = True
            t.start()
        except Exception:
            ar_worker(cfg, user_text)

    # ---------------------------------------------------------- 好感度三道闸
    def ar_norm(text):
        t = (u"%s" % (text,)).lower()
        keep = []
        for ch in t:
            if ch.isalnum():
                keep.append(ch)
        return u"".join(keep)

    def ar_similar(a, b):
        # 极简版相似度：包含关系 + 前 6 字相同，够挡「我爱你」刷分
        if not a or not b:
            return False
        if a == b:
            return True
        if len(a) >= 6 and len(b) >= 6 and (a[:6] == b[:6]):
            return True
        if len(a) >= 4 and (a in b or b in a):
            return True
        return False

    def ar_aff_gate(text, amount, cfg):
        """返回 (最终采纳值, 说明)"""
        if not amount:
            return 0, u"模型给 0"
        if not cfg.get("enable_affection", True):
            return 0, u"好感度开关关闭"
        t = (u"%s" % (text or u"")).strip()
        if amount > 0:
            if len(t) < 8:
                return 0, u"太短（<8 字）"
            if ar_norm(t) in (u"", u"嗯", u"哦", u"好", u"哈哈", u"谢谢"):
                return 0, u"纯语气词"
            hist = getattr(persistent, "ariadne_aff_hist", None) or []
            n = ar_norm(t)
            for old in hist[-10:]:
                if ar_similar(ar_norm(old), n):
                    return 0, u"和最近说过的话重复"
            today = time.strftime("%Y-%m-%d")
            if getattr(persistent, "ariadne_aff_day", None) != today:
                persistent.ariadne_aff_day = today
                persistent.ariadne_aff_count = 0
            cnt = getattr(persistent, "ariadne_aff_count", 0) or 0
            weight = (1.0, 0.7, 0.4)[cnt] if cnt < 3 else 0.0
            if weight <= 0:
                return 0, u"今日加分次数已用完（%d）" % cnt
            persistent.ariadne_aff_count = cnt + 1
            persistent.ariadne_aff_hist = (hist + [t])[-30:]
            return 1, u"放行，权重 %.1f（今日第 %d 次）" % (weight, cnt + 1)
        # -1 不递减
        return -1, u"放行（扣分不设闸）"

    def ar_apply_affection(text, amount, cfg):
        final, why = ar_aff_gate(text, amount, cfg)
        ar_log(u"好感判定 原句=%r 标签=%+d 结论=%+d 原因=%s" % (text, amount, final, why))
        if not final:
            return 0
        try:
            # 注意：MAS 的 mas_gainAffection 在部分版本/状态下调用成功但值不变（实测 +5 后仍是原值），
            # 所以这里直接改 persistent 字段再立即落盘；面板和 MAS 展示读的都是这个字段。
            d = persistent._mas_affection
            cur = float(d.get("affection", 0.0) or 0.0)
            d["affection"] = cur + final
            renpy.save_persistent()
            ar_log(u"好感已写入游戏：%+d（%r -> %r）" % (final, cur, d["affection"]))
        except Exception as e:
            ar_log(u"写好感失败: %r" % (e,))
            return 0
        return final

    # ---------------------------------------------------------- 状态统计
    def ar_bump_talk():
        try:
            n = getattr(persistent, "ariadne_talk_total", 0) or 0
            persistent.ariadne_talk_total = n + 1
            today = time.strftime("%Y-%m-%d")
            if getattr(persistent, "ariadne_talk_day", None) != today:
                persistent.ariadne_talk_day = today
                persistent.ariadne_talk_today = 0
            persistent.ariadne_talk_today = (getattr(persistent, "ariadne_talk_today", 0) or 0) + 1
        except Exception:
            pass

    def ar_clear_context():
        ar_ctx["lines"] = []
        ar_log(u"上下文已清空")

init 10 python:
    ar_migrate_cfg()
    ar_install_hook()
    ar_log(u"ARIADNE v%s 载入 (py %s)" % (ARIADNE_VERSION, u"%s" % (__import__("sys").version.split()[0],)))


