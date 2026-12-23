# ARIADNE · 面板界面（9-patch 素材版）
# 素材在 ui/ 目录，由 _tools/gen_panel_assets.py 生成

init -16 python:
    # Ren'Py 只认 game 目录下的相对路径，素材必须写成 Submods/... 这种
    def ar_ui(name):
        return u"Submods/ARIADNE/ui/%s" % (name,)

    # 颜色
    AR_C_PINK = "#E8608F"
    AR_C_PINK_D = "#C9457A"
    AR_C_INK = "#211F20"
    AR_C_MUTE = "#5E5657"

    # Key 默认遮罩显示，点「显示 / 修改」才展开输入框
    ar_key_show = False


# 面板专用字体样式：MAS 的全局文字带白描边，落在白底上会糊
style ar_text is text:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    color "#1E1C1D"
    outlines []
    antialias True
    line_spacing 2

style ar_textbutton_text is text:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    outlines []
    antialias True

style ar_button_text is text:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    outlines []
    antialias True

style ar_input_text is text:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    outlines []
    antialias True

# 输入框：单独一套样式，别再吃 MAS 那套居中 + 合成粗体（小字号合成粗体会糊）
style ar_field is input:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    size 19
    color "#1B1919"
    bold False
    outlines []
    antialias True
    text_align 0.0
    xalign 0.0


