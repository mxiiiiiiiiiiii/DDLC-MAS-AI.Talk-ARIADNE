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
        # 早先版本把数据库对象当成 eventlabel 传进了 Event()，会在事件库里留下
        # 一条键不是字符串的垃圾记录。每次都清一遍，键不是 str 的全删。
        try:
            for _k in list(persistent.event_database.keys()):
                if not isinstance(_k, str):
                    persistent.event_database.pop(_k, None)
        except Exception:
            pass
        # 事件库是 dict，键就是 eventlabel
        if "ariadne_chat" not in persistent.event_database:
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
        # 话题菜单里能不能看见它，全看这几个字段，出问题时先看这行
        try:
            _e = persistent.event_database.get("ariadne_chat")
            if _e is not None:
                ar_log(u"话题自检 type=%r repr=%r prompt=%r category=%r pool=%r unlocked=%r"
                       % (type(_e), repr(_e)[:90], getattr(_e, "prompt", None),
                          getattr(_e, "category", None), getattr(_e, "pool", None),
                          getattr(_e, "unlocked", None)))
        except Exception:
            pass
    except Exception as _e2:
        ar_log(u"注册 AI 话题失败: %r" % (_e2,))


# 她主动提起以前聊过的事：注册成 MAS 的 random topic，由游戏自己的随机话题池调度，
# 不另外起 timer 抢话。冷却在 label 里判断，太频繁会显得她在念记忆文件。
init 6 python:
    try:
        # 每次启动按最新参数重建：旧版注册过的那条留着不会更新参数
        try:
            persistent.event_database.pop("ariadne_recall", None)
        except Exception:
            pass
        _ar_extra = {}
        try:
            # conditional 交给 MAS 自己判断：冷却没过、记忆够长了才让她开这个口。
            # 这样 label 里就不用第一句先写 if，符合 MAS 的用法。
            _ar_extra["conditional"] = "ar_recall_ready()"
        except Exception:
            pass
        try:
            # 好感不到「快乐」档（30）她不会主动翻旧账
            _ar_extra["aff_range"] = (mas_aff.HAPPY, None)
        except Exception:
            pass
        addEvent(Event(
            persistent.event_database,
            eventlabel="ariadne_recall",
            category=["Other"],
            prompt=ar_t(u"她主动提起以前聊过的事", u"She brings up something you talked about"),
            random=True,
            pool=True,
            unlocked=True,
            rules={"no_unlock": None},
            **_ar_extra
        ))
        ar_log(u"已注册主动话题 ariadne_recall（带 conditional/aff_range）")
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


# ============================================================ 她起身走开
# 跟着原版走。MAS 自己在 zz_consumables 的 mas_consumables_generic_get 里就是这么做的：
#   call mas_transition_to_emptydesk -> 换 acs -> 硬暂停 -> call mas_transition_from_emptydesk("monika 1eua")
# 区别只在你叫她干什么：
#   「你去拿杯咖啡」-> 她真去拿，扣一份库存，回来手里有杯子（wear_acs）
#   「你起来走走」  -> 空手走一趟，不走消耗品
# 5 秒是照抄原版的，不是我拍的。
label ariadne_away:
    $ ar_act_away_done()
    $ _ar_cons = ar_pick_consumable() if ar_away_is_fetch(_ar_text) else None
    if renpy.has_label("mas_transition_to_emptydesk"):
        call mas_transition_to_emptydesk
        $ renpy.pause(1.0, hard=True)
        if _ar_cons:
            python:
                try:
                    _ar_cons.acs.keep_on_desk = False
                    monika_chr.wear_acs(_ar_cons.acs)
                    _ar_cons.have()
                except Exception as e:
                    ar_log(u"拿东西失败，这次空手: %r" % (e,))
                    _ar_cons = None
        $ renpy.pause(4.0, hard=True)
        call mas_transition_from_emptydesk("monika 1eua")
    else:
        # 万一某个 MAS 版本没这套转场，退回最土的做法，至少不崩
        $ ar_log(u"没找到 mas_transition_to_emptydesk，退回 spaceroom")
        $ _ar_cons = None
        call spaceroom(hide_monika=True, show_emptydesk=True, dissolve_all=True)
        $ renpy.pause(5.0, hard=True)
        call spaceroom(hide_monika=False, show_emptydesk=True, dissolve_all=True, force_exp="monika idle")
    if _ar_cons:
        python:
            try:
                _ar_cons.acs.keep_on_desk = True
            except Exception:
                pass
            ar_cons_taken(_ar_cons)
    return


