"""Kanal bawah/flag AI di Discuss — CS Namlah (AI)."""
import logging

from odoo import fields, models
from odoo.tools import html2plaintext

from ..services.ai_worker import spawn_ai_cs_worker

_logger = logging.getLogger(__name__)
BOT_XMLID = 'namlah_discuss.partner_ai_cs_bot'


class NamlahDiscussChannel(models.Model):
    _inherit = 'discuss.channel'

    x_namlah_is_ai_cs = fields.Boolean(
        string='CS Namlah (AI)',
        default=False,
        help='Channel khusus — setiap pesan dari anggota dijawab otomatis oleh CS Namlah (Ollama lokal via namlah_telegram.cs_ai).',
    )
    x_namlah_koloni_code = fields.Char(
        string='Koloni Code',
        index=True,
        help='Kosong = lintas koloni (semua semut). Terisi = hanya semut koloni itu (+ koloni beraliansi Approved) & admin sistem.',
    )

    def _message_post_after_hook(self, message):
        res = super()._message_post_after_hook(message)
        try:
            if not self.x_namlah_is_ai_cs:
                return res
            if (message.message_type or '') != 'comment':
                return res
            bot = self.env.ref(BOT_XMLID, raise_if_not_found=False)
            if not bot:
                _logger.warning('namlah_discuss: partner bot %s tidak ada', BOT_XMLID)
                return res
            if message.author_id and message.author_id.id == bot.id:
                # Jangan balas diri sendiri — cegah loop tak berujung
                return res
            text = html2plaintext(message.body or '').strip()
            if not text:
                return res
            db_name = self.env.cr.dbname
            author_id = message.author_id.id if message.author_id else 0
            spawn_ai_cs_worker(db_name, self.id, message.id, text, author_id)
        except Exception:
            _logger.warning('namlah_discuss: gagal memicu CS AI (non-fatal)', exc_info=True)
        return res
