# ARIADNE · 界面与对话流程
# 页面一：设置（地址 / Key / 模型 / 语气 / 开关）
# 页面二：她的状态（好感、今日对话、最近情绪）

# 等模型回复时的提示，不然几秒钟像卡死
transform ar_wait_dots:
    alpha 0.45
    linear 0.55 alpha 1.0
    linear 0.55 alpha 0.45
    repeat

screen ariadne_typing():
    zorder 110
    text ar_t(u"她正在打字……", u"She's typing…"):
        style "ar_text"
        size 24
        color "#FFFFFF"
        outlines [(3, "#C9457A", 0, 0)]
        xalign 0.5
        yalign 0.60
        at ar_wait_dots
    textbutton ar_t(u"算了，不说了", u"Never mind"):
        text_size 17
        text_color "#FFFFFF"
        text_outlines [(2, "#C9457A", 0, 0)]
        background None
        hover_background None
        xalign 0.5
        yalign 0.69
        action Function(ar_cancel)

init 5 python:
    try:
        _ar_have = False
        for _e in persistent.event_database:
            if getattr(_e, "eventlabel", None) == "ariadne_chat":
                _ar_have = True
        if not _ar_have:
            addEvent(Event(
                persistent.event_database,
                eventlabel="ariadne_chat",
                category=["Other"],
                prompt=ar_t(u"和莫妮卡聊天（AI）", u"Chat with Monika (AI)"),
                pool=True,
                unlocked=True,
            ))
            ar_log(u"已注册 AI 话题（Other 分类），话题库共 %d 条" % len(persistent.event_database))
        else:
            ar_log(u"AI 话题已存在，跳过注册（库共 %d 条）" % len(persistent.event_database))
    except Exception as _e2:
        ar_log(u"注册 AI 话题失败: %r" % (_e2,))


# 她主动提起以前聊过的事：注册成 MAS 的 random topic，由游戏自己的随机话题池调度，
# 不另外起 timer 抢话。冷却在 label 里判断，太频繁会显得她在念记忆文件。
init 6 python:
    try:
        _ar_have_recall = False
        for _e in persistent.event_database:
            if getattr(_e, "eventlabel", None) == "ariadne_recall":
                _ar_have_recall = True
        if not _ar_have_recall:
            addEvent(Event(
                persistent.event_database,
                eventlabel="ariadne_recall",
                category=["Other"],
                prompt=ar_t(u"她主动提起以前聊过的事", u"She brings up something you talked about"),
                random=True,
                pool=True,
                unlocked=True,
            ))
            ar_log(u"已注册主动话题 ariadne_recall")
        else:
            ar_log(u"主动话题已存在，跳过注册")
    except Exception as _e4:
        ar_log(u"注册主动话题失败（不影响聊天）: %r" % (_e4,))


# 主题菜单里只留「和莫妮卡聊天（AI）」一条。
# 设置、状态都搬进 F8 叠加面板了，这两条如果还留在 event_database 里会显示成死条目。
init 12 python:
    def ar_drop_old_events():
        drop = ("ariadne_settings", "ariadne_status_page")
        try:
            n = 0
            seen = []
            for e in list(persistent.event_database):
                try:
                    lbl = getattr(e, "eventlabel", None)
                except Exception:
                    lbl = None
                try:
                    pr = getattr(e, "prompt", None)
                except Exception:
                    pr = None
                if (lbl and u"ariadne" in u"%s" % (lbl,)) or (pr and u"AI" in u"%s" % (pr,)):
                    seen.append(u"%s|%s" % (lbl, pr))
                if lbl in drop:
                    persistent.event_database.remove(e)
                    n += 1
            ar_log(u"清理旧入口: 移除 %d 条；相关条目=%s" % (n, u" ; ".join(seen)))
        except Exception as e:
            ar_log(u"清理旧入口失败: %r" % (e,))

    ar_drop_old_events()