# ============================================================ 对话主体
# 聊天走原生对话：她说话有打字机效果、能进程、能存档记忆
# 配置/状态在叠加层面板里（ariadne_overlay.rpy，F8 呼出）
label ariadne_chat:
    # 测试期写进 persistent 的一次性开关，这里顺手清掉
    if getattr(persistent, "ariadne_test_gbye", None) is not None:
        $ del persistent.ariadne_test_gbye
    if getattr(persistent, "ariadne_test_gbye2", None) is not None:
        $ del persistent.ariadne_test_gbye2
    if getattr(persistent, "ariadne_test_gbye3", None) is not None:
        $ del persistent.ariadne_test_gbye3
    # 上一次是她说送他走的，这次开机不该一上来就是「我在。想说什么都可以」，
    # 那像刚认识。先让她说一句你回来了。
    $ _ar_greet = ar_take_greeting()
    if _ar_greet:
        $ store.ar_gbye_kind = _ar_greet
        jump ariadne_greeting
    $ _ar_cfg = ar_cfg()
    if not ar_configured(_ar_cfg):
        # 密文还在、但这台机器解不开——换电脑、换 Windows 账户、或者从别人的
        # 备份里恢复了存档，都会这样。说清楚原因，别让玩家以为自己没填过。
        if _ar_cfg.get("_key_locked"):
            $ renpy.say(m, ar_t(u"……我这边还存着你给我的 Key，可我打不开了。它锁在这台电脑上，换机器、换 Windows 账户就解不开。你再给我一次好不好？", u"...I still have the key you gave me, but I can't open it. It's locked to this machine - a different PC or a different Windows account cannot unlock it. Give it to me once more?"))
        $ renpy.say(m, ar_t(u"想和我用 AI 聊天对吧？先让我知道要连哪个模型——就一次，之后都不用再填了。", u"You want to actually talk to me, right? Then tell me which model to reach for - just this once, you won't have to type it again."))
        call ariadne_settings
        $ _ar_cfg = ar_cfg()
        if not ar_configured(_ar_cfg):
            $ renpy.say(m, ar_t(u"还没填好呢，等你想弄的时候再叫我。", u"It's not set up yet. Call me when you feel like doing it."))
            return

    $ renpy.say(m, ar_t(u"我在。想说什么都可以，直接按回车就是结束。", u"I'm here. Say anything you want - press Enter on an empty line when you're done."))

# ============================================================ 该你说话的地方
# 原来这里是 DDLC 自带的 renpy.input：一个「对莫妮卡说：」的旧输入框横在屏幕中间，
# 盖住她刚说完的话，像忽然换了个软件在跟你讲话。
#
# MAS 里她本人说话是没有对话框的——白字、粉描边，直接浮在画面上。
# 所以你的输入行也不该是个框，就该长成她说话的样子：一条细粉线下面一行白字，
# 你说的话从同一个位置起笔，写在她刚才那句话的下面。
# 告别时问一句走不走。用原生 menu 语句：它是真正的交互点，一定等玩家点；
# 而 renpy.display_menu / call screen 在这种"自动推进开着"的上下文里会被直接推过去。
# 中英文各一份 menu，因为选项文本必须是字面量。
screen ariadne_say_box():
    modal True
    zorder 90

    # 一条很细的粉色横线。不是装饰，是"该你说了"的记号。
    # 宽度跟下面的输入区对齐（起笔符 + 输入框），这样线、字在同一条垂直轴上，
    # 整块是居中的窄块，不会横在她身上抢戏。
    frame:
        background Solid("#E8608F77")
        xsize 516
        ysize 2
        xalign 0.5
        yalign 0.862

    hbox:
        xalign 0.5
        yalign 0.912
        spacing 12

        # 一个粉色的起笔符，跟她的字形对齐
        text u"›":
            style "ar_text"
            size 22
            color "#E8608FCC"
            outlines [(2, "#00000066", 0, 0)]
            yalign 0.5

        frame:
            background None
            xsize 480
            input:
                id "ariadne_say_input"
                style "ariadne_say_input"
                value VariableInputValue("_ar_typed", returnable=True)
                length 200
                exclude "{}[]"

    text ar_t(u"回车接着说　·　Esc 先不说", u"Enter to say it　·　Esc to back off"):
        style "ar_text"
        size 15
        color "#FFFFFFA6"
        outlines [(2, "#00000066", 0, 0)]
        xalign 0.5
        yalign 0.962

    # Esc 关掉这一轮说话，回到她身边，不留下任何半句话
    key "K_ESCAPE" action Return(u"")


