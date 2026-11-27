"""Shim untuk kompatibilitas lama — pakai services.cs_ai.answer_question."""


def ask_gemini(env, question, history=None, partner=None, chat_id=None):
    from .cs_ai import answer_question
    return answer_question(env, question, history=history, partner=partner, chat_id=chat_id)
