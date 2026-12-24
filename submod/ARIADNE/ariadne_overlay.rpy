# ARIADNE · 设置叠加层（面板）
# 说明：聊天走原生对话（见 ariadne_ui.rpy 的 ariadne_chat），不进这里。
# 这个面板只负责「配置 + 状态」，按 F8 或点右下角角标呼出，盖在游戏画面上直接点，
# 不用再一层层走「服务商 → 模型 → Key → 语气」的问答菜单。

init -18 python:
    ar_open = False
    ar_ptab = u"conn"
    ar_f_base = u""
    ar_f_model = u""
    ar_f_fb = u""
    ar_f_key = u""
    ar_f_city = u""
    ar_test_msg = u""
    ar_edit = None

    def ar_panel_load():
        """打开面板时把配置读进三个输入框变量"""
        global ar_edit, ar_f_base, ar_f_model, ar_f_fb, ar_f_key, ar_f_city, ar_test_msg
        ar_edit = ar_cfg()
        ar_f_base = ar_edit.get("api_base") or u""
        ar_f_model = ar_edit.get("model") or u""
        ar_f_fb = ar_edit.get("fallback_model") or u""
        ar_f_key = ar_edit.get("api_key") or u""
        ar_f_city = ar_edit.get("weather_city") or u""
        ar_test_msg = u""
        ar_log(u"面板打开: key_len=%d base=%s model=%s" % (len(ar_f_key), ar_f_base, ar_f_model))

    def ar_panel_toggle():
        global ar_open
        ar_open = not ar_open
        if ar_open:
            ar_panel_load()
        renpy.restart_interaction()

    def ar_panel_open():
        global ar_open
        if not ar_open:
            ar_panel_load()
        ar_open = True
        renpy.restart_interaction()
        if not ar_bal.get("text"):
            ar_balance_refresh()
        # 已保存城市的话，顺手补一次天气（30 分钟内不会重复请求）
        ar_weather_fetch()

    def ar_p_apply():
        """把三个输入框写回配置文件"""
        if ar_edit is None:
            ar_panel_load()
        ar_edit["api_base"] = (ar_f_base or u"").strip().rstrip(u"/")
        ar_edit["model"] = (ar_f_model or u"").strip()
        ar_edit["fallback_model"] = (ar_f_fb or u"").strip()
        ar_edit["api_key"] = (ar_f_key or u"").strip()
        ok = ar_cfg_save(ar_edit)
        global ar_test_msg
        ar_test_msg = ar_t(u"已保存。", u"Saved.") if ok else ar_t(u"保存失败，看 ariadne_log.txt。", u"Save failed - see ariadne_log.txt.")
        ar_log(u"面板保存: base=%s model=%s key_len=%d ok=%r" % (ar_edit["api_base"], ar_edit["model"], len(ar_edit["api_key"]), ok))
        renpy.restart_interaction()

    def ar_p_pick_provider(base, model):
        """点服务商：立刻填进去并生效"""
        global ar_f_base, ar_f_model, ar_test_msg
        ar_f_base = base
        if model:
            ar_f_model = model
        ar_p_apply()

    def ar_p_pick_fallback(model):
        global ar_f_fb, ar_test_msg
        ar_f_fb = u"" if ar_f_fb == model else model
        ar_p_apply()

    def ar_p_pick_model(model):
        global ar_f_model, ar_test_msg
        ar_f_model = model
        ar_p_apply()

    def ar_p_paste_key():
        global ar_f_key, ar_test_msg
        t = ar_clipboard()
        if t:
            ar_f_key = t
            ar_p_apply()
        else:
            ar_test_msg = ar_t(u"剪贴板里没读到文本，先复制 Key。", u"Nothing readable on the clipboard - copy the key first.")
            renpy.restart_interaction()

    def ar_p_set(key, value):
        """改一个非文本项（语气 / 开关）并立刻存"""
        if ar_edit is None:
            ar_panel_load()
        ar_edit[key] = value
        ar_cfg_save(ar_edit)
        if key == u"language":
            ar_sync_topic_lang()
            # 这些提示是生成时就定死的中文字符串，切语言后清掉，免得中英混着显示
            try:
                ar_mem_cmp["msg"] = u""
                ar_weather["msg"] = u""
                ar_models["msg"] = u""
            except Exception:
                pass
        ar_log(u"面板设置 %s = %r" % (key, value))
        renpy.restart_interaction()

    def ar_p_set_theme(name):
        """切外观：存进配置，再立刻套用（换素材 + 换色）"""
        ar_p_set(u"theme", name)
        ar_theme_apply(name)
        renpy.restart_interaction()

    def ar_p_weather_refresh():
        """存下城市并立刻去查一次真实天气"""
        global ar_test_msg
        city = (ar_f_city or u"").strip()
        ar_p_set(u"weather_city", city)
        if not city:
            ar_test_msg = ar_t(u"先填个城市名，比如 北京。", u"Type a city name first, e.g. Beijing.")
            renpy.restart_interaction()
            return
        if ar_weather_fetch(city, True):
            ar_test_msg = ar_t(u"正在查 %s 的天气……" % (city,), u"Looking up the weather in %s…" % (city,))
        else:
            ar_test_msg = ar_t(u"上一次查询还没回来。", u"The last lookup hasn't come back yet.")
        renpy.restart_interaction()

    ar_w_last_busy = [False]

    def ar_p_city_from_clipboard():
        """中文打不进去时，把城市名复制后可一键读进来"""
        global ar_f_city, ar_test_msg
        t = (ar_clipboard() or u"").strip()
        if t and len(t) <= 30:
            ar_f_city = t
            ar_p_weather_refresh()
        else:
            ar_test_msg = ar_t(u"剪贴板里没有可用的城市名。", u"No usable city name on the clipboard.")
            renpy.restart_interaction()

    def ar_weather_poll():
        """天气线程结束的那一刻刷新一次面板文字"""
        b = bool(ar_weather.get("busy"))
        if b != ar_w_last_busy[0]:
            ar_w_last_busy[0] = b
            if not b:
                renpy.restart_interaction()

    def ar_p_test():
        """在面板里测连接，结果显示在面板上，不打断她的对话"""
        global ar_test_msg
        if ar_rt.get("busy"):
            ar_test_msg = ar_t(u"上一条请求还在路上……", u"The last request is still in flight…")
            renpy.restart_interaction()
            return
        ar_p_apply()
        cfg = ar_cfg()
        if not ar_configured(cfg):
            ar_test_msg = ar_t(u"地址 / Key / 模型还有空着的。", u"Base URL / key / model - something is still empty.")
            renpy.restart_interaction()
            return
        ar_test_msg = ar_t(u"正在连……", u"Connecting…")
        ar_start(ar_t(u"（这是一次连接测试，请用一句话跟我打个招呼）", u"(This is only a connection test - just say hi in one short line)"), cfg)
        renpy.restart_interaction()

    def ar_p_poll():
        """面板计时器：把测试结果搬到面板文字上"""
        global ar_test_msg
        if not ar_test_msg or ar_test_msg != ar_t(u"正在连……", u"Connecting…"):
            return
        if ar_rt.get("busy"):
            return
        if ar_rt.get("error"):
            ar_test_msg = ar_clean(ar_rt.get("error"))[:300]
        else:
            p = ar_parse(ar_rt.get("reply"), 120)
            if p["emotion"]:
                try:
                    ar_show_emo(p["emotion"])
                except Exception:
                    pass
            ar_test_msg = ar_t(u"通了。她说：", u"It works. She says: ") + p["text"]
        renpy.restart_interaction()


init 11 python:
    if "ariadne_panel" not in config.overlay_screens:
        config.overlay_screens.append("ariadne_panel")
    if "ariadne_look" not in config.overlay_screens:
        config.overlay_screens.append("ariadne_look")
    if "ariadne_memory" not in config.overlay_screens:
        config.overlay_screens.append("ariadne_memory")

