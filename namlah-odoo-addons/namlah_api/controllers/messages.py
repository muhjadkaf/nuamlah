"""/api/messages/<model>/<res_id> — chatter per-record via web app.

- `GET`: daftar pesan record (diurutkan dari yang lama).
- `POST`: kirim pesan baru (`{'body': '...'}`).
- Model yang diizinkan: `x_namlah.product.submission` (Validasi Produk)
  dan `project.task` (Aktivitas).
- Akses: Ratu & admin koloni (koloni scope ikut record terkait).
"""
import logging
import re
from html import unescape

from markupsafe import Markup, escape

from odoo import http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.http import request

from .helpers import (
    get_actor,
    is_ratu_or_admin,
    json_error,
    json_ok,
    koloni_or_admin,
    read_json_body,
    service_env,
)

_logger = logging.getLogger(__name__)

_ALLOWED_MODELS = {'x_namlah.product.submission', 'project.task'}
_MODEL_LABEL = {
    'x_namlah.product.submission': 'Submission Produk',
    'project.task': 'Tugas',
}


def _scope_record(actor, model, res_id):
    """Record hanya bila koloni record = koloni actor (atau admin)."""
    env = service_env()
    if model == 'x_namlah.product.submission':
        domain = [*koloni_or_admin(actor)]
    else:
        domain = [*koloni_or_admin(actor, 'x_namlah_koloni_code')]
    return env[model].search([('id', '=', res_id), *domain], limit=1)


def _plain(html_body):
    """HTML → plain text kasar (untuk tampilan tanpa HTML renderer)."""
    text = re.sub(r'<br\s*/?>', '\n', html_body or '', flags=re.I)
    text = re.sub(r'</p>', '\n', text, flags=re.I)
    text = re.sub(r'<[^>]+>', ' ', text)
    text = unescape(text)
    lines = [re.sub(r'[ \t]+', ' ', line).strip() for line in text.split('\n')]
    return '\n'.join(line for line in lines if line)


def _message_row(msg):
    return {
        'id': msg.id,
        'date': msg.date.strftime('%Y-%m-%d %H:%M:%S') if msg.date else '',
        'body': _plain(msg.body),
        'authorId': msg.author_id.id if msg.author_id else None,
        'authorName': msg.author_id.name if msg.author_id else (msg.email_from or 'Sistem'),
        'parentId': msg.parent_id.id if msg.parent_id else None,
        'type': msg.message_type or 'comment',
    }


class NamlahMessages(http.Controller):
    # ---------------------------- list chatter
    @namlah_route('/api/messages/<string:model>/<int:res_id>', type='http', auth='none', methods=['GET'], csrf=False, peran=['member'], scope=['koloni'])
    def messages(self, model, res_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh membuka chatter.')
        model = (model or '').strip().lower()
        if model not in _ALLOWED_MODELS:
            return json_error(400, 'Model tidak dikenali.')
        record = _scope_record(actor, model, res_id)
        if not record:
            return json_error(404, 'Record tidak ditemukan di koloni ini.')
        env = service_env()
        msgs = env['mail.message'].search([
            ('model', '=', model),
            ('res_id', '=', res_id),
        ], order='date asc, id asc', limit=120)
        return json_ok({
            'model': model,
            'resId': res_id,
            'label': _MODEL_LABEL.get(model, 'Record'),
            'messages': [_message_row(m) for m in msgs],
        })

    # ---------------------------- post chatter
    @namlah_route('/api/messages/<string:model>/<int:res_id>', type='http', auth='none', methods=['POST'], csrf=False, peran=['member'], scope=['koloni'])
    def messages_post(self, model, res_id):
        actor = get_actor()
        if not actor:
            return json_error(403, 'Sesi tidak terhubung ke partner koloni.')
        if not is_ratu_or_admin(actor):
            return json_error(403, 'Hanya Ratu Semut / admin yang boleh mengirim pesan.')
        model = (model or '').strip().lower()
        if model not in _ALLOWED_MODELS:
            return json_error(400, 'Model tidak dikenali.')
        record = _scope_record(actor, model, res_id)
        if not record:
            return json_error(404, 'Record tidak ditemukan di koloni ini.')
        body = str(read_json_body().get('body') or '').strip()
        if len(body) < 2:
            return json_error(400, 'Tulis pesan dulu.')
        env = service_env()
        msg = env['mail.message'].create({
            'model': model,
            'res_id': res_id,
            'body': Markup('<p>%s</p>') % escape(body).replace('\n', Markup('<br/>')),
            'author_id': actor['partnerId'],
            'email_from': actor.get('name') or actor.get('login') or 'Semut',
            'message_type': 'comment',
        })
        return json_ok({'id': msg.id}, status=201)