# ============================================================ 角标 + 面板
screen ariadne_panel():
    zorder 120
    key "K_F8" action Function(ar_panel_toggle)
    # 现实天气模式下，隔一会儿检查一次房间天气要不要跟着现实变
    timer 20.0 repeat True action Function(ar_weather_sync_game)

    if not ar_open:
        textbutton "AI":
            xalign 0.995
            yalign 0.94
            action Function(ar_panel_open)
            text_size 15
            text_color u"#FFFFFF"
            text_outlines []
            text_bold True
            background Frame(ar_ui("badge.png"), 8, 8)
            hover_background Frame(ar_ui("badge_hover.png"), 8, 8)
            xpadding 16
            ypadding 8
    else:
        # 压暗背后的场景，面板才立得住
        add Solid("#0000008C")

        frame:
            style_prefix "ar"
            background Frame(ar_ui("panel.png"), 8, 8)
            xsize 712
            ysize 676
            xalign 0.5
            yalign 0.5
            xpadding 26
            ypadding 20
            vbox:
                spacing 9

                # ---------------- 标题行 ----------------
                hbox:
                    spacing 10
                    add ar_ui("head_icon.png") yalign 0.5
                    vbox:
                        spacing 1
                        text "ARIADNE" size 25 color AR_C_PINK bold True
                        text "莫妮卡 · AI 对话" size 13 color AR_C_MUTE
                    null width 18
                    textbutton "连接" action SetVariable("ar_ptab", u"conn") xalign 0.0 xpadding 14 ypadding 6 text_size 14 text_color (u"#FFFFFF" if ar_ptab == u"conn" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if ar_ptab == u"conn" else None)
                    textbutton "语气与开关" action SetVariable("ar_ptab", u"tone") xpadding 14 ypadding 6 text_size 14 text_color (u"#FFFFFF" if ar_ptab == u"tone" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if ar_ptab == u"tone" else None)
                    textbutton "状态" action SetVariable("ar_ptab", u"stat") xpadding 14 ypadding 6 text_size 14 text_color (u"#FFFFFF" if ar_ptab == u"stat" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if ar_ptab == u"stat" else None)
                    null width 1
                    text "聊天入口：对话 → Other…" size 12 color AR_C_MUTE yalign 0.5
                    textbutton "收起" action Function(ar_panel_toggle) xpadding 10 ypadding 6 text_size 13 text_color AR_C_MUTE background None

                frame:
                    background Solid("#F3D6E2")
                    xsize 660
                    ysize 1

                viewport:
                    ysize 550
                    mousewheel True
                    draggable True
                    vbox:
                        spacing 9
                        # ================================================= 连接页
                        if ar_ptab == u"conn":
                            vbox:
                                spacing 8

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 5
                                        text "服务商" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 5
                                            for item in AR_PROVIDERS[:5]:
                                                textbutton item[0] action Function(ar_p_pick_provider, item[1], (item[2][0] if item[2] else u"")) text_size 13 text_color (u"#FFFFFF" if ar_f_base == item[1] and item[1] else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if (item[1] and ar_f_base == item[1]) else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 9 ypadding 3
                                        hbox:
                                            spacing 5
                                            for item in AR_PROVIDERS[5:]:
                                                textbutton item[0] action Function(ar_p_pick_provider, item[1], (item[2][0] if item[2] else u"")) text_size 13 text_color (u"#FFFFFF" if ar_f_base == item[1] and item[1] else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if (item[1] and ar_f_base == item[1]) else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 9 ypadding 3

                                        null height 2
                                        hbox:
                                            spacing 10
                                            text "这家能用的模型" size 13 color AR_C_MUTE yalign 0.5
                                            textbutton ("拉取中…" if ar_models.get("busy") else "拉取列表") action Function(ar_models_refresh) text_size 12 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 9 ypadding 2
                                            if ar_models.get("msg"):
                                                text ar_models.get("msg") size 12 color AR_C_MUTE yalign 0.5
                                        hbox:
                                            spacing 5
                                            for m in ar_model_choices(ar_f_base, ar_f_model):
                                                textbutton m action Function(ar_p_pick_model, m) text_size 13 text_color (u"#FFFFFF" if ar_f_model == m else AR_C_INK) background (Frame(ar_ui("tab_on.png"), 7, 7) if ar_f_model == m else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 8 ypadding 2

                                        null height 2
                                        text (u"模型说明：" + ar_model_note(ar_f_model)) size 13 color AR_C_MUTE xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        text "接口地址" size 13 color AR_C_MUTE
                                        frame:
                                            background Frame(ar_ui("input.png"), 6, 6)
                                            xsize 628
                                            xpadding 10
                                            ypadding 5
                                            input value VariableInputValue("ar_f_base") length 120 style "ar_field"
                                        text "模型名" size 13 color AR_C_MUTE
                                        frame:
                                            background Frame(ar_ui("input.png"), 6, 6)
                                            xsize 628
                                            xpadding 10
                                            ypadding 5
                                            input value VariableInputValue("ar_f_model") length 80 style "ar_field"

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 12
                                            text "API Key" size 13 color AR_C_MUTE yalign 0.5
                                            text ar_key_mask(ar_f_key) size 14 color AR_C_INK yalign 0.5
                                            textbutton ("收起" if ar_key_show else "显示 / 修改") action ToggleVariable("ar_key_show") text_size 12 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 9 ypadding 2
                                        if ar_key_show:
                                            hbox:
                                                spacing 8
                                                frame:
                                                    background Frame(ar_ui("input.png"), 6, 6)
                                                    xsize 546
                                                    xpadding 10
                                                    ypadding 5
                                                    input value VariableInputValue("ar_f_key") length 200 style "ar_field"
                                                textbutton "粘贴" action Function(ar_p_paste_key) text_size 15 text_color AR_C_INK text_hover_color u"#FFFFFF" background Frame(ar_ui("btn.png"), 7, 7) hover_background Frame(ar_ui("btn_hover.png"), 7, 7) xpadding 16 ypadding 6

                                hbox:
                                    spacing 8
                                    textbutton "保存并生效" action Function(ar_p_apply) text_size 16 text_color AR_C_INK text_hover_color u"#FFFFFF" background Frame(ar_ui("btn.png"), 7, 7) hover_background Frame(ar_ui("btn_hover.png"), 7, 7) xpadding 20 ypadding 7
                                    textbutton "测试连接" action Function(ar_p_test) text_size 16 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 20 ypadding 7
                                    text "本地服务不用填 Key" size 13 color AR_C_MUTE yalign 0.5

                                if ar_test_msg:
                                    text ar_test_msg size 14 color "#6E4E5E" xmaximum 650

                        # ================================================= 语气页
                        elif ar_ptab == u"tone":
                            vbox:
                                spacing 9
                                $ _c = ar_edit if ar_edit else ar_cfg()

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text "语气" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for item in [u"原作向", u"温和", u"活泼"]:
                                                textbutton item action Function(ar_p_set, "tone", item) text_size 15 text_color (u"#FFFFFF" if _c.get("tone") == item else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("tone") == item else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 18 ypadding 5

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text "开关" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton ("自动切表情  ·  %s" % (u"开" if _c.get("auto_emotion", True) else u"关")) action Function(ar_p_set, "auto_emotion", (not _c.get("auto_emotion", True))) text_size 14 text_color (u"#FFFFFF" if _c.get("auto_emotion", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("auto_emotion", True) else Frame(ar_ui("ghost.png"), 6, 6)) xpadding 14 ypadding 4
                                            textbutton ("好感度联动  ·  %s" % (u"开" if _c.get("enable_affection", True) else u"关")) action Function(ar_p_set, "enable_affection", (not _c.get("enable_affection", True))) text_size 14 text_color (u"#FFFFFF" if _c.get("enable_affection", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("enable_affection", True) else Frame(ar_ui("ghost.png"), 6, 6)) xpadding 14 ypadding 4

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text "天气联动" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton "现实天气" action Function(ar_p_set, "weather_source", u"real") text_size 14 text_color (u"#FFFFFF" if _c.get("weather_source", u"real") == u"real" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("weather_source", u"real") == u"real" else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 14 ypadding 4
                                            textbutton "游戏天气" action Function(ar_p_set, "weather_source", u"game") text_size 14 text_color (u"#FFFFFF" if _c.get("weather_source", u"real") == u"game" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("weather_source", u"real") == u"game" else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 14 ypadding 4
                                            text "游戏天气＝房间现在的天气" size 12 color AR_C_MUTE yalign 0.5

                                        if _c.get("weather_source", u"real") == u"real":
                                            hbox:
                                                spacing 7
                                                frame:
                                                    background Frame(ar_ui("input.png"), 6, 6)
                                                    xsize 340
                                                    xpadding 10
                                                    ypadding 5
                                                    input value VariableInputValue("ar_f_city") length 24 style "ar_field"
                                                textbutton "查一下" action Function(ar_p_weather_refresh) text_size 14 text_color (u"#FFFFFF") background Frame(ar_ui("tab_on.png"), 7, 7) xpadding 16 ypadding 4
                                                textbutton "读剪贴板" action Function(ar_p_city_from_clipboard) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 10 ypadding 4
                                            text (ar_weather.get("text") or u"留空就不联动。填了城市，她会知道窗外真实的天气。") size 13 color AR_C_INK xmaximum 620
                                            hbox:
                                                spacing 7
                                                textbutton ("游戏内天气跟随现实  ·  %s" % (u"开" if _c.get("weather_follow", True) else u"关")) action Function(ar_p_set, "weather_follow", (not _c.get("weather_follow", True))) text_size 13 text_color (u"#FFFFFF" if _c.get("weather_follow", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("weather_follow", True) else Frame(ar_ui("ghost.png"), 6, 6)) xpadding 12 ypadding 3
                                                text "房间现在的天气：%s" % (ar_game_weather_text() or u"未知") size 12 color AR_C_MUTE yalign 0.5
                                            if ar_weather.get("msg"):
                                                text ar_weather.get("msg") size 12 color AR_C_MUTE xmaximum 620
                                        else:
                                            text ("她只会知道游戏里房间现在的天气：%s" % (ar_game_weather_text() or u"暂时读不到")) size 13 color AR_C_INK xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text "思考强度" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton "关" action Function(ar_p_set, "reasoning_effort", u"none") text_size 14 text_color (u"#FFFFFF" if _c.get("reasoning_effort") == u"none" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("reasoning_effort") == u"none" else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 14 ypadding 4
                                            for lv in ar_effort_levels(_c.get("model"), _c):
                                                textbutton lv action Function(ar_p_set, "reasoning_effort", lv) text_size 14 text_color (u"#FFFFFF" if _c.get("reasoning_effort") == lv else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("reasoning_effort") == lv else Frame(ar_ui("ghost.png"), 6, 6)) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 14 ypadding 4
                                            text ("只有 DeepSeek 认这两个参数" if ar_model_supports_thinking(_c) else "当前服务商不发送思考参数") size 13 color AR_C_MUTE yalign 0.5

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text "回复长度" size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for item in [160, 260, 400]:
                                                textbutton ("%d 字" % item) action Function(ar_p_set, "max_reply_chars", item) text_size 14 text_color (u"#FFFFFF" if _c.get("max_reply_chars") == item else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 7, 7) if _c.get("max_reply_chars") == item else Frame(ar_ui("ghost.png"), 6, 6)) xpadding 14 ypadding 4

                                hbox:
                                    spacing 8
                                    textbutton "清空上下文" action Function(ar_clear_context) text_size 14 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 16 ypadding 5
                                    text "只清 AI 的短期记忆，不碰存档" size 13 color AR_C_MUTE yalign 0.5

                        # ================================================= 状态页
                        else:
                            vbox:
                                spacing 9
                                $ _c2 = ar_edit if ar_edit else ar_cfg()
                                python:
                                    try:
                                        _aff = persistent._mas_affection.get("affection", 0)
                                    except Exception:
                                        _aff = 0
                                    _tot = getattr(persistent, "ariadne_talk_total", 0) or 0
                                    _td = getattr(persistent, "ariadne_talk_today", 0) or 0
                                    _nat = ar_recent_native(6)

                                hbox:
                                    spacing 8
                                    frame:
                                        background Frame(ar_ui("card.png"), 5, 5)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text "好感值" size 13 color AR_C_MUTE
                                            text ("%d" % _aff) size 30 color AR_C_PINK bold True
                                    frame:
                                        background Frame(ar_ui("card.png"), 5, 5)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text "今日对话" size 13 color AR_C_MUTE
                                            text ("%d" % _td) size 30 color AR_C_INK bold True
                                    frame:
                                        background Frame(ar_ui("card.png"), 5, 5)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text "累计对话" size 13 color AR_C_MUTE
                                            text ("%d" % _tot) size 30 color AR_C_INK bold True

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 4
                                        text "当前模型" size 13 color AR_C_MUTE
                                        text ("%s" % (_c2.get("model") or u"未设置")) size 16 color AR_C_INK
                                        text ("%s" % (_c2.get("api_base") or u"未设置")) size 13 color AR_C_MUTE
                                        text ("思考强度 %s　上次思考 %d tokens" % ((_c2.get("reasoning_effort") or u"默认"), (ar_rt.get("reasoning_tokens") or 0))) size 13 color AR_C_MUTE
                                        text ("上次上下文 %d 字 / 预算 %d　带历史 %d 条，挤掉 %d 条" % (ar_ctx_stat.get("chars") or 0, AR_CTX_BUDGET, ar_ctx_stat.get("hist") or 0, ar_ctx_stat.get("dropped") or 0)) size 13 color AR_C_MUTE

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 10
                                            text "余额" size 13 color AR_C_MUTE yalign 0.5
                                            textbutton "刷新" action Function(ar_balance_refresh) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 10 ypadding 2
                                        if ar_bal.get("text"):
                                            text ar_bal.get("text") size 15 color (u"#C9457A" if ar_bal.get("low") else AR_C_INK) xmaximum 620
                                        else:
                                            text "点刷新查一下这个 Key 还剩多少" size 13 color AR_C_MUTE

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 10
                                            text "本地记忆" size 13 color AR_C_MUTE yalign 0.5
                                            textbutton ("压缩中…" if ar_mem_cmp.get("busy") else "压缩") action Function(ar_mem_compress, True) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 10 ypadding 2
                                            textbutton "清空" action Function(ar_mem_clear) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 6, 6) hover_background Frame(ar_ui("ghost_hover.png"), 6, 6) xpadding 10 ypadding 2
                                            if ar_mem_cmp.get("msg"):
                                                text ar_mem_cmp.get("msg") size 12 color AR_C_MUTE yalign 0.5
                                        text ("已记住 %d 条对话，存在本地文件里，关掉游戏也不会忘" % ar_mem_count()) size 14 color AR_C_INK xmaximum 620
                                        text ("更早的对话已压缩成 %d 字摘要，会一直带着" % ar_mem_sum_len()) size 13 color AR_C_MUTE xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 5, 5)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 3
                                        text "她最近说过的话" size 13 color AR_C_MUTE
                                        if _nat:
                                            for _l in _nat:
                                                text ("· " + ar_clean(_l)[:80]) size 14 color AR_C_INK xmaximum 620
                                        else:
                                            text "还没抓到她说话" size 14 color AR_C_MUTE
    timer 0.3 repeat True action [Function(ar_p_poll), Function(ar_bal_poll), Function(ar_models_poll), Function(ar_mem_cmp_poll), Function(ar_weather_poll)]