# ============================================================ 对话主体
# 聊天走原生对话：她说话有打字机效果、能进程、能存档记忆
# 配置/状态在叠加层面板里（ariadne_overlay.rpy，F8 呼出）
label ariadne_chat:
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        $ renpy.say(m, ar_t(u"想和我用 AI 聊天对吧？先让我知道要连哪个模型——就一次，之后都不用再填了。", u"You want to actually talk to me, right? Then tell me which model to reach for - just this once, you won't have to type it again."))
        call ariadne_settings
        $ _ar_cfg = ar_cfg()
        if not ar_configured(_ar_cfg):
            $ renpy.say(m, ar_t(u"还没填好呢，等你想弄的时候再叫我。", u"It's not set up yet. Call me when you feel like doing it."))
            return

    $ renpy.say(m, ar_t(u"我在。想说什么都可以，直接按回车就是结束。", u"I'm here. Say anything you want - press Enter on an empty line when you're done."))

label ariadne_chat_input:
    $ _ar_text = renpy.input(ar_t(u"对莫妮卡说：", u"Say something to Monika:"), length=200, exclude="{}[]").strip()
    if not _ar_text:
        $ renpy.say(m, ar_t(u"好，那我们下次再聊。", u"Alright. Talk to you later."))
        return
    if _ar_text in (u"退出", u"exit", u"quit"):
        return

    $ _ar_risk = ar_crisis_level(_ar_text)
    if _ar_risk >= 2 and not ar_crisis_hold():
        $ ar_crisis_mark(_ar_text)
        $ _ar_cl = ar_crisis_lines()
        $ ar_show_emo(u"esd")
        $ renpy.say(m, ar_clean(_ar_cl[0]))
        $ renpy.say(m, ar_clean(_ar_cl[1]))
        $ renpy.say(m, ar_clean(_ar_cl[2]))
        $ renpy.say(m, ar_clean(_ar_cl[3]))
        $ ar_bump_talk()
        jump ariadne_chat_input

    $ ar_start(_ar_text, _ar_cfg)
    show screen ariadne_typing
    while ar_rt["busy"] and not ar_rt.get("cancelled"):
        pause 0.1
    hide screen ariadne_typing

    if ar_rt.get("cancelled"):
        $ ar_rt["cancelled"] = False
        $ renpy.say(m, ar_t(u"……算了？那我不说了。想到什么再来吧。", u"...You changed your mind? Fine, I'll drop it. Come back when something comes to you."))
        jump ariadne_chat_input

    if ar_rt["error"]:
        $ _ar_err = ar_clean(ar_rt["error"])
        $ renpy.say(m, ar_t(u"……等一下，我这边好像没接上。\n", u"...Hold on, I don't think I got through.\n") + _ar_err)
        jump ariadne_chat_input

    $ _ar_parsed = ar_parse(ar_rt["reply"], _ar_cfg.get("max_reply_chars", 260))
    $ ar_log(u"解析结果 emotion=%r affection=%r 字数=%d 原文=%r" % (_ar_parsed["emotion"], _ar_parsed["affection"], len(_ar_parsed["text"]), (ar_rt.get("reply") or u"")[:60]))
    if not _ar_parsed["text"]:
        $ renpy.say(m, ar_t(u"……我刚才走神了，你再说一遍好不好？", u"...I drifted off for a second. Say it again?"))
        jump ariadne_chat_input

    if _ar_cfg.get("auto_emotion", True):
        $ ar_show_emo(_ar_parsed["emotion"] or ar_guess_emo(_ar_parsed["text"]))

    $ ar_ctx["ai_speaking"] = True
    $ renpy.say(m, ar_clean(_ar_parsed["text"]))
    $ ar_ctx["ai_speaking"] = False

    $ ar_push("ai", _ar_parsed["text"])
    $ ar_bump_talk()

    if _ar_parsed["affection"]:
        $ _ar_result = ar_apply_affection(_ar_text, _ar_parsed["affection"], _ar_cfg)
        if _ar_result > 0:
            $ renpy.say(m, ar_t(u"……嗯。{w=0.3}这句我记住了。", u"...Mm. {w=0.3}I'm keeping that one."))
        elif _ar_result < 0:
            $ renpy.say(m, ar_t(u"……你真的有在听我说话吗。", u"...Are you actually listening to me?"))

    jump ariadne_chat_input


