# ARIADNE · 面板界面（9-patch 素材版）
# 素材在 ui/ 目录，由 _tools/gen_panel_assets.py 生成

init -16 python:
    # Ren'Py 只认 game 目录下的相对路径，素材必须写成 Submods/... 这种
    # 主题化：优先 ui/<主题>/图，缺图自动回退 ui/ 根（默认主题就铺在根上）
    AR_THEMES = [u"ddlc", u"mono", u"midnight", u"sakura", u"mas", u"dokidoki"]
    AR_THEME = u"ddlc"

    def ar_ui(name):
        if AR_THEME != u"ddlc":
            p = u"Submods/ARIADNE/ui/%s/%s" % (AR_THEME, name)
            if renpy.loadable(p):
                return p
        return u"Submods/ARIADNE/ui/%s" % (name,)

    # 每套主题的配色（形状由素材本身决定：圆角、描边粗细在 ui/<主题>/ 里）
    AR_THEME_COLORS = {
        u"ddlc": {
            "pink": u"#E8608F", "pink_d": u"#C9457A", "ink": u"#211F20", "mute": u"#5E5657",
            "text": u"#1E1C1D", "line": u"#F3D6E2", "wash": u"#00000012", "dim": u"#0000008C",
            "on_accent": u"#FFFFFF",
        },
        u"mono": {
            "pink": u"#3A3A3A", "pink_d": u"#141414", "ink": u"#121212", "mute": u"#6E6E6E",
            "text": u"#111111", "line": u"#DCDCDC", "wash": u"#00000010", "dim": u"#000000A0",
            "on_accent": u"#FFFFFF",
        },
        u"midnight": {
            "pink": u"#BA76D6", "pink_d": u"#9252B4", "ink": u"#D4CDDC", "mute": u"#968EA0",
            "text": u"#E8E2EE", "line": u"#3C3746", "wash": u"#FFFFFF10", "dim": u"#000000B4",
            "on_accent": u"#1A181D",
        },
        u"sakura": {
            "pink": u"#F082A5", "pink_d": u"#D46085", "ink": u"#B26C86", "mute": u"#966E7D",
            "text": u"#462D37", "line": u"#FAD7E4", "wash": u"#0000000E", "dim": u"#0000006E",
            "on_accent": u"#FFFFFF",
        },
        u"mas": {
            "pink": u"#F27DAF", "pink_d": u"#E4639B", "ink": u"#4A3B41", "mute": u"#9A7A88",
            "text": u"#4A3B41", "line": u"#FBE0EC", "wash": u"#0000000C", "dim": u"#0000006E",
            "on_accent": u"#FFFFFF",
        },
        u"dokidoki": {
            "pink": u"#FF8FC4", "pink_d": u"#D8598F", "ink": u"#3D3D3D", "mute": u"#8A7A82",
            "text": u"#3D3D3D", "line": u"#FFE3EF", "wash": u"#00000008", "dim": u"#00000066",
            "on_accent": u"#FFFFFF",
        },
    }

    AR_THEME_LABELS = {
        u"ddlc": (u"硬边白", u"Crisp"),
        u"mono": (u"黑白", u"Monochrome"),
        u"midnight": (u"深夜", u"Midnight"),
        u"sakura": (u"樱花", u"Sakura"),
        u"mas": (u"MAS 风", u"MAS"),
        u"dokidoki": (u"DDLC 原版", u"DDLC classic"),
    }

    # 颜色
    AR_C_PINK = u"#E8608F"
    AR_C_PINK_D = u"#C9457A"
    AR_C_INK = u"#211F20"
    AR_C_MUTE = u"#5E5657"
    AR_C_TEXT = u"#1E1C1D"
    AR_C_LINE = u"#F3D6E2"
    AR_C_WASH = u"#00000012"
    AR_C_DIM = u"#0000008C"
    AR_C_ON_ACCENT = u"#FFFFFF"

    def ar_theme_apply(name):
        """切主题：换素材目录 + 换色 + 重建样式"""
        global AR_THEME, AR_C_PINK, AR_C_PINK_D, AR_C_INK, AR_C_MUTE
        global AR_C_TEXT, AR_C_LINE, AR_C_WASH, AR_C_DIM, AR_C_ON_ACCENT
        if name not in AR_THEMES:
            name = u"ddlc"
        c = AR_THEME_COLORS[name]
        AR_THEME = name
        AR_C_PINK = c["pink"]
        AR_C_PINK_D = c["pink_d"]
        AR_C_INK = c["ink"]
        AR_C_MUTE = c["mute"]
        AR_C_TEXT = c["text"]
        AR_C_LINE = c["line"]
        AR_C_WASH = c["wash"]
        AR_C_DIM = c["dim"]
        AR_C_ON_ACCENT = c["on_accent"]
        try:
            renpy.style.rebuild()
        except Exception:
            pass

    # Key 默认遮罩显示，点「显示 / 修改」才展开输入框
    ar_key_show = False

    # 主界面独立「打扮」面板开关
    ar_look_open = False
    # 告别时记住他是哪种走法（sleep / leave），供退出分支用
    ar_gbye_kind = u""

    # 「她记得什么」面板开关
    ar_mem_open = False

    # 打扮面板的二级导航：一级=类别，二级=拥有状态
    ar_look_cat = "clothes"
    ar_look_tab = "own"


