# ARIADNE · 让 MAS 的「子模组」页认识本模组
# MAS 0.12 的 submod API 在 store.mas_submod_utils.Submod（不在 store 顶层）。
# 实测：位置参数顺序与直觉不同，用关键字参数最稳（name / author / version）。
# init 优先级必须在 zz_submods 之后，用 5。

init 5 python:
    try:
        ariadne_submod = store.mas_submod_utils.Submod(
            name="Ariadne",
            author="Muxi1111",
            version="1.0.3",
            coauthors=[],
            description=u"用你自己的 API（DeepSeek / OpenAI / Ollama 等）在 MAS 里和莫妮卡聊天：原生对话、表情联动、好感联动、本地记忆与上下文压缩。",
        )
        ar_log(u"已向 MAS 注册子模组 Ariadne v%s" % (ARIADNE_VERSION,))
    except Exception as e:
        ar_log(u"子模组注册失败: %r" % (e,))