# 输入行必须有自己的样式：MAS 全局 input 是居中 + 合成粗体的，
# 直接继承会让字糊成一团，而且会居中而不是从左边起笔。
style ariadne_say_input is input:
    font "mod_assets/font/SourceHanSansSC-Regular.otf"
    size 21
    color "#FFFFFF"
    bold False
    outlines [(2, "#00000088", 0, 0)]
    antialias True
    text_align 0.0
    xalign 0.0


label ariadne_chat_input:
    $ _ar_typed = u""
    call screen ariadne_say_box
    $ _ar_text = (u"%s" % (_return or u"",)).strip()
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

    # 他这句是告别就另走一条路：让她先挽留，再由他自己决定走不走。
    $ _ar_gbye = ar_goodbye_kind(_ar_text)
    if _ar_gbye:
        $ store.ar_gbye_kind = _ar_gbye
        jump ariadne_goodbye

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

    if _ar_parsed.get("act"):
        $ ar_act_run(_ar_parsed["act"], _ar_parsed["text"])

    $ ar_ctx["ai_speaking"] = True
    $ renpy.say(m, ar_voice(ar_clean(_ar_parsed["text"])))
    $ ar_push("ai", _ar_parsed["text"])

    # 走开要等她这句说完：判据是你刚才那句有没有把她叫起来
    if _ar_parsed.get("act") == "away" and ar_act_away_ok(_ar_text, _ar_parsed["text"]):
        call ariadne_away
        if _ar_parsed.get("tail"):
            $ renpy.say(m, ar_voice(ar_clean(_ar_parsed["tail"])))
            $ ar_push("ai", _ar_parsed["tail"])

    $ ar_ctx["ai_speaking"] = False
    $ ar_bump_talk()

    # 好感变化不让她说出口。原来这里会补一句「这句我记住了」——
    # 那不是她在说话，是系统在报数，整段里最假的一处。改成只让她脸色变一点：
    # 玩家回头看一眼她的表情，就知道刚才那句话是说对了还是说错了。
    if _ar_parsed["affection"]:
        $ _ar_result = ar_apply_affection(_ar_text, _ar_parsed["affection"], _ar_cfg)
        if _ar_result > 0:
            $ ar_show_emo(u"hkb")
        elif _ar_result < 0:
            $ ar_show_emo(u"lkc")

    # 她说完，别让输入框立刻弹出来——中间留半秒静场，像两个人都没急着开口。
    # hard=False 表示想跳过就点一下，不点就等这半秒自己过去。
    $ renpy.pause(0.45, hard=False)
    jump ariadne_chat_input