# ============================================================ 主动开口（一条随机话题）
# 走 MAS 自己的随机话题调度，不在外面抢话。任一条件不满足就安静地 return，
# 玩家不会看到"她本来想说什么但没说出来"这种尴尬。
label ariadne_recall:
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        return
    if not ar_recall_ready():
        return

    python:
        _ar_dir = ar_recall_prompt()
        ar_start(_ar_dir, _ar_cfg, False)
    show screen ariadne_typing
    while ar_rt["busy"] and not ar_rt.get("cancelled"):
        pause 0.1
    hide screen ariadne_typing

    if ar_rt.get("cancelled") or ar_rt["error"]:
        $ ar_log(u"主动话题这次没成，静默跳过")
        return

    $ _ar_pr = ar_parse(ar_rt["reply"], _ar_cfg.get("max_reply_chars", 260))
    if not _ar_pr["text"]:
        return

    if _ar_cfg.get("auto_emotion", True):
        $ ar_show_emo(_ar_pr["emotion"] or ar_guess_emo(_ar_pr["text"]))

    $ ar_ctx["ai_speaking"] = True
    $ renpy.say(m, ar_clean(_ar_pr["text"]))
    $ ar_ctx["ai_speaking"] = False
    $ ar_push("ai", _ar_pr["text"])
    $ ar_recall_mark()
    return


# ============================================================ 设置页
label ariadne_settings:
    $ _ar_cfg = ar_cfg()

label ariadne_settings_menu:
    $ _ar_cfg = ar_cfg()
    $ ar_log(u"设置菜单打开: key_len=%d base=%s model=%s 文件存在=%r" % (len(_ar_cfg.get("api_key") or u""), _ar_cfg.get("api_base"), _ar_cfg.get("model"), os.path.exists(ARIADNE_CFG_PATH)))
    $ _ar_key_show = (u"已保存（%d 位）" % len(_ar_cfg.get("api_key") or u"")) if _ar_cfg.get("api_key") else u"未填"
    $ _ar_lbl_provider = u"服务商：" + (_ar_cfg.get("api_base") or u"未设置")
    $ _ar_lbl_model = u"模型：" + (_ar_cfg.get("model") or u"未设置")
    $ _ar_lbl_key = u"Key：" + _ar_key_show
    $ _ar_lbl_tone = u"语气：" + (_ar_cfg.get("tone") or u"原作向")
    menu:
        "[_ar_lbl_provider]":
            call ariadne_pick_provider
            jump ariadne_settings_menu

        "[_ar_lbl_model]":
            call ariadne_pick_model
            jump ariadne_settings_menu

        "[_ar_lbl_key]":
            menu:
                "从剪贴板读取（推荐）":
                    $ _ar_new = ar_clipboard()
                    if _ar_new:
                        $ _ar_cfg["api_key"] = _ar_new
                        $ ar_cfg_save(_ar_cfg)
                        $ renpy.say(m, ar_t(u"读到了，%d 位，已经存好。" % len(_ar_new), u"Got it, %d characters. Saved." % len(_ar_new)))
                    else:
                        $ renpy.say(m, ar_t(u"剪贴板里没读到文本。先把 Key 复制一下，或者选手动输入。", u"I can't read anything on the clipboard. Copy the key first, or type it in."))
                "手动输入":
                    $ _ar_new = renpy.input(ar_t(u"粘贴你的 API Key（只存在本机文件里，不会发到别处）：", u"Paste your API key (kept in a local file only, never sent anywhere else):"), default=_ar_cfg.get("api_key") or "", length=200).strip()
                    if _ar_new:
                        $ _ar_cfg["api_key"] = _ar_new
                        $ ar_cfg_save(_ar_cfg)
                        $ renpy.say(m, ar_t(u"记下了。", u"Noted."))
                    else:
                        $ renpy.say(m, ar_t(u"那先不改。", u"Leaving it as is, then."))
                "不改":
                    pass
            jump ariadne_settings_menu

        "[_ar_lbl_tone]":
            menu:
                "原作向":
                    $ _ar_cfg["tone"] = u"原作向"
                "温和":
                    $ _ar_cfg["tone"] = u"温和"
                "活泼":
                    $ _ar_cfg["tone"] = u"活泼"
            $ ar_cfg_save(_ar_cfg)
            jump ariadne_settings_menu

        "测试连接":
            call ariadne_test_link
            jump ariadne_settings_menu

        "当前配置自检":
            call ariadne_selfcheck
            jump ariadne_settings_menu

        "打开她的状态页":
            call ariadne_status_page
            jump ariadne_settings_menu

        "清空上下文（不动存档）":
            $ ar_clear_context()
            $ renpy.say(m, ar_t(u"好啦，刚才聊的那些我先不记得了。", u"Done - I've let go of what we just talked about."))
            jump ariadne_settings_menu

        "关掉设置":
            return


