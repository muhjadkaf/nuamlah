"""Worker latar: jawab pesan di channel CS Namlah (AI) lewat otak CS (Ollama).

Dipanggil dari discuss.channel._message_post_after_hook — thread latar supaya
posting tidak memblokir. CS untuk internal user: hanya menjawab teks (tanpa
membuat/mengubah data Odoo; register_member/apply_role dimatikan).
"""
import logging
import threading

from odoo import api, SUPERUSER_ID
from odoo.tools import html2plaintext

_logger = logging.getLogger(__name__)
BOT_XMLID = 'namlah_discuss.partner_ai_cs_bot'
FALLBACK = 'Maaf, CS sedang bermasalah. Coba lagi sebentar atau hubungi Ratu Koloni.'


def spawn_ai_cs_worker(db_name, channel_id, message_id, question, author_partner_id):
    t = threading.Thread(
        target=_run,
        args=(db_name, channel_id, message_id, question, author_partner_id),
        name=f'namlah-cs-ai-{channel_id}-{message_id}',
        daemon=True,
    )
    t.start()
    return t


def _recent_history(env, channel, limit=8):
    rows = env['mail.message'].search(
        [('model', '=', 'discuss.channel'), ('res_id', '=', channel.id),
         ('message_type', '=', 'comment')],
        order='id desc', limit=limit,
    )
    bot = env.ref(BOT_XMLID, raise_if_not_found=False)
    bot_id = bot.id if bot else 0
    history = []
    for m in reversed(rows):
        text = html2plaintext(m.body or '').strip()
        if not text:
            continue
        role = 'assistant' if (m.author_id and m.author_id.id == bot_id) else 'user'
        history.append({'role': role, 'text': text[:1500]})
    return history


def _run(db_name, channel_id, message_id, question, author_partner_id):
    try:
        from odoo.modules.registry import Registry
        registry = Registry(db_name)
        with registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            channel = env['discuss.channel'].browse(channel_id).exists()
            if not channel:
                return
            bot = env.ref(BOT_XMLID, raise_if_not_found=False)
            if not bot:
                return
            author = env['res.partner'].browse(author_partner_id).exists() if author_partner_id else None
            history = _recent_history(env, channel)

            from odoo.addons.namlah_telegram.services.cs_ai import answer_question
            try:
                ok, answer = answer_question(
                    env, question, history=history, partner=author,
                    chat_id=None, allow_tools=False,
                )
            except Exception:
                _logger.warning('namlah_discuss: cs_ai error', exc_info=True)
                ok, answer = False, FALLBACK
            if not ok or not answer:
                answer = FALLBACK

            channel.with_context(
                mail_post_autofollow=False,
                mail_post_autofollow_author_skip=True,
            ).message_post(
                body=answer, message_type='comment',
                author_id=bot.id, parent_id=message_id,
            )
    except Exception:
        _logger.warning('namlah_discuss: AI CS worker gagal', exc_info=True)