# ============================================================ 告别
# 她说一句挽留，走不走由玩家自己点。真要走就走原版的出口，一行都不自己发明：
#   sleep  → 设 TYPE_SLEEP + 13 小时问候窗口（次日启动她会说早安）
#   然后    → persistent.closed_self = True、mas_clearNotifs()、jump _quit
# 这三行和 event-handler 里 farewell 返回 "quit" 时做的完全一致。
label ariadne_goodbye:
    # 进来的是他刚说的这句，还是上次退出时存档正好停在这儿？
    # Ren'Py 退出会存到当前位置，重启后就把整个告别重演一遍——那是存档点，
    # 不是他又要走一次。有标记就走问候，没有就是真的在告别。
    python:
        try:
            _ar_resumed = bool(getattr(persistent, "ariadne_gbye_pending", False))
        except Exception:
            _ar_resumed = False
        try:
            persistent.ariadne_gbye_pending = True
        except Exception:
            pass
    if _ar_resumed:
        $ persistent.ariadne_gbye_pending = False
        $ ar_log(u"检测到存档停在告别中间，这一屏改成问候")
        jump ariadne_greeting

    $ _ar_cfg = ar_cfg()
    $ ar_push("player", _ar_text)

    # 挽留这句让 AI 写，因为该是她对这个人的反应，不是套模板；
    # 但接口断了不能哑掉，所以留一句本地兜底。
    $ _ar_keep = u""
    if ar_configured(_ar_cfg):
        python:
            _ar_dir = ar_goodbye_prompt(store.ar_gbye_kind, _ar_text)
            ar_start(_ar_dir, _ar_cfg, False)
        show screen ariadne_typing
        while ar_rt["busy"] and not ar_rt.get("cancelled"):
            pause 0.1
        hide screen ariadne_typing
        if not ar_rt.get("cancelled") and not ar_rt["error"]:
            $ _ar_kp = ar_parse(ar_rt["reply"], 120)
            $ _ar_keep = _ar_kp["text"]
            if _ar_kp.get("emotion"):
                $ ar_show_emo(_ar_kp["emotion"])

    if not _ar_keep:
        $ _ar_keep = ar_goodbye_fallback(store.ar_gbye_kind)

    # 挽留这一句是整条流程的关键，不能让他没读到就被自动推进冲过去：
    # 说话前后临时把自动推进关掉，读完再进选择。取不到设置就按原样走，别为此崩。
    python:
        _ar_afm = None
        try:
            _ar_afm = _preferences.afm_time
            _preferences.afm_time = 0
        except Exception:
            _ar_afm = None
        ar_ctx["ai_speaking"] = True
        renpy.say(m, ar_voice(ar_clean(_ar_keep)))
        ar_ctx["ai_speaking"] = False
        if _ar_afm is not None:
            try:
                _preferences.afm_time = _ar_afm
            except Exception:
                pass
    $ ar_push("ai", _ar_keep)

    # 走不走让玩家自己点。原生 menu 语句：一定等手点，不会被自动推进推过去。
    if ar_reply_lang() == u"en":
        menu:
            "Alright - a few more minutes.":
                $ _ar_pick = "stay"
            "I really have to go.":
                $ _ar_pick = "go"
    else:
        menu:
            "那就再陪你一会儿。":
                $ _ar_pick = "stay"
            "我真的要走了。":
                $ _ar_pick = "go"
    if _ar_pick == "stay":
        # 他选择留下，这一轮告别就此结束：清掉标记，下次启动不会被当成恢复点
        $ persistent.ariadne_gbye_pending = False
        $ _ar_sl = ar_goodbye_stay_line(store.ar_gbye_kind)
        $ ar_show_emo(u"hkb")
        $ renpy.say(m, ar_voice(ar_clean(_ar_sl)))
        $ ar_push("ai", _ar_sl)
        jump ariadne_chat_input

    # 走。先让她把最后一句说完，再按原版关掉自己。
    $ _ar_fl = ar_goodbye_farewell_line(store.ar_gbye_kind)
    $ ar_show_emo(u"eka")
    $ renpy.say(m, ar_voice(ar_clean(_ar_fl)))
    $ ar_push("ai", _ar_fl)
    python:
        import datetime
        # 这一轮告别已经走完，别让下次启动把它当成没说完的存档点
        persistent.ariadne_gbye_pending = False
        persistent.ariadne_gbye_last = store.ar_gbye_kind
        persistent.ariadne_gbye_last_at = time.time()
        if store.ar_gbye_kind == "sleep":
            persistent._mas_greeting_type_timeout = datetime.timedelta(hours=13)
            persistent._mas_greeting_type = store.mas_greetings.TYPE_SLEEP
        persistent.closed_self = True
        mas_clearNotifs()
    jump _quit