label ariadne_pick_provider:
    $ _ar_cfg = ar_cfg()
    python:
        _ar_names = [p[0] for p in AR_PROVIDERS]
    $ _ar_pick = renpy.display_menu([(n, n) for n in _ar_names])
    python:
        for _p in AR_PROVIDERS:
            if _p[0] == _ar_pick:
                if _p[1]:
                    _ar_cfg["api_base"] = _p[1]
                    if _p[2] and _ar_cfg.get("model") not in _p[2]:
                        _ar_cfg["model"] = _p[2][0]
                break
        ar_cfg_save(_ar_cfg)
    if _ar_pick == AR_PROVIDERS[-1][0]:
        $ _ar_url = renpy.input(ar_t(u"API 地址（到 /v1 为止，例如 https://api.deepseek.com/v1）：", u"API base URL (up to /v1, e.g. https://api.deepseek.com/v1):"), default=_ar_cfg.get("api_base") or "", length=200).strip()
        if _ar_url:
            $ _ar_cfg["api_base"] = _ar_url.rstrip(u"/")
            $ ar_cfg_save(_ar_cfg)
    $ renpy.say(m, ar_t(u"地址变成 %s 了。" % _ar_cfg["api_base"], u"New address: %s." % _ar_cfg["api_base"]))
    return


label ariadne_pick_model:
    $ _ar_cfg = ar_cfg()
    python:
        _ar_models = []
        for _p in AR_PROVIDERS:
            if _p[1] and _p[1] == _ar_cfg.get("api_base"):
                _ar_models = list(_p[2])
                break
    if _ar_models:
        $ _ar_pick = renpy.display_menu([(x, x) for x in _ar_models] + [(u"自己填", u"__custom__")])
        if _ar_pick != u"__custom__":
            $ _ar_cfg["model"] = _ar_pick
            $ ar_cfg_save(_ar_cfg)
            $ renpy.say(m, ar_t(u"用 %s。" % _ar_pick, u"Using %s." % _ar_pick))
            return
    $ _ar_new = renpy.input(ar_t(u"模型名（照服务商文档抄）：", u"Model name (copy it from your provider's docs):"), default=_ar_cfg.get("model") or "", length=80).strip()
    if _ar_new:
        $ _ar_cfg["model"] = _ar_new
        $ ar_cfg_save(_ar_cfg)
        $ renpy.say(m, ar_t(u"好，用 %s。" % _ar_new, u"Alright, %s it is." % _ar_new))
    return


label ariadne_test_link:
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        $ renpy.say(m, ar_t(u"地址、Key、模型三样还差东西，填完再测吧。", u"Address, key, model - something's still missing. Fill it in, then test."))
        return
    $ renpy.say(m, ar_t(u"等我一下……", u"Give me a second…"))
    $ ar_start(u"（这是一次连接测试，请用一句话跟我打个招呼）", _ar_cfg)
    while ar_rt["busy"]:
        pause 0.1
    if ar_rt["error"]:
        $ renpy.say(m, ar_t(u"没连上：\n", u"Didn't connect:\n") + ar_clean(ar_rt["error"]))
    else:
        $ _ar_p = ar_parse(ar_rt["reply"], 200)
        if _ar_p["emotion"]:
            $ ar_show_emo(_ar_p["emotion"])
        $ renpy.say(m, ar_t(u"连上了。她说：", u"Connected. She says: ") + ar_clean(_ar_p["text"]))
    return


