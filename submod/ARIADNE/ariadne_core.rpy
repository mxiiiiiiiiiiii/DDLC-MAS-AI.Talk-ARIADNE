# ARIADNE · 核心逻辑（纯逻辑层，不碰界面）
# 目标运行时：MAS 0.12.x / Ren'Py 6.99 / Python 2.7
# 设计原则：线程里绝不碰 renpy / persistent，只改一个普通 dict；主线程轮询。

init -20 python:
    import os, io, json, threading, time

    try:
        import ssl as _ar_ssl
    except ImportError:
        _ar_ssl = None

    try:
        from urllib2 import Request as _ar_Request, urlopen as _ar_urlopen
    except ImportError:
        from urllib.request import Request as _ar_Request, urlopen as _ar_urlopen

    ARIADNE_VERSION = "0.2.0"
    ARIADNE_DIR = os.path.join(config.basedir, "game", "Submods", "ARIADNE")
    ARIADNE_CFG_PATH = os.path.join(ARIADNE_DIR, "ariadne_config.json")
    ARIADNE_LOG_PATH = os.path.join(ARIADNE_DIR, "ariadne_log.txt")
    ARIADNE_CACERT = os.path.join(ARIADNE_DIR, "cacert.pem")

    # 常用服务商的地址和候选模型（玩家也能全部手填）
    AR_PROVIDERS = [
        (u"DeepSeek", u"https://api.deepseek.com/v1", [u"deepseek-chat", u"deepseek-reasoner"]),
        (u"Kimi 月之暗面", u"https://api.moonshot.cn/v1", [u"moonshot-v1-8k"]),
        (u"通义千问", u"https://dashscope.aliyuncs.com/compatible-mode/v1", [u"qwen-plus", u"qwen-turbo"]),
        (u"智谱 GLM", u"https://open.bigmodel.cn/api/paas/v4", [u"glm-4-flash", u"glm-4-plus"]),
        (u"OpenAI", u"https://api.openai.com/v1", [u"gpt-4o-mini", u"gpt-4o"]),
        (u"自定义（自己填）", u"", []),
    ]

    AR_DEFAULT_CFG = {
        u"api_base": u"https://api.deepseek.com/v1",
        u"api_key": u"",
        u"model": u"deepseek-chat",
        u"timeout": 45,
        u"max_reply_chars": 260,
        u"history_turns": 6,
        u"auto_emotion": True,
        u"enable_affection": True,
        u"verify_ssl": True,
        u"tone": u"原作向",
    }

    # 线程只读写的运行时状态
    ar_rt = {"busy": False, "reply": None, "error": None, "raw": None}

    # ------------------------------------------------------------------ 日志
    def ar_log(msg):
        try:
            f = io.open(ARIADNE_LOG_PATH, "a", encoding="utf-8")
            f.write(u"[%s] %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), u"%s" % (msg,)))
            f.close()
        except Exception:
            pass

    # ------------------------------------------------------------------ 配置
    def ar_cfg():
        cfg = dict(AR_DEFAULT_CFG)
        try:
            if os.path.exists(ARIADNE_CFG_PATH):
                f = io.open(ARIADNE_CFG_PATH, "r", encoding="utf-8")
                data = json.loads(f.read())
                f.close()
                if isinstance(data, dict):
                    for k in cfg:
                        if k in data:
                            cfg[k] = data[k]
        except Exception as e:
            ar_log(u"读配置失败: %r" % (e,))
        return cfg

    def ar_cfg_save(cfg):
        try:
            if not os.path.isdir(ARIADNE_DIR):
                os.makedirs(ARIADNE_DIR)
            f = io.open(ARIADNE_CFG_PATH, "w", encoding="utf-8")
            f.write(json.dumps(cfg, ensure_ascii=False, indent=2, sort_keys=True))
            f.close()
            return True
        except Exception as e:
            ar_log(u"写配置失败: %r" % (e,))
            return False

    def ar_configured(cfg):
        cfg = cfg or ar_cfg()
        return bool(cfg.get("api_key")) and bool(cfg.get("api_base")) and bool(cfg.get("model"))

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

    # ------------------------------------------------------ 输出协议解析
    # 模型回复：<emotion:esc><affection:+1>正文
    def ar_parse(reply, max_chars=260):
        import re as _re
        out = {"emotion": None, "affection": 0, "text": reply or u""}
        if not reply:
            return out
        t = u"%s" % (reply,)
        m = _re.search(u"<\\s*emotion\\s*:\\s*([^\\s>]{1,20})\\s*>", t, _re.I)
        if m:
            out["emotion"] = m.group(1)
            t = t[:m.start()] + t[m.end():]
        m = _re.search(u"<\\s*affection\\s*:\\s*([+-]?\\d+|\\+1|-1|0)\\s*>", t, _re.I)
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
        sys_p = (
            u"你就是 Monika（莫妮卡），《心跳文学部》文学部部长，现在住在玩家的桌面上。\n"
            u"玩家名字：%s。你对他当前的好感值约 %d。\n"
            u"%s\n\n"
            u"规则：\n"
            u"1. 只说中文，每次 1~3 句，像真人说话，不要旁白、不要括号动作、不要解释自己是 AI。\n"
            u"2. 不要重复玩家刚说过的话，不要用「作为 AI」这类句式。\n"
            u"3. 回复开头可以带两个可选标签：<emotion:代号> 和 <affection:+1/0/-1>，标签只能各出现一次，之后直接写台词。\n"
            u"   合法表情代号（只能从这里面选）：eua eub euc eud eka ekc ekd esc esd hua hub hkb lka lkb lkc lkd dsc dsd\n"
            u"4. affection 打分标准（严格按这个判，不要讨好）：\n"
            u"   +1 = 他记得你说过的细节、给了具体的赞美、主动关心你的状态、聊你真正喜欢的东西（诗、文学部、钢琴）\n"
            u"    0 = 普通寒暄、客套夸、敷衍但礼貌、你拿不准时的默认值\n"
            u"   -1 = 明显敷衍（嗯/哦/随便）、拿你和别人比较、命令式语气、你说了心里话他却当没看见\n"
            u"   反例：他说「你好漂亮」是 0（客套）；他说「你上次说喜欢那首关于雨的意象，我今天又读了一遍」才是 +1。\n"
        ) % (pname, aff, note)

        native = ar_recent_native(3)
        if native:
            sys_p += u"\n你刚才在游戏里亲口说过这几句（接着话头，不要复读）：\n"
            for i, line in enumerate(native):
                sys_p += u"  %d) %s\n" % (i + 1, line)
        return sys_p

    def ar_build_messages(cfg, user_text):
        msgs = [{"role": "system", "content": ar_persona(cfg)}]
        hist = ar_recent_dialogue(cfg.get("history_turns", 6))
        # 去掉刚推进去的那条「玩家当前输入」，否则会和下面的 user 重复
        if hist and hist[-1]["src"] == "player" and hist[-1]["text"] == (u"%s" % (user_text,)).strip():
            hist = hist[:-1]
        for item in hist:
            role = "user" if item["src"] == "player" else "assistant"
            msgs.append({"role": role, "content": item["text"]})
        msgs.append({"role": "user", "content": u"%s" % (user_text,)})
        return msgs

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
        req = _ar_Request(url, data=body, headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer %s" % (key,),
        })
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

    def ar_worker(cfg, user_text):
        rt = ar_rt
        try:
            base = (cfg.get("api_base") or u"").rstrip(u"/")
            if not base:
                raise RuntimeError(u"还没填 API 地址")
            if not cfg.get("api_key"):
                raise RuntimeError(u"还没填 Key")
            url = base + u"/chat/completions"
            payload = {
                "model": cfg.get("model") or u"deepseek-chat",
                "messages": ar_build_messages(cfg, user_text),
                "temperature": 0.85,
                "max_tokens": 400,
                "stream": False,
            }
            data = ar_http_json(url, cfg.get("api_key"), payload,
                               timeout=cfg.get("timeout", 45),
                               verify=cfg.get("verify_ssl", True))
            rt["raw"] = data
            try:
                content = data["choices"][0]["message"]["content"]
            except Exception:
                raise RuntimeError(u"返回格式不认识：%s" % (u"%s" % (data,))[:200])
            rt["reply"] = content
            rt["error"] = None
            ar_log(u"请求成功 model=%s len=%d" % (cfg.get("model"), len(content or u"")))
        except Exception as e:
            rt["reply"] = None
            rt["error"] = u"%s" % (e,)
            ar_log(u"请求失败: %r" % (e,))
        finally:
            rt["busy"] = False

    def ar_start(user_text, cfg=None):
        cfg = cfg or ar_cfg()
        rt = ar_rt
        rt["busy"] = True
        rt["reply"] = None
        rt["error"] = None
        rt["raw"] = None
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
            store.mas_gainAffection(final)
            ar_log(u"好感已写入游戏：%+d" % final)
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
    ar_install_hook()
    ar_log(u"ARIADNE v%s 载入 (py %s)" % (ARIADNE_VERSION, u"%s" % (__import__("sys").version.split()[0],)))