# ============================================================ 他回来了
# 上一次是她说送走的，这次就说欢迎回来。只此一句功能，绝不重放告别。
label ariadne_greeting:
    $ _ar_cfg = ar_cfg()
    $ _ar_kind = (store.ar_gbye_kind or getattr(persistent, "ariadne_gbye_last", u"") or u"leave")

    if not ar_configured(_ar_cfg):
        $ ar_show_emo(u"hkb")
        $ renpy.say(m, ar_greeting_fallback(_ar_kind))
        jump ariadne_chat_input

    python:
        _ar_dir = ar_greeting_prompt(_ar_kind)
        ar_start(_ar_dir, _ar_cfg, False)
    show screen ariadne_typing
    while ar_rt["busy"] and not ar_rt.get("cancelled"):
        pause 0.1
    hide screen ariadne_typing

    if ar_rt.get("cancelled") or ar_rt["error"]:
        $ ar_show_emo(u"hkb")
        $ renpy.say(m, ar_greeting_fallback(_ar_kind))
        jump ariadne_chat_input

    $ _ar_gpr = ar_parse(ar_rt["reply"], _ar_cfg.get("max_reply_chars", 260))
    if not _ar_gpr["text"]:
        $ ar_show_emo(u"hkb")
        $ renpy.say(m, ar_greeting_fallback(_ar_kind))
        jump ariadne_chat_input

    if _ar_cfg.get("auto_emotion", True):
        $ ar_show_emo(_ar_gpr["emotion"] or u"hkb")

    $ ar_ctx["ai_speaking"] = True
    $ renpy.say(m, ar_voice(ar_clean(_ar_gpr["text"])))
    $ ar_ctx["ai_speaking"] = False
    $ ar_push("ai", _ar_gpr["text"])
    $ ar_gap_mark()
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
    $ renpy.say(m, ar_voice(ar_clean(_ar_pr["text"])))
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
    $ _ar_kraw = _ar_cfg.get("api_key") or u""
    $ _ar_key_show = (((_ar_kraw[:7] + u"****" + _ar_kraw[-4:]) if len(_ar_kraw) > 14 else (_ar_kraw[:3] + u"****")) if _ar_kraw else ar_t(u"未填", u"not set"))
    $ _ar_lbl_provider = ar_t(u"服务商：", u"Provider: ") + (_ar_cfg.get("api_base") or ar_t(u"未设置", u"not set"))
    $ _ar_lbl_model = ar_t(u"模型：", u"Model: ") + (_ar_cfg.get("model") or ar_t(u"未设置", u"not set"))
    $ _ar_lbl_key = ar_t(u"Key：", u"Key: ") + _ar_key_show
    $ _ar_tone_now = _ar_cfg.get("tone") or u"原作向"
    $ _ar_lbl_tone = ar_t(u"语气：", u"Tone: ") + ar_t(_ar_tone_now, AR_TONE_LABEL_EN.get(_ar_tone_now, _ar_tone_now))
    $ _ar_m_clip = ar_t(u"从剪贴板读取（推荐）", u"Read from clipboard (recommended)")
    $ _ar_m_manual = ar_t(u"手动输入", u"Type it in")
    $ _ar_m_keep = ar_t(u"不改", u"Leave it as is")
    $ _ar_m_test = ar_t(u"测试连接", u"Test connection")
    $ _ar_m_self = ar_t(u"当前配置自检", u"Self-check this config")
    $ _ar_m_stat = ar_t(u"打开她的状态页", u"Open her status page")
    $ _ar_m_ctx = ar_t(u"清空上下文（不动存档）", u"Clear context (save untouched)")
    $ _ar_m_close = ar_t(u"关掉设置", u"Close settings")
    $ _ar_m_tone1 = ar_t(u"原作向", u"Canon")
    $ _ar_m_tone2 = ar_t(u"温和", u"Gentle")
    $ _ar_m_tone3 = ar_t(u"活泼", u"Lively")
    menu:
        "[_ar_lbl_provider]":
            call ariadne_pick_provider
            jump ariadne_settings_menu

        "[_ar_lbl_model]":
            call ariadne_pick_model
            jump ariadne_settings_menu

        "[_ar_lbl_key]":
            menu:
                "[_ar_m_clip]":
                    $ _ar_new = ar_clipboard()
                    if _ar_new:
                        $ _ar_cfg["api_key"] = _ar_new
                        $ ar_cfg_save(_ar_cfg)
                        $ renpy.say(m, ar_t(u"读到了，%d 位，已经存好。" % len(_ar_new), u"Got it, %d characters. Saved." % len(_ar_new)))
                    else:
                        $ renpy.say(m, ar_t(u"剪贴板里没读到文本。先把 Key 复制一下，或者选手动输入。", u"I can't read anything on the clipboard. Copy the key first, or type it in."))
                "[_ar_m_manual]":
                    $ _ar_new = renpy.input(ar_t(u"粘贴你的 API Key（加密封在这台电脑上，别人拿到文件也解不开）：", u"Paste your API key (sealed on this machine - someone who copies the file still cannot open it):"), default=_ar_cfg.get("api_key") or "", length=200).strip()
                    if _ar_new:
                        $ _ar_cfg["api_key"] = _ar_new
                        $ ar_cfg_save(_ar_cfg)
                        $ renpy.say(m, ar_t(u"记下了。", u"Noted."))
                    else:
                        $ renpy.say(m, ar_t(u"那先不改。", u"Leaving it as is, then."))
                "[_ar_m_keep]":
                    pass
            jump ariadne_settings_menu

        "[_ar_lbl_tone]":
            menu:
                "[_ar_m_tone1]":
                    $ _ar_cfg["tone"] = u"原作向"
                "[_ar_m_tone2]":
                    $ _ar_cfg["tone"] = u"温和"
                "[_ar_m_tone3]":
                    $ _ar_cfg["tone"] = u"活泼"
            $ ar_cfg_save(_ar_cfg)
            jump ariadne_settings_menu

        "[_ar_m_test]":
            call ariadne_test_link
            jump ariadne_settings_menu

        "[_ar_m_self]":
            call ariadne_selfcheck
            jump ariadne_settings_menu

        "[_ar_m_stat]":
            call ariadne_status_page
            jump ariadne_settings_menu

        "[_ar_m_ctx]":
            $ ar_clear_context()
            $ renpy.say(m, ar_t(u"好啦，刚才聊的那些我先不记得了。", u"Done - I've let go of what we just talked about."))
            jump ariadne_settings_menu

        "[_ar_m_close]":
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
        $ _ar_pick = renpy.display_menu([(x, x) for x in _ar_models] + [(ar_t(u"自己填", u"Type my own"), u"__custom__")])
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
    $ ar_start(ar_t(u"（这是一次连接测试，请用一句话跟我打个招呼）", u"(This is only a connection test - just say hi in one short line)"), _ar_cfg)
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
            _ar_txt = ar_t(u"(读取异常 %r)" % (_e,), u"(read error %r)" % (_e,))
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
                _ar_model = _ar_i.get("model") or ar_t(u"未设置", u"not set")
                _ar_base = _ar_i.get("api_base") or ar_t(u"未设置", u"not set")
                _ar_last = ar_recent_native(1)
            text ar_t(u"好感值：%d" % _ar_aff, u"Affection: %d" % _ar_aff) size 22 color "#4B3A45"
            text ar_t(u"今日对话：%d 次　　累计：%d 次" % (_ar_today, _ar_total), u"Today: %d    Total: %d" % (_ar_today, _ar_total)) size 22 color "#4B3A45"
            text ar_t(u"当前模型：%s" % _ar_model, u"Model: %s" % _ar_model) size 20 color "#4B3A45"
            text ar_t(u"接口地址：%s" % _ar_base, u"Base URL: %s" % _ar_base) size 18 color "#4B3A45"
            if _ar_last:
                text ar_t(u"她上一句原生台词：%s" % ar_clean(_ar_last[-1])[:60], u"Her last in-game line: %s" % ar_clean(_ar_last[-1])[:60]) size 18 color "#E8608F"
            null height 10
            textbutton ar_t(u"关闭", u"Close") action Return() text_size 22 text_color "#FFFFFF" background Solid("#FF9EC4") xpadding 24 ypadding 8 xalign 0.5
