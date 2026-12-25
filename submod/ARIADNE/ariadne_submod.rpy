# ARIADNE · 让 MAS 的「子模组」页认识本模组
# MAS 0.12 的 submod API 在 store.mas_submod_utils.Submod（不在 store 顶层）。
# 实测：位置参数顺序与直觉不同，用关键字参数最稳（name / author / version）。
# init 优先级必须在 zz_submods 之后，用 5。

init 5 python:
    try:
        ariadne_submod = store.mas_submod_utils.Submod(
            name="Ariadne",
            author="Muxi1111",
            version="1.2.8",
            coauthors=[],
            description=u"用你自己的 API（DeepSeek / OpenAI / Ollama 等）在 MAS 里和莫妮卡聊天：原生对话、表情联动、好感联动、本地记忆与上下文压缩。",
        )
        ar_log(u"已向 MAS 注册子模组 Ariadne v%s" % (ARIADNE_VERSION,))
        # 启动时就把素材库读一遍：JSON 坏了要在这时候炸出来，而不是等玩家说完话
        ar_bank_load()
        # 她住在这儿，先看看自己的家动了没有（只记文件名，不读内容）
        ar_watch_boot()
    except Exception as e:
        ar_log(u"子模组注册失败: %r" % (e,))


# 诊断要等 zz_consumables 注册完（同为 init 5 时按文件名 a 在 z 前面，拿到的会是空的）
init 900 python:
    # 启动时只留一行家底摘要，方便排查「她说要去拿咖啡但没东西可拿」。
    # 挑东西的实际动作放在 label ariadne_away 里，玩家真叫她时才跑。
    try:
        ar_dump_consumables()
    except Exception as e:
        ar_log(u"消耗品清单没打出来: %r" % (e,))
