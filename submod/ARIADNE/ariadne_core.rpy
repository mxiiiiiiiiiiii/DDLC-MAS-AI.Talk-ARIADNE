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

    ARIADNE_VERSION = "1.0.0"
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
    }

    # 线程只读写的运行时状态
    ar_rt = {"busy": False, "reply": None, "error": None, "raw": None, "cancelled": False}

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
        },
        u"deepseek-v4-flash": {
            "ctx": 1048576, "out": 393216, "vision": True,
            "effort": ["low", "high", "max"], "default_effort": "high",
            "note": u"deepseek-flash 的别名写法",
        },
        u"deepseek-v4-pro": {
            "ctx": 1048576, "out": 393216, "vision": False,
            "effort": ["low", "high", "max"], "default_effort": "high",
            "note": u"1M 上下文，纯文本，台词更细腻但更慢更贵",
        },
    }

    def ar_model_info(model):
        return AR_MODEL_INFO.get(u"%s" % (model or u"",), None)

    def ar_model_note(model):
        info = ar_model_info(model)
        if not info:
            return u"未登记的模型：按通用参数发，思考开关不发送"
        bits = []
        if info.get("ctx"):
            bits.append(u"上下文 %s" % (u"%dK" % (info["ctx"] // 1024),))
        if info.get("out"):
            bits.append(u"单次输出 %s" % (u"%dK" % (info["out"] // 1024),))
        bits.append(u"看图" if info.get("vision") else u"纯文本")
        if info.get("effort"):
            bits.append(u"思考档位 " + u"/".join(info["effort"]))
        return u" · ".join(bits) + u" — " + (info.get("note") or u"")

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
                m["msg"] = u"没配地址或模型，压不了"
                return
            if not key and not ar_is_local(base):
                m["msg"] = u"没 Key，压不了"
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
                m["msg"] = u"压缩失败：返回里没有内容"
                return
            txt = (ch[0].get("message") or {}).get("content") or u""
            txt = txt.strip()
            if not txt:
                m["msg"] = u"压缩失败：摘要为空"
                return
            if len(txt) > AR_MEM_SUM_CHARS * 2:
                txt = txt[:AR_MEM_SUM_CHARS * 2]
            ar_mem["summary"] = txt
            # 只保留最近 KEEP 条原文，其余已进摘要
            ar_mem["items"] = ar_mem["items"][-AR_MEM_KEEP:]
            ar_mem_save()
            m["msg"] = u"已压缩成 %d 字" % (len(txt),)
            m["last"] = time.strftime("%Y-%m-%d %H:%M")
            ar_log(u"上下文压缩完成: %d 条 -> 摘要 %d 字" % (len(old_items), len(txt)))
        except Exception as e:
            m["msg"] = u"压缩失败：%s" % (ar_friendly_error(e),)
            ar_log(u"上下文压缩失败: %r" % (e,))
        finally:
            m["busy"] = False

    def ar_mem_compress(force=False):
        """起线程压缩一次；force=True 时不管阈值都压（面板按钮用）"""
        m = ar_mem_cmp
        if m.get("busy"):
            m["msg"] = u"上一次还在压……"
            return False
        items = ar_mem_load()
        if not items:
            m["msg"] = u"还没有对话可压"
            return False
        if force:
            keep = 4 if len(items) > 8 else 0
            old = items[:len(items) - keep] if keep else items
        else:
            if len(items) < AR_MEM_COMPRESS_AT:
                return False
            old = items[:len(items) - AR_MEM_KEEP]
        if not old:
            m["msg"] = u"不用压"
            return False
        cfg = ar_cfg()
        m["busy"] = True
        m["msg"] = u"正在压缩 %d 条……" % (len(old),)
        try:
            import threading
            th = threading.Thread(target=ar_mem_compress_worker, args=(cfg, old, ar_mem_summary()))
            th.setDaemon(True)
            th.start()
        except Exception as e:
            m["busy"] = False
            m["msg"] = u"起线程失败：%r" % (e,)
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

    def ar_outfit_note():
        """读游戏里当前真实立绘状态，拼成一句背景说明；读不到就返回空串。"""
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
            out = u"你现在的打扮：%s" % (u"，".join(bits),)
            if acs_n:
                out += u"，身上还戴着 %d 件小配饰" % (acs_n,)
            out += u"。话题扯到样子/衣服/头发时你可以自然提到，没聊到就别硬提。\n"
            return out
        except Exception:
            return u""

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
        _weather = ar_weather_note()
        if _weather:
            ar_log(u"天气注入: %s" % (_weather.strip(),))
        outfit = (outfit or u"") + _weather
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
            u"   <emotion:hua><affection:0>你今天来得比平时早呢。\n"
            u"   合法表情代号（只能从这里面挑一个）：eua eub euc eud eka ekc ekd esc esd hua hub hkb lka lkb lkc lkd dsc dsd\n"
            u"   代号含义参考：eua 平静 eud 开口 hua 微笑 hub 笑出声 eub 兴奋 euc 得意/坏笑 hkb 心动温柔 eka 害羞 ekc 脸红 ekd 极害羞 esc 惊讶 esd 担心 dsc 哭 dsd 低落 lka 无奈 lkb 苦笑 lkc 委屈 lkd 不满\n"
            u"   选表情的标准是这句台词说出来时你脸上的样子，不是随便填。\n"
            u"4. affection 打分标准（严格按这个判，不要讨好）：\n"
            u"   +1 = 他记得你说过的细节、给了具体的赞美、主动关心你的状态、聊你真正喜欢的东西（诗、文学部、钢琴）\n"
            u"    0 = 普通寒暄、客套夸、敷衍但礼貌、你拿不准时的默认值\n"
            u"   -1 = 明显敷衍（嗯/哦/随便）、拿你和别人比较、命令式语气、你说了心里话他却当没看见\n"
            u"   反例：他说「你好漂亮」是 0（客套）；他说「你上次说喜欢那首关于雨的意象，我今天又读了一遍」才是 +1。\n"
        ) % (pname, aff, outfit, note)

        native = ar_recent_native(3)
        if native:
            sys_p += u"\n你刚才在游戏里亲口说过这几句（接着话头，不要复读）：\n"
            for i, line in enumerate(native):
                sys_p += u"  %d) %s\n" % (i + 1, line)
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
        sm = ar_mem_summary()
        if sm:
            msgs[0]["content"] += u"\n你们更早之前聊过的内容（摘要，当作你自己记得的事，不要复述成摘要）：\n%s\n" % (sm,)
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
        w["msg"] = u"正在查天气…"
        try:
            city = (city or u"").strip()
            if not city:
                w["msg"] = u"还没填城市"
                return
            geo = ar_http_get_json(
                u"https://geocoding-api.open-meteo.com/v1/search?name=%s&count=1&language=zh&format=json" % (ar_urlenc(city),),
                None, timeout=15)
            res = (geo or {}).get("results") or []
            if not res:
                w["ok"] = False
                w["msg"] = u"没找到这个城市"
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
            w["msg"] = u"已更新"
            ar_log(u"天气: %s" % (w["text"],))
            ar_weather_dump()
        except Exception as e:
            w["ok"] = False
            w["msg"] = u"查天气失败：%s" % (ar_clean(u"%s" % (e,))[:80],)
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
        if (not force) and ar_weather.get("ok") and ar_weather.get("city") == city \
                and (time.time() - (ar_weather.get("ts") or 0) < 1800):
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

    def ar_weather_note():
        src = u"real"
        try:
            src = ar_cfg().get("weather_source", u"real")
        except Exception:
            pass
        if src == u"game":
            g = ar_game_weather_text()
            if not g:
                return u""
            return (u"游戏里房间窗外的天气：%s。这是游戏内的天气，跟现实天气无关，"
                    u"别提现实天气。聊到天气时按这个说。\n" % (g,))
        w = ar_weather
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
            b["ok"] = True
            b["low"] = low
            b["text"] = u"　".join(parts)
            if data.get("is_available") is False:
                b["text"] += u"　账户当前不可用"
            if low:
                b["text"] += u"　余额偏低"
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
                m["msg"] = u"先填接口地址"
                return
            if not cfg.get("api_key") and not ar_is_local(base):
                m["msg"] = u"先填 Key（本地服务不用）"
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
            m["msg"] = u"拉到 %d 个模型" % len(ids)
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
        m["msg"] = u"拉取中……"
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
            return u"余额不足了，去服务商后台充点钱再回来（DeepSeek 可以在状态页看余额）。"
        if code in (401, 403):
            return u"Key 不对，或者这个 Key 没有该模型的权限。"
        if code == 404:
            return u"地址或模型名不对（404），检查一下接口地址末尾要不要带 /v1，以及模型名。"
        if code == 429:
            return u"请求太频繁，被限流了，等几秒再说。"
        if code and 500 <= code < 600:
            return u"服务商那边自己出错了（%d），过一会儿再试。" % code
        if code:
            return u"服务端返回 %d：%s" % (code, detail or txt[:120])
        if "timed out" in low or "timeout" in low:
            return u"网络超时了，可能是网络或代理不稳，再试一次。"
        if "certificate" in low or "ssl" in low:
            return u"SSL 证书没验过，把「严格校验证书」关掉再试。"
        if "name or service not known" in low or "getaddrinfo" in low:
            return u"这个地址解析不到，检查接口地址有没有写错。"
        if "invalid url" in low:
            return u"接口地址格式不对，要 http:// 或 https:// 开头。"
        return u"没连上：%s" % txt[:160]

    def ar_worker(cfg, user_text):
        rt = ar_rt
        try:
            base = (cfg.get("api_base") or u"").rstrip(u"/")
            if not base:
                raise RuntimeError(u"还没填 API 地址")
            if not cfg.get("api_key") and not ar_is_local(base):
                raise RuntimeError(u"还没填 Key")
            url = base + u"/chat/completions"
            payload = ar_build_payload(cfg, user_text)
            try:
                data = ar_http_json(url, cfg.get("api_key"), payload,
                                   timeout=cfg.get("timeout", 45),
                                   verify=cfg.get("verify_ssl", True))
            except Exception as e1:
                # 服务商不认思考参数（或模型不支持）时，剥掉再试一次
                if ("reasoning_effort" in payload) or ("thinking" in payload):
                    ar_log(u"带思考参数失败，剥掉重试: %r" % (e1,))
                    payload.pop("reasoning_effort", None)
                    payload.pop("thinking", None)
                    data = ar_http_json(url, cfg.get("api_key"), payload,
                                       timeout=cfg.get("timeout", 45),
                                       verify=cfg.get("verify_ssl", True))
                else:
                    raise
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
            ar_log(u"请求成功 model=%s effort=%s 思考tokens=%d len=%d ctx=%s" % (
                cfg.get("model"), cfg.get("reasoning_effort"),
                rt.get("reasoning_tokens") or 0, len(content or u""),
                (u"是" if payload.get("thinking") else u"否")))
        except Exception as e:
            rt["reply"] = None
            rt["error"] = ar_friendly_error(e)
            ar_log(u"请求失败: %r" % (e,))
        finally:
            rt["busy"] = False

    def ar_start(user_text, cfg=None):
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