# ============================================================ 状态页
label ariadne_selfcheck:
    $ _ar_cfg = ar_cfg()
    python:
        _ar_lines = []
        _ar_lines.append(ar_t(u"配置文件：%s" % ARIADNE_CFG_PATH, u"Config file: %s" % ARIADNE_CFG_PATH))
        _ar_lines.append(ar_t(u"文件存在：%s" % (u"是" if os.path.exists(ARIADNE_CFG_PATH) else u"否"), u"Exists: %s" % (u"yes" if os.path.exists(ARIADNE_CFG_PATH) else u"no")))
        try:
            _ar_size = os.path.getsize(ARIADNE_CFG_PATH)
        except Exception:
            _ar_size = -1
        _ar_lines.append(ar_t(u"文件大小：%d 字节" % _ar_size, u"Size: %d bytes" % _ar_size))
        try:
            _f = io.open(ARIADNE_CFG_PATH, "r", encoding="utf-8")
            _ar_txt = _f.read()
            _f.close()
        except Exception as _e:
            _ar_txt = u"(读取异常 %r)" % (_e,)
        _ar_lines.append(ar_t(u"正文长度：%d" % len(_ar_txt), u"Length: %d" % len(_ar_txt)))
        _ar_lines.append(ar_t(u"前 70 字：%s" % ar_clean(_ar_txt[:70].replace(u"\n", u" ")), u"First 70 chars: %s" % ar_clean(_ar_txt[:70].replace(u"\n", u" "))))
        _ar_lines.append(ar_t(u"含 api_key 字样：%s" % (u"是" if (u"api_key" in _ar_txt) else u"否"), u"Contains api_key: %s" % (u"yes" if (u"api_key" in _ar_txt) else u"no")))
        _ar_lines.append(ar_t(u"读到的 Key 长度：%d" % len(_ar_cfg.get("api_key") or u""), u"Key length read: %d" % len(_ar_cfg.get("api_key") or u"")))
        _ar_lines.append(ar_t(u"地址：%s" % _ar_cfg.get("api_base"), u"Base: %s" % _ar_cfg.get("api_base")))
        _ar_lines.append(ar_t(u"模型：%s" % _ar_cfg.get("model"), u"Model: %s" % _ar_cfg.get("model")))
        ar_log(u"自检: " + u" | ".join(_ar_lines))
    $ renpy.say(m, u"\n".join(_ar_lines))
    return


label ariadne_status_page:
    call screen ariadne_status_screen
    return


screen ariadne_status_screen():
    tag menu
    modal True
    add Solid("#4B3A45A0")
    frame:
        background Solid("#FFF6F9")
        xalign 0.5
        yalign 0.5
        xpadding 40
        ypadding 30
        vbox:
            spacing 10
            text ar_t(u"ARIADNE · 她的状态", u"ARIADNE · Her status") size 30 color "#E8608F"
            null height 6
            $ _ar_i = ar_cfg()
            python:
                try:
                    _ar_aff = persistent._mas_affection.get("affection", 0)
                except Exception:
                    _ar_aff = 0
                _ar_total = getattr(persistent, "ariadne_talk_total", 0) or 0
                _ar_today = getattr(persistent, "ariadne_talk_today", 0) or 0
                _ar_model = _ar_i.get("model") or u"未设置"
                _ar_base = _ar_i.get("api_base") or u"未设置"
                _ar_last = ar_recent_native(1)
            text ar_t(u"好感值：%d" % _ar_aff, u"Affection: %d" % _ar_aff) size 22 color "#4B3A45"
            text ar_t(u"今日对话：%d 次　　累计：%d 次" % (_ar_today, _ar_total), u"Today: %d    Total: %d" % (_ar_today, _ar_total)) size 22 color "#4B3A45"
            text ar_t(u"当前模型：%s" % _ar_model, u"Model: %s" % _ar_model) size 20 color "#4B3A45"
            text ar_t(u"接口地址：%s" % _ar_base, u"Base URL: %s" % _ar_base) size 18 color "#4B3A45"
            if _ar_last:
                text ar_t(u"她上一句原生台词：%s" % ar_clean(_ar_last[-1])[:60], u"Her last in-game line: %s" % ar_clean(_ar_last[-1])[:60]) size 18 color "#E8608F"
            null height 10
            textbutton ar_t(u"关闭", u"Close") action Return() text_size 22 text_color "#FFFFFF" background Solid("#FF9EC4") xpadding 24 ypadding 8 xalign 0.5
