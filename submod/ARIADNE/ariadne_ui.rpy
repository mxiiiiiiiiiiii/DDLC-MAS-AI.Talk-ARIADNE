# ARIADNE · 界面与对话流程
# 页面一：设置（地址 / Key / 模型 / 语气 / 开关）
# 页面二：她的状态（好感、今日对话、最近情绪）

init 5 python:
    addEvent(Event(
        persistent.event_database,
        eventlabel="ariadne_chat",
        category=["AI", "talk"],
        prompt="和莫妮卡聊天（AI）",
        pool=True,
        unlocked=True,
    ))
    addEvent(Event(
        persistent.event_database,
        eventlabel="ariadne_settings",
        category=["AI", "talk"],
        prompt="AI 聊天设置",
        pool=True,
        unlocked=True,
    ))
    addEvent(Event(
        persistent.event_database,
        eventlabel="ariadne_status_page",
        category=["AI", "talk"],
        prompt="AI 聊天的状态",
        pool=True,
        unlocked=True,
    ))


# ============================================================ 对话主体
label ariadne_chat:
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        $ renpy.say(m, "想和我用 AI 聊天对吧？先让我知道要连哪个模型——就一次，之后都不用再填了。")
        call ariadne_settings
        $ _ar_cfg = ar_cfg()
        if not ar_configured(_ar_cfg):
            $ renpy.say(m, "还没填好呢，等你想弄的时候再叫我。")
            return

    $ renpy.say(m, "我在。想说什么都可以，直接按回车就是结束。")

label ariadne_chat_input:
    $ _ar_text = renpy.input("对莫妮卡说：", length=200, exclude="{}[]").strip()
    if not _ar_text:
        $ renpy.say(m, "好，那我们下次再聊。")
        return
    if _ar_text in (u"退出", u"exit", u"quit"):
        return

    $ ar_start(_ar_text, _ar_cfg)
    while ar_rt["busy"]:
        pause 0.1

    if ar_rt["error"]:
        $ _ar_err = ar_clean(ar_rt["error"])
        $ renpy.say(m, "……等一下，我这边好像没接上。\n" + _ar_err)
        jump ariadne_chat_input

    $ _ar_parsed = ar_parse(ar_rt["reply"], _ar_cfg.get("max_reply_chars", 260))
    if not _ar_parsed["text"]:
        $ renpy.say(m, "……我刚才走神了，你再说一遍好不好？")
        jump ariadne_chat_input

    if _ar_cfg.get("auto_emotion", True) and _ar_parsed["emotion"]:
        $ ar_show_emo(_ar_parsed["emotion"])

    $ ar_ctx["ai_speaking"] = True
    $ renpy.say(m, ar_clean(_ar_parsed["text"]))
    $ ar_ctx["ai_speaking"] = False

    $ ar_push("ai", _ar_parsed["text"])
    $ ar_bump_talk()

    if _ar_parsed["affection"]:
        $ _ar_result = ar_apply_affection(_ar_text, _ar_parsed["affection"], _ar_cfg)
        if _ar_result > 0:
            $ renpy.say(m, "……嗯。{w=0.3}这句我记住了。")
        elif _ar_result < 0:
            $ renpy.say(m, "……你真的有在听我说话吗。")

    jump ariadne_chat_input


# ============================================================ 设置页
label ariadne_settings:
    $ _ar_cfg = ar_cfg()

label ariadne_settings_menu:
    $ _ar_cfg = ar_cfg()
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
            $ _ar_new = renpy.input("粘贴你的 API Key（只存在本机文件里，不会发到别处）：", default=_ar_cfg.get("api_key") or "", length=200).strip()
            if _ar_new:
                $ _ar_cfg["api_key"] = _ar_new
                $ ar_cfg_save(_ar_cfg)
                $ renpy.say(m, "记下了。")
            else:
                $ renpy.say(m, "那先不改。")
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

        "打开她的状态页":
            call ariadne_status_page
            jump ariadne_settings_menu

        "清空上下文（不动存档）":
            $ ar_clear_context()
            $ renpy.say(m, "好啦，刚才聊的那些我先不记得了。")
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
        $ _ar_url = renpy.input("API 地址（到 /v1 为止，例如 https://api.deepseek.com/v1）：", default=_ar_cfg.get("api_base") or "", length=200).strip()
        if _ar_url:
            $ _ar_cfg["api_base"] = _ar_url.rstrip(u"/")
            $ ar_cfg_save(_ar_cfg)
    $ renpy.say(m, "地址变成 %s 了。" % _ar_cfg["api_base"])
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
            $ renpy.say(m, "用 %s。" % _ar_pick)
            return
    $ _ar_new = renpy.input("模型名（照服务商文档抄）：", default=_ar_cfg.get("model") or "", length=80).strip()
    if _ar_new:
        $ _ar_cfg["model"] = _ar_new
        $ ar_cfg_save(_ar_cfg)
        $ renpy.say(m, "好，用 %s。" % _ar_new)
    return


label ariadne_test_link:
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        $ renpy.say(m, "地址、Key、模型三样还差东西，填完再测吧。")
        return
    $ renpy.say(m, "等我一下……")
    $ ar_start(u"（这是一次连接测试，请用一句话跟我打个招呼）", _ar_cfg)
    while ar_rt["busy"]:
        pause 0.1
    if ar_rt["error"]:
        $ renpy.say(m, "没连上：\n" + ar_clean(ar_rt["error"]))
    else:
        $ _ar_p = ar_parse(ar_rt["reply"], 200)
        if _ar_p["emotion"]:
            $ ar_show_emo(_ar_p["emotion"])
        $ renpy.say(m, "连上了。她说：" + ar_clean(_ar_p["text"]))
    return


# ============================================================ 状态页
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
            text "ARIADNE · 她的状态" size 30 color "#E8608F"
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
            text ("好感值：%d" % _ar_aff) size 22 color "#4B3A45"
            text ("今日对话：%d 次　　累计：%d 次" % (_ar_today, _ar_total)) size 22 color "#4B3A45"
            text ("当前模型：%s" % _ar_model) size 20 color "#4B3A45"
            text ("接口地址：%s" % _ar_base) size 18 color "#4B3A45"
            if _ar_last:
                text ("她上一句原生台词：%s" % ar_clean(_ar_last[-1])[:60]) size 18 color "#E8608F"
            null height 10
            textbutton "关闭" action Return() text_size 22 text_color "#FFFFFF" background Solid("#FF9EC4") xpadding 24 ypadding 8 xalign 0.5