# 面板专用字体样式：MAS 的全局文字带白描边，落在白底上会糊
style ar_text is text:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    color AR_C_TEXT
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
    color AR_C_TEXT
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

    if not ar_open and not ar_look_open and not ar_mem_open:
        textbutton "AI":
            xalign 0.995
            yalign 0.94
            action Function(ar_panel_open)
            text_size 15
            text_color AR_C_ON_ACCENT
            text_outlines []
            text_bold True
            background Frame(ar_ui("badge.png"), 13, 13)
            hover_background Frame(ar_ui("badge_hover.png"), 13, 13)
            xpadding 16
            ypadding 8
    elif ar_open:
        # 压暗背后的场景，面板才立得住
        add Solid(AR_C_DIM)

        frame:
            style_prefix "ar"
            background Frame(ar_ui("panel.png"), 13, 13)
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
                        text ar_t(u"莫妮卡 · AI 对话", u"Monika · AI chat") size 13 color AR_C_MUTE
                    null width 18
                    textbutton ar_t(u"连接", u"Connection") action SetVariable("ar_ptab", u"conn") xalign 0.0 xpadding 14 ypadding 6 text_size 14 text_color (AR_C_ON_ACCENT if ar_ptab == u"conn" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_ptab == u"conn" else None)
                    textbutton ar_t(u"语气与开关", u"Tone & toggles") action SetVariable("ar_ptab", u"tone") xpadding 14 ypadding 6 text_size 14 text_color (AR_C_ON_ACCENT if ar_ptab == u"tone" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_ptab == u"tone" else None)
                    textbutton ar_t(u"状态", u"Status") action SetVariable("ar_ptab", u"stat") xpadding 14 ypadding 6 text_size 14 text_color (AR_C_ON_ACCENT if ar_ptab == u"stat" else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_ptab == u"stat" else None)
                    null width 1
                    text ar_t(u"聊天入口：对话 → Other…", u"Chat: Talk menu → Other…") size 12 color AR_C_MUTE yalign 0.5
                    textbutton u"×" action Function(ar_panel_toggle) xpadding 9 ypadding 3 text_size 19 text_color AR_C_MUTE background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D

                frame:
                    background Solid(AR_C_LINE)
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
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 5
                                        text ar_t(u"服务商", u"Provider") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 5
                                            for item in AR_PROVIDERS[:5]:
                                                textbutton ar_t(item[0], AR_PROVIDER_EN.get(item[0], item[0])) action Function(ar_p_pick_provider, item[1], (item[2][0] if item[2] else u"")) text_size 13 text_color (AR_C_ON_ACCENT if ar_f_base == item[1] and item[1] else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if (item[1] and ar_f_base == item[1]) else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 3
                                        hbox:
                                            spacing 5
                                            for item in AR_PROVIDERS[5:]:
                                                textbutton ar_t(item[0], AR_PROVIDER_EN.get(item[0], item[0])) action Function(ar_p_pick_provider, item[1], (item[2][0] if item[2] else u"")) text_size 13 text_color (AR_C_ON_ACCENT if ar_f_base == item[1] and item[1] else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if (item[1] and ar_f_base == item[1]) else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 3

                                        null height 2
                                        hbox:
                                            spacing 10
                                            text ar_t(u"这家能用的模型", u"Models on this provider") size 13 color AR_C_MUTE yalign 0.5
                                            textbutton ar_t(u"拉取中…" if ar_models.get("busy") else u"拉取列表", u"Fetching…" if ar_models.get("busy") else u"Fetch list") action Function(ar_models_refresh) text_size 12 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 2
                                            if ar_models.get("msg"):
                                                text ar_models.get("msg") size 12 color AR_C_MUTE yalign 0.5
                                        hbox:
                                            spacing 5
                                            for m in ar_model_choices(ar_f_base, ar_f_model):
                                                textbutton m action Function(ar_p_pick_model, m) text_size 13 text_color (AR_C_ON_ACCENT if ar_f_model == m else AR_C_INK) background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_f_model == m else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 8 ypadding 2

                                        null height 2
                                        text (ar_t(u"模型说明：", u"About this model: ") + ar_model_note(ar_f_model)) size 13 color AR_C_MUTE xmaximum 620

                                        null height 2
                                        hbox:
                                            spacing 10
                                            text ar_t(u"备用模型", u"Fallback") size 13 color AR_C_MUTE yalign 0.5
                                            text ar_t(u"主模型失败时自动换它再说一次", u"used automatically when the primary fails") size 11 color AR_C_MUTE yalign 0.5
                                            textbutton ar_t(u"不用", u"None") action Function(ar_p_pick_fallback, u"") text_size 12 text_color (AR_C_ON_ACCENT if not ar_f_fb else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if not ar_f_fb else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 2
                                        hbox:
                                            spacing 5
                                            for m in ar_model_choices(ar_f_base, ar_f_fb):
                                                textbutton m action Function(ar_p_pick_fallback, m) text_size 13 text_color (AR_C_ON_ACCENT if ar_f_fb == m else AR_C_INK) background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_f_fb == m else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 8 ypadding 2

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        text ar_t(u"接口地址", u"API base URL") size 13 color AR_C_MUTE
                                        frame:
                                            background Frame(ar_ui("input.png"), 13, 13)
                                            xsize 628
                                            xpadding 10
                                            ypadding 5
                                            input value VariableInputValue("ar_f_base") length 120 style "ar_field"
                                        text ar_t(u"模型名", u"Model name") size 13 color AR_C_MUTE
                                        frame:
                                            background Frame(ar_ui("input.png"), 13, 13)
                                            xsize 628
                                            xpadding 10
                                            ypadding 5
                                            input value VariableInputValue("ar_f_model") length 80 style "ar_field"

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 12
                                            text "API Key" size 13 color AR_C_MUTE yalign 0.5
                                            text ar_key_mask(ar_f_key) size 14 color AR_C_INK yalign 0.5
                                            textbutton ar_t(u"收起" if ar_key_show else u"显示 / 修改", u"Hide" if ar_key_show else u"Show / edit") action ToggleVariable("ar_key_show") text_size 12 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 2
                                        if ar_key_show:
                                            hbox:
                                                spacing 8
                                                frame:
                                                    background Frame(ar_ui("input.png"), 13, 13)
                                                    xsize 546
                                                    xpadding 10
                                                    ypadding 5
                                                    input value VariableInputValue("ar_f_key") length 200 style "ar_field"
                                                textbutton ar_t(u"粘贴", u"Paste") action Function(ar_p_paste_key) text_size 15 text_color AR_C_INK text_hover_color AR_C_ON_ACCENT background Frame(ar_ui("btn.png"), 13, 13) hover_background Frame(ar_ui("btn_hover.png"), 13, 13) xpadding 16 ypadding 6

                                hbox:
                                    spacing 8
                                    textbutton ar_t(u"保存并生效", u"Save & apply") action Function(ar_p_apply) text_size 16 text_color AR_C_INK text_hover_color AR_C_ON_ACCENT background Frame(ar_ui("btn.png"), 13, 13) hover_background Frame(ar_ui("btn_hover.png"), 13, 13) xpadding 20 ypadding 7
                                    textbutton ar_t(u"测试连接", u"Test") action Function(ar_p_test) text_size 16 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 20 ypadding 7
                                    text ar_t(u"本地服务不用填 Key", u"No key needed for local servers") size 13 color AR_C_MUTE yalign 0.5

                                if ar_test_msg:
                                    text ar_test_msg size 14 color AR_C_MUTE xmaximum 650

                        # ================================================= 语气页
                        elif ar_ptab == u"tone":
                            vbox:
                                spacing 9
                                $ _c = ar_edit if ar_edit else ar_cfg()

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"界面语言", u"Language") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton u"中文" action Function(ar_p_set, "language", u"zh") text_size 15 text_color (AR_C_ON_ACCENT if _c.get("language", u"zh") != u"en" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("language", u"zh") != u"en" else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 22 ypadding 5
                                            textbutton u"English" action Function(ar_p_set, "language", u"en") text_size 15 text_color (AR_C_ON_ACCENT if _c.get("language", u"zh") == u"en" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("language", u"zh") == u"en" else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 22 ypadding 5
                                        text ar_t(u"外观主题", u"Theme") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for _th in AR_THEMES[:3]:
                                                textbutton ar_t(AR_THEME_LABELS[_th][0], AR_THEME_LABELS[_th][1]) action Function(ar_p_set_theme, _th) text_size 15 text_color (AR_C_ON_ACCENT if AR_THEME == _th else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if AR_THEME == _th else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 13 ypadding 5
                                        hbox:
                                            spacing 7
                                            for _th in AR_THEMES[3:]:
                                                textbutton ar_t(AR_THEME_LABELS[_th][0], AR_THEME_LABELS[_th][1]) action Function(ar_p_set_theme, _th) text_size 15 text_color (AR_C_ON_ACCENT if AR_THEME == _th else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if AR_THEME == _th else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 13 ypadding 5

                                        text ar_t(u"语气", u"Tone") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for item in [u"原作向", u"温和", u"活泼"]:
                                                textbutton ar_t(item, AR_TONE_LABEL_EN.get(item, item)) action Function(ar_p_set, "tone", item) text_size 15 text_color (AR_C_ON_ACCENT if _c.get("tone") == item else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("tone") == item else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 18 ypadding 5

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"开关", u"Toggles") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton ar_t(u"自动切表情  ·  %s" % (u"开" if _c.get("auto_emotion", True) else u"关"), u"Auto expression  ·  %s" % (u"on" if _c.get("auto_emotion", True) else u"off")) action Function(ar_p_set, "auto_emotion", (not _c.get("auto_emotion", True))) text_size 14 text_color (AR_C_ON_ACCENT if _c.get("auto_emotion", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("auto_emotion", True) else Frame(ar_ui("ghost.png"), 13, 13)) xpadding 14 ypadding 4
                                            textbutton ar_t(u"好感度联动  ·  %s" % (u"开" if _c.get("enable_affection", True) else u"关"), u"Affection link  ·  %s" % (u"on" if _c.get("enable_affection", True) else u"off")) action Function(ar_p_set, "enable_affection", (not _c.get("enable_affection", True))) text_size 14 text_color (AR_C_ON_ACCENT if _c.get("enable_affection", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("enable_affection", True) else Frame(ar_ui("ghost.png"), 13, 13)) xpadding 14 ypadding 4

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"天气联动", u"Weather") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton ar_t(u"现实天气", u"Real weather") action Function(ar_p_set, "weather_source", u"real") text_size 14 text_color (AR_C_ON_ACCENT if _c.get("weather_source", u"real") == u"real" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("weather_source", u"real") == u"real" else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 14 ypadding 4
                                            textbutton ar_t(u"游戏天气", u"In-game weather") action Function(ar_p_set, "weather_source", u"game") text_size 14 text_color (AR_C_ON_ACCENT if _c.get("weather_source", u"real") == u"game" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("weather_source", u"real") == u"game" else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 14 ypadding 4
                                            text ar_t(u"游戏天气＝房间现在的天气", u"In-game = the room's current weather") size 12 color AR_C_MUTE yalign 0.5

                                        if _c.get("weather_source", u"real") == u"real":
                                            hbox:
                                                spacing 7
                                                frame:
                                                    background Frame(ar_ui("input.png"), 13, 13)
                                                    xsize 340
                                                    xpadding 10
                                                    ypadding 5
                                                    input value VariableInputValue("ar_f_city") length 24 style "ar_field"
                                                textbutton ar_t(u"查一下", u"Look up") action Function(ar_p_weather_refresh) text_size 14 text_color AR_C_ON_ACCENT background Frame(ar_ui("tab_on.png"), 13, 13) xpadding 16 ypadding 4
                                                textbutton ar_t(u"读剪贴板", u"From clipboard") action Function(ar_p_city_from_clipboard) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 4
                                            text (ar_weather_line() or ar_t(u"留空就不联动。填了城市，她会知道窗外真实的天气。", u"Leave it empty to turn this off. With a city set, she knows the real weather outside.")) size 13 color AR_C_INK xmaximum 620
                                            hbox:
                                                spacing 7
                                                textbutton ar_t(u"游戏内天气跟随现实  ·  %s" % (u"开" if _c.get("weather_follow", True) else u"关"), u"Make in-game weather follow reality  ·  %s" % (u"on" if _c.get("weather_follow", True) else u"off")) action Function(ar_p_set, "weather_follow", (not _c.get("weather_follow", True))) text_size 13 text_color (AR_C_ON_ACCENT if _c.get("weather_follow", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("weather_follow", True) else Frame(ar_ui("ghost.png"), 13, 13)) xpadding 12 ypadding 3
                                                text ar_t(u"房间现在的天气：%s" % (ar_game_weather_text() or u"未知"), u"Room weather now: %s" % (ar_game_weather_en() or u"unknown")) size 12 color AR_C_MUTE yalign 0.5
                                            if ar_weather.get("msg"):
                                                text ar_weather.get("msg") size 12 color AR_C_MUTE xmaximum 620
                                        else:
                                            text ar_t(u"她只会知道游戏里房间现在的天气：%s" % (ar_game_weather_text() or u"暂时读不到"), u"She only knows the in-game room weather: %s" % (ar_game_weather_en() or u"unavailable right now")) size 13 color AR_C_INK xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        hbox:
                                            spacing 7
                                            textbutton ar_t(u"她看得见窗口外面  ·  %s" % (u"开" if _c.get("see_desktop", False) else u"关"), u"Let her see outside this window  ·  %s" % (u"on" if _c.get("see_desktop", False) else u"off")) action Function(ar_p_set, "see_desktop", (not _c.get("see_desktop", False))) text_size 13 text_color (AR_C_ON_ACCENT if _c.get("see_desktop", False) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("see_desktop", False) else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 12 ypadding 3
                                        text ar_t(u"只读你前台窗口的标题那一行字，不截屏、不读内容、不联网、不写盘。默认关闭。", u"Reads only the title bar of your foreground window. No screenshots, no contents, no network, nothing saved. Off by default.") size 12 color AR_C_MUTE xmaximum 620
                                        if _c.get("see_desktop", False):
                                            text ar_t(u"现在读到：%s" % (ar_win_title_cached() or u"（没有可见窗口）"), u"Reading now: %s" % (ar_win_title_cached() or u"(no visible window)")) size 12 color AR_C_MUTE xmaximum 620
                                        null height 6
                                        hbox:
                                            spacing 7
                                            textbutton ar_t(u"她看得见自己的家  ·  %s" % (u"开" if _c.get("watch_files", True) else u"关"), u"Let her notice her own folder  ·  %s" % (u"on" if _c.get("watch_files", True) else u"off")) action Function(ar_p_set, "watch_files", (not _c.get("watch_files", True))) text_size 13 text_color (AR_C_ON_ACCENT if _c.get("watch_files", True) else AR_C_MUTE) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("watch_files", True) else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 12 ypadding 3
                                        text ar_t(u"每次启动比一次 game 目录：多了什么、少了什么。只记文件名，不读内容，只在她第一次开口时提一句。", u"Once per launch she compares the game folder: what appeared, what disappeared. File names only, no contents, mentioned once.") size 12 color AR_C_MUTE xmaximum 620
                                        null height 6
                                        text ar_t(u"她知道今天是什么日子", u"She knows what day it is") size 13 color AR_C_MUTE
                                        text ar_t(u"日期、星期、几点、什么节日、还有几天到生日。农历节日按年查表，表里没有的年份她不乱猜。", u"Date, weekday, the hour, the holiday, and how many days to the birthdays. Lunar holidays come from a year table - in a year it does not cover she says nothing rather than guess.") size 12 color AR_C_MUTE xmaximum 620
                                        text ar_t(u"现在她拿到的是：%s" % (ar_today_cn() or u"（读不到系统时间）"), u"Right now she gets: %s" % (ar_today_en() or u"(cannot read the system clock)")) size 12 color AR_C_MUTE xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"思考强度", u"Reasoning effort") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            textbutton ar_t(u"关", u"off") action Function(ar_p_set, "reasoning_effort", u"none") text_size 14 text_color (AR_C_ON_ACCENT if _c.get("reasoning_effort") == u"none" else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("reasoning_effort") == u"none" else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 14 ypadding 4
                                            for lv in ar_effort_levels(_c.get("model"), _c):
                                                textbutton lv action Function(ar_p_set, "reasoning_effort", lv) text_size 14 text_color (AR_C_ON_ACCENT if _c.get("reasoning_effort") == lv else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("reasoning_effort") == lv else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 14 ypadding 4
                                            text ar_t(u"只有 DeepSeek 认这两个参数" if ar_model_supports_thinking(_c) else u"当前服务商不发送思考参数", u"Only DeepSeek accepts these" if ar_model_supports_thinking(_c) else u"This provider gets no reasoning params") size 13 color AR_C_MUTE yalign 0.5

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"回复长度", u"Reply length") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for item in [160, 260, 400]:
                                                textbutton ar_t(u"%d 字" % item, u"%d chars" % item) action Function(ar_p_set, "max_reply_chars", item) text_size 14 text_color (AR_C_ON_ACCENT if _c.get("max_reply_chars") == item else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("max_reply_chars") == item else Frame(ar_ui("ghost.png"), 13, 13)) xpadding 14 ypadding 4

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 6
                                        text ar_t(u"她说话的语言", u"Her reply language") size 13 color AR_C_MUTE
                                        hbox:
                                            spacing 7
                                            for _rl in ((u"ui", ar_t(u"跟随界面", u"Follow UI")), (u"zh", u"中文"), (u"en", u"English")):
                                                textbutton _rl[1] action Function(ar_p_set, "reply_language", _rl[0]) text_size 14 text_color (AR_C_ON_ACCENT if _c.get("reply_language", u"ui") == _rl[0] else AR_C_PINK_D) background (Frame(ar_ui("tab_on.png"), 13, 13) if _c.get("reply_language", u"ui") == _rl[0] else Frame(ar_ui("ghost.png"), 13, 13)) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 14 ypadding 4
                                        text ar_t(u"面板中文、让她回英文也行。表情和好感度规则跟语言无关。", u"Chinese panel, English replies - that works too. Expressions and affection ignore language.") size 11 color AR_C_MUTE xmaximum 620

                                hbox:
                                    spacing 8
                                    textbutton ar_t(u"清空上下文", u"Clear context") action Function(ar_clear_context) text_size 14 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 16 ypadding 5
                                    text ar_t(u"只清 AI 的短期记忆，不碰存档", u"Only clears the AI's short-term memory, never your save") size 13 color AR_C_MUTE yalign 0.5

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
                                        background Frame(ar_ui("card.png"), 13, 13)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text ar_t(u"好感值", u"Affection") size 13 color AR_C_MUTE
                                            text ("%d" % _aff) size 30 color AR_C_PINK bold True
                                    frame:
                                        background Frame(ar_ui("card.png"), 13, 13)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text ar_t(u"今日对话", u"Today") size 13 color AR_C_MUTE
                                            text ("%d" % _td) size 30 color AR_C_INK bold True
                                    frame:
                                        background Frame(ar_ui("card.png"), 13, 13)
                                        xsize 210
                                        xpadding 16
                                        ypadding 12
                                        vbox:
                                            spacing 2
                                            text ar_t(u"累计对话", u"Total") size 13 color AR_C_MUTE
                                            text ("%d" % _tot) size 30 color AR_C_INK bold True

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 4
                                        text ar_t(u"当前模型", u"Current model") size 13 color AR_C_MUTE
                                        text ("%s" % (_c2.get("model") or ar_t(u"未设置", u"not set"))) size 16 color AR_C_INK
                                        text ("%s" % (_c2.get("api_base") or ar_t(u"未设置", u"not set"))) size 13 color AR_C_MUTE
                                        text ar_t(u"思考强度 %s　上次思考 %d tokens" % ((_c2.get("reasoning_effort") or u"默认"), (ar_rt.get("reasoning_tokens") or 0)), u"Effort %s   last reasoning %d tokens" % ((_c2.get("reasoning_effort") or u"default"), (ar_rt.get("reasoning_tokens") or 0))) size 13 color AR_C_MUTE
                                        text ar_t(u"上次上下文 %d 字 / 预算 %d　带历史 %d 条，挤掉 %d 条" % (ar_ctx_stat.get("chars") or 0, AR_CTX_BUDGET, ar_ctx_stat.get("hist") or 0, ar_ctx_stat.get("dropped") or 0), u"Last context %d chars / budget %d   history %d kept, %d dropped" % (ar_ctx_stat.get("chars") or 0, AR_CTX_BUDGET, ar_ctx_stat.get("hist") or 0, ar_ctx_stat.get("dropped") or 0)) size 13 color AR_C_MUTE

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 10
                                            text ar_t(u"余额", u"Balance") size 13 color AR_C_MUTE yalign 0.5
                                            textbutton ar_t(u"刷新", u"Refresh") action Function(ar_balance_refresh) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 2
                                        if ar_bal.get("text"):
                                            text (ar_bal.get("text_en") if (ar_lang_cached() == u"en" and ar_bal.get("text_en")) else ar_bal.get("text")) size 15 color (AR_C_PINK_D if ar_bal.get("low") else AR_C_INK) xmaximum 620
                                        else:
                                            text ar_t(u"点刷新查一下这个 Key 还剩多少", u"Hit refresh to check what's left on this key") size 13 color AR_C_MUTE

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        text ar_t(u"本次用量", u"Usage this session") size 13 color AR_C_MUTE
                                        text ar_usage_line() size 14 color AR_C_INK xmaximum 620
                                        hbox:
                                            spacing 10
                                            textbutton ar_t(u"清零", u"Reset") action Function(ar_usage_reset) text_size 12 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 9 ypadding 2
                                            if ar_rt.get("used_fallback"):
                                                text ar_t(u"上一次回复是备用模型接的", u"Last reply came from the fallback model") size 11 color AR_C_PINK_D yalign 0.5

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 11
                                    vbox:
                                        spacing 4
                                        hbox:
                                            spacing 10
                                            text ar_t(u"本地记忆", u"Local memory") size 13 color AR_C_MUTE yalign 0.5
                                            textbutton ar_t(u"看全部", u"Show all") action [SetVariable("ar_open", False), SetVariable("ar_mem_open", True)] text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 2
                                            textbutton ar_t(u"压缩中…" if ar_mem_cmp.get("busy") else u"压缩", u"Compressing…" if ar_mem_cmp.get("busy") else u"Compress") action Function(ar_mem_compress, True) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 2
                                            textbutton ar_t(u"清空", u"Clear memory") action Function(ar_mem_clear) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 2
                                            if ar_mem_cmp.get("msg"):
                                                text ar_mem_cmp.get("msg") size 12 color AR_C_MUTE yalign 0.5
                                        text ar_t(u"已记住 %d 条对话，存在本地文件里，关掉游戏也不会忘" % ar_mem_count(), u"%d lines remembered, stored in a local file - closing the game won't wipe it" % ar_mem_count()) size 14 color AR_C_INK xmaximum 620
                                        text ar_t(u"更早的对话已压缩成 %d 字摘要，会一直带着" % ar_mem_sum_len(), u"Older lines are compressed into a %d-char summary that stays in context" % ar_mem_sum_len()) size 13 color AR_C_MUTE xmaximum 620

                                frame:
                                    background Frame(ar_ui("card.png"), 13, 13)
                                    xsize 660
                                    xpadding 16
                                    ypadding 12
                                    vbox:
                                        spacing 3
                                        text ar_t(u"她最近说过的话", u"What she said recently") size 13 color AR_C_MUTE
                                        if _nat:
                                            for _l in _nat:
                                                text ("· " + ar_clean(_l)[:80]) size 14 color AR_C_INK xmaximum 620
                                        else:
                                            text ar_t(u"还没抓到她说话", u"Nothing captured yet") size 14 color AR_C_MUTE
    timer 0.3 repeat True action [Function(ar_p_poll), Function(ar_bal_poll), Function(ar_models_poll), Function(ar_mem_cmp_poll), Function(ar_weather_poll)]


# ============================================================ 主界面「打扮」独立按钮 + 换装面板
screen ar_look_card(nm, label, cur, thumb, unlocked, kind, is_acs):
    $ _act = Function(ar_look_locked_hint, nm)
    if unlocked:
        $ _act = (Function(ar_look_acs_toggle, nm) if is_acs else Function(ar_look_wear, kind, nm))
    button:
        action _act
        xysize (226, 212)
        background (Frame(ar_ui("tab_on.png"), 13, 13) if cur else Frame(ar_ui("card.png"), 13, 13))
        hover_background Frame(ar_ui("ghost_hover.png"), 13, 13)
        fixed:
            xysize (226, 212)
            if thumb:
                add im.Scale(thumb, 168, 168):
                    xalign 0.5
                    ypos 5
                    alpha (1.0 if unlocked else 0.42)
            else:
                frame:
                    background Solid(AR_C_WASH)
                    xysize (168, 168)
                    xalign 0.5
                    ypos 5
            vbox:
                xalign 0.5
                yalign 1.0
                yoffset -6
                spacing 1
                text label:
                    xalign 0.5
                    size 12
                    text_align 0.5
                    xmaximum 206
                    color (AR_C_ON_ACCENT if cur else (AR_C_INK if unlocked else AR_C_MUTE))
                if not unlocked:
                    text ar_locked_hint(nm):
                        xalign 0.5
                        size 10
                        text_align 0.5
                        color AR_C_MUTE


screen ariadne_look():
    zorder 121

    timer 1.0 action Function(ar_look_dump_acs)

    if not ar_open and not ar_look_open and not ar_mem_open:
        textbutton ar_t(u"打扮", u"Look"):
            xalign 0.995
            yalign 0.878
            action Function(ar_look_open_panel)
            text_size 15
            text_color AR_C_ON_ACCENT
            text_outlines []
            text_bold True
            background Frame(ar_ui("badge.png"), 13, 13)
            hover_background Frame(ar_ui("badge_hover.png"), 13, 13)
            xpadding 16
            ypadding 8

    if ar_look_open:
        $ _all = ar_look_all()
        $ _cnt = _all.get(u"_cnt", {})
        $ _cc_cnt = _cnt.get(ar_look_cat, (0, 0))
        $ _own_lbl = ar_t(u"已拥有 (%d)", u"Owned (%d)") % (_cc_cnt[0],)
        $ _lock_lbl = ar_t(u"未获得 (%d)", u"Locked (%d)") % (_cc_cnt[1],)
        $ _want_lock = (ar_look_tab == u"locked")
        $ _tab_key = (u"locked" if _want_lock else u"own")
        $ _groups = _all.get((ar_look_cat, _tab_key), [])
        $ _is_acs = not (ar_look_cat in (u"clothes", u"hair"))
        add Solid(AR_C_DIM)
        frame:
            style_prefix "ar"
            background Frame(ar_ui("panel.png"), 13, 13)
            xsize 760
            xalign 0.5
            yalign 0.5
            xpadding 22
            ypadding 16
            vbox:
                spacing 8
                fixed:
                    xsize 716
                    ysize 34
                    text ar_t(u"打扮", u"Look") size 22 color AR_C_PINK bold True xalign 0.0 yalign 0.5
                    textbutton u"×" action Function(ar_look_close, True) xalign 1.0 yalign 0.5 xpadding 9 ypadding 3 text_size 19 text_color AR_C_MUTE background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D
                # 一级：按部位分类（两行）
                for _catrow in (AR_LOOK_CATS[:7], AR_LOOK_CATS[7:]):
                    hbox:
                        spacing 6
                        for _cc in _catrow:
                            textbutton ar_t(_cc[1], _cc[2]):
                                action Function(ar_look_set_cat, _cc[0])
                                text_size 13
                                text_color (AR_C_ON_ACCENT if ar_look_cat == _cc[0] else AR_C_PINK_D)
                                background (Frame(ar_ui("tab_on.png"), 13, 13) if ar_look_cat == _cc[0] else Frame(ar_ui("ghost.png"), 13, 13))
                                hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D
                                xpadding 11
                                ypadding 3
                # 二级：已拥有 / 未获得
                hbox:
                    spacing 8
                    textbutton _own_lbl:
                        action Function(ar_look_set_tab, u"own")
                        text_size 13
                        text_color (AR_C_ON_ACCENT if not _want_lock else AR_C_PINK_D)
                        background (Frame(ar_ui("tab_on.png"), 13, 13) if not _want_lock else Frame(ar_ui("ghost.png"), 13, 13))
                        hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D
                        xpadding 16
                        ypadding 3
                    textbutton _lock_lbl:
                        action Function(ar_look_set_tab, u"locked")
                        text_size 13
                        text_color (AR_C_ON_ACCENT if _want_lock else AR_C_PINK_D)
                        background (Frame(ar_ui("tab_on.png"), 13, 13) if _want_lock else Frame(ar_ui("ghost.png"), 13, 13))
                        hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D
                        xpadding 16
                        ypadding 3
                    if _is_acs:
                        text ar_t(u"同一部位只能戴一件，再点一下摘下", u"one per slot, click again to remove") size 11 color AR_C_MUTE yalign 0.5
                frame:
                    background Solid(AR_C_LINE)
                    xsize 716
                    ysize 1
                # 三级：物品
                viewport:
                    xsize 716
                    ysize 396
                    mousewheel True
                    draggable True
                    vbox:
                        spacing 6
                        if _want_lock:
                            text ar_t(u"这些还没有获得，点一下可以看获取方式。", u"Not unlocked yet - click to see how to get it.") size 11 color AR_C_MUTE
                        if not _groups:
                            text ar_t(u"这一栏是空的。", u"Nothing here.") size 12 color AR_C_MUTE
                        for _g in _groups:
                            if _g[0]:
                                text _g[0] size 12 color AR_C_INK
                            for _row in _g[1]:
                                hbox:
                                    spacing 6
                                    for _it in _row:
                                        use ar_look_card(_it[0], _it[1], _it[2], _it[3], _it[4], ar_look_cat, _is_acs)
                hbox:
                    spacing 12
                    textbutton ar_t(u"应用", u"Apply") action Function(ar_look_apply) text_size 14 text_color AR_C_ON_ACCENT background Frame(ar_ui("tab_on.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 20 ypadding 5
                    textbutton ar_t(u"还原", u"Discard") action Function(ar_look_close, True) text_size 14 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 20 ypadding 5
                    text ar_t(u"点一下先试穿，「应用」才会记下来。", u"Click to preview - Apply keeps it.") size 11 color AR_C_MUTE yalign 0.5


# ============================================================ 「她记得什么」面板
# 记忆一直是黑盒：玩家看不到她到底存了什么，也就没法纠正记错的东西。
# 这里只是把本地那个 json 摊开给人看，删一条就真删一条。
screen ariadne_memory():
    zorder 122

    if ar_mem_open:
        $ _mi = ar_mem_load()
        $ _msum = ar_mem_summary()
        add Solid(AR_C_DIM)
        frame:
            style_prefix "ar"
            background Frame(ar_ui("panel.png"), 13, 13)
            xsize 760
            xalign 0.5
            yalign 0.5
            xpadding 22
            ypadding 16
            vbox:
                spacing 8
                fixed:
                    xsize 716
                    ysize 34
                    text ar_t(u"她记得什么", u"What she remembers") size 22 color AR_C_PINK bold True xalign 0.0 yalign 0.5
                    textbutton u"×" action SetVariable("ar_mem_open", False) xalign 1.0 yalign 0.5 xpadding 9 ypadding 3 text_size 19 text_color AR_C_MUTE background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D

                text ar_t(u"这些就是下次开游戏她还会记得的东西。记错了就点 × 删掉那一条。", u"This is what she'll still remember next launch. If one is wrong, hit the × to drop it.") size 11 color AR_C_MUTE

                frame:
                    background Frame(ar_ui("card.png"), 13, 13)
                    xsize 716
                    xpadding 14
                    ypadding 10
                    vbox:
                        spacing 3
                        text ar_t(u"前情摘要 · %d 字" % (len(_msum),), u"Earlier summary · %d chars" % (len(_msum),)) size 12 color AR_C_MUTE
                        if _msum:
                            text ar_clean(_msum) size 13 color AR_C_INK xmaximum 688
                        else:
                            text ar_t(u"还没压缩过，暂时没有摘要。", u"Nothing compressed yet, so no summary.") size 13 color AR_C_MUTE

                viewport:
                    xsize 716
                    ysize 296
                    mousewheel True
                    draggable True
                    vbox:
                        spacing 4
                        if not _mi:
                            text ar_t(u"还没有记住任何对话。", u"Nothing remembered yet.") size 13 color AR_C_MUTE
                        for _i in range(len(_mi) - 1, -1, -1):
                            $ _t, _who, _body = ar_mem_row(_mi[_i])
                            frame:
                                background Frame(ar_ui("card.png"), 13, 13)
                                xsize 700
                                xpadding 12
                                ypadding 7
                                hbox:
                                    spacing 8
                                    text _t size 11 color AR_C_MUTE
                                    text _who size 12 color (AR_C_PINK_D if _mi[_i].get("src") == "ai" else AR_C_INK) bold True
                                    text _body size 13 color AR_C_INK xmaximum 556
                                    textbutton u"×" action Function(ar_mem_del, _i) xpadding 7 ypadding 1 text_size 15 text_color AR_C_MUTE background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D

                hbox:
                    spacing 12
                    textbutton ar_t(u"压缩较早的", u"Compress older") action Function(ar_mem_compress, True) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 3
                    textbutton ar_t(u"清空全部", u"Clear all") action Function(ar_mem_clear) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 3
                    textbutton ar_t(u"导出成 md", u"Export .md") action Function(ar_export_chat) text_size 13 text_color AR_C_PINK_D background Frame(ar_ui("ghost.png"), 13, 13) hover_background Frame(ar_ui("ghost_hover.png"), 13, 13) text_hover_color AR_C_PINK_D xpadding 10 ypadding 3
                    if ar_export_msg.get("msg"):
                        text ar_export_msg.get("msg") size 11 color AR_C_MUTE yalign 0.5 xmaximum 420
                    if ar_mem_cmp.get("msg"):
                        text ar_mem_cmp.get("msg") size 11 color AR_C_MUTE yalign 0.5
                    text ar_t(u"共 %d 条" % (len(_mi),), u"%d lines total" % (len(_mi),)) size 11 color AR_C_MUTE yalign 0.5












# ============================================================ 启动套用上次选的外观
init 100 python:
    try:
        ar_theme_apply(ar_cfg().get(u"theme") or u"ddlc")
    except Exception:
        pass