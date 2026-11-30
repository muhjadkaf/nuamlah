"""Portal Namlah Akademi (halaman HTML, bukan endpoint /api/).

Tiga halaman: katalog course, peta lesson, dan pemutar lesson. Semua status
kunci berasal dari ``akademi.gate`` di sisi server; controller ini tidak pernah
menghitung sendiri apakah sebuah lesson terkunci. Kunci jawaban tidak pernah
dimasukkan ke konteks QWeb, juga untuk pengguna guru.
"""

import importlib
import json
import logging

from odoo import http
from odoo.http import request
from odoo.tools import html2plaintext, html_sanitize

_logger = logging.getLogger(__name__)

PUBLISH_FLAG = 'namlah.akademi.publish_enabled'
DRAFT_BANNER = 'Pratinjau draft — publikasi menunggu reviewer'
TEMPLATE_VERSION = '1.0.0'
API_BASE = '/api/akademi/v1'

TEACHER_GROUPS = (
    'akademi_core.group_teacher',
    'akademi.group_teacher',
    'base.group_system',
)

# Metode yang dikenali dari komponen akademi.gate. Nama pertama adalah
# antarmuka yang disarankan; nama lainnya hanya untuk kompatibilitas.
TREE_GATE_METHODS = (
    'state_for_tree', 'tree_state', 'tree_status', 'evaluate_tree', 'tree',
)
LESSON_GATE_METHODS = (
    'state_for_lesson', 'lesson_state', 'lesson_status', 'status_for_lesson',
    'check_lesson', 'evaluate', 'check', 'status',
)

MAX_COURSES = 24
MAX_LESSONS = 80
MAX_CHOICES = 6
MAX_PROBLEMS = 2

TYPE_LABELS = {
    'article': 'Materi',
    'video': 'Video',
    'quiz': 'Kuis',
    'infographic': 'Infografis',
    'document': 'Dokumen',
}


def _publish_enabled():
    """Flag publikasi; default mati sampai reviewer ditunjuk."""
    try:
        raw = request.env['ir.config_parameter'].sudo().get_param(PUBLISH_FLAG, 'False')
    except Exception:
        return False
    return str(raw or '').strip().lower() in ('1', 'true', 'yes', 'on')


def _is_teacher(user):
    for xmlid in TEACHER_GROUPS:
        try:
            if user.has_group(xmlid):
                return True
        except ValueError:
            continue
    return False


def _read(model, domain, order=None, limit=None):
    """Baca data course/lesson.

    ``sudo()`` dipakai hanya untuk pratinjau draft, karena seluruh konten
    berstatus draft sampai flag publikasi dinyalakan. Untuk data milik user
    (progres) controller memakai ACL Odoo biasa.
    """
    Model = request.env[model]
    if not _publish_enabled():
        Model = Model.sudo()
    return Model.search(domain, order=order, limit=limit)


def _plain(value, limit=240):
    text = html2plaintext(value or '').strip()
    if len(text) > limit:
        return text[:limit].rstrip() + '…'
    return text


def _json_list(value):
    if not value:
        return []
    try:
        data = json.loads(value) if isinstance(value, str) else value
    except (TypeError, ValueError):
        return []
    return data if isinstance(data, list) else []


def _gate_targets(env):
    """Cari implementasi akademi.gate (model Odoo atau service module)."""
    targets = []
    if 'akademi.gate' in env:
        # Tanpa sudo: gate harus menilai prasyarat sebagai user yang login.
        targets.append(env['akademi.gate'])
    try:
        module = importlib.import_module('odoo.addons.akademi_core.services.gate')
    except (ImportError, AttributeError) as exc:
        _logger.debug('akademi.gate service belum tersedia: %s', exc)
        module = None
    if module:
        targets.append(module)
        for class_name in ('AkademiGate', 'AkademiPrerequisiteGate', 'GateService', 'Gate'):
            cls = getattr(module, class_name, None)
            if not isinstance(cls, type):
                continue
            for ctor_args in ((env,), ()):
                try:
                    targets.append(cls(*ctor_args))
                    break
                except Exception:
                    continue
    return targets


def _gate_call(method_names, arg_sets):
    """Panggil gate dengan beberapa bentuk argumen yang umum dipakai."""
    for target in _gate_targets(request.env):
        for method_name in method_names:
            fn = getattr(target, method_name, None)
            if not callable(fn):
                continue
            for args in arg_sets:
                try:
                    result = fn(*args)
                except TypeError:
                    continue
                except Exception as exc:
                    _logger.warning('akademi.gate.%s gagal: %s', method_name, exc)
                    return None
                if result is not None:
                    return result
    return None


def _gate_recommendations(items):
    clean = []
    for item in (items or [])[:4]:
        if isinstance(item, dict):
            raw_id = item.get('lesson_id') or item.get('id') or 0
            try:
                lesson_id = int(raw_id)
            except (TypeError, ValueError):
                lesson_id = 0
            clean.append({
                'lesson_id': lesson_id,
                'reason': str(item.get('reason') or item.get('name') or 'Buka pelajaran prasyarat.'),
                'est_min': str(item.get('est_min') or ''),
                'priority': str(item.get('priority') or ''),
            })
        elif item:
            clean.append({'lesson_id': 0, 'reason': str(item), 'est_min': '', 'priority': ''})
    return clean


def _gate_state(raw):
    """Normalisasi keluaran gate menjadi bentuk yang dipakai QWeb."""
    if isinstance(raw, bool):
        raw = {'lock': not raw, 'status': 'open' if raw else 'locked'}
    if not isinstance(raw, dict):
        raw = None
    if raw is None:
        # Deny-by-default bila gate belum menyediakan status.
        return {
            'lock': True,
            'status': 'locked',
            'code': 'GATE_UNAVAILABLE',
            'reason': 'Status prasyarat belum tersedia dari server.',
            'recommendations': [],
        }

    allowed = raw.get('allowed')
    lock = raw.get('lock', raw.get('locked'))
    if lock is None and allowed is not None:
        lock = not bool(allowed)
    lock = True if lock is None else bool(lock)
    code = str(raw.get('code') or raw.get('error_code') or ('PREREQUISITE_UNMET' if lock else ''))
    reason = str(raw.get('reason') or raw.get('message') or '')
    if not reason:
        reason = 'Prasyarat belum terpenuhi.' if lock else 'Pelajaran tersedia.'
    return {
        'lock': lock,
        'status': str(raw.get('status') or ('locked' if lock else 'open')),
        'code': code,
        'reason': reason,
        'recommendations': _gate_recommendations(
            raw.get('recommendations') or raw.get('remediation') or []
        ),
    }


def _gate_tree_states(raw, lesson_ids):
    """Ubah snapshot gate menjadi peta status per lesson id."""
    states = {}
    if isinstance(raw, dict) and 'sections' in raw:
        raw = raw['sections']
    if isinstance(raw, dict):
        items = []
        for key, value in raw.items():
            if isinstance(value, dict):
                item = dict(value)
                item.setdefault('id', key)
                items.append(item)
    elif isinstance(raw, (list, tuple)):
        items = list(raw)
    else:
        items = []

    for item in items:
        if not isinstance(item, dict):
            continue
        if 'lessons' in item and isinstance(item['lessons'], (list, tuple)):
            for child in item['lessons']:
                if isinstance(child, dict):
                    items.append(child)
            continue
        raw_id = item.get('id') or item.get('lesson_id')
        try:
            lesson_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        states[lesson_id] = _gate_state(item)

    for lesson_id in lesson_ids:
        states.setdefault(lesson_id, _gate_state(None))
    return states


def _progress_for(user, channel, lesson_ids):
    """Progres resmi dari Odoo; tidak dihitung di browser."""
    if not user.partner_id or not lesson_ids:
        return 0, 0
    try:
        row = request.env['slide.channel.partner'].search([
            ('channel_id', '=', channel.id),
            ('partner_id', '=', user.partner_id.id),
        ], limit=1)
        rate = float(getattr(row, 'completion_rate', 0) or 0) if row else 0.0
        completed = request.env['slide.slide.partner'].search_count([
            ('partner_id', '=', user.partner_id.id),
            ('slide_id', 'in', lesson_ids),
            ('completed', '=', True),
        ])
    except Exception as exc:
        _logger.debug('Progres slide belum tersedia: %s', exc)
        return 0, 0
    return max(0, min(100, int(round(rate)))), int(completed)


class AkademiPortal(http.Controller):
    """Halaman portal dengan sesi Odoo native (auth='user')."""

    def _common_values(self):
        user = request.env.user
        preview = not _publish_enabled()
        return {
            'page_title': 'Namlah Akademi',
            'user': user,
            'user_name': user.name or user.login or 'Semut',
            'karma': int(getattr(user, 'karma', 0) or 0),
            'is_teacher': _is_teacher(user),
            'publish_enabled': not preview,
            'draft_preview': preview,
            'draft_banner': DRAFT_BANNER if preview else '',
            'api_base': API_BASE,
            'courses': [],
            'tree': {},
            'lesson': None,
            'course': None,
            'course_gate': None,
        }

    def _course_list(self, user):
        channels = _read('slide.channel', [('active', '=', True)],
                         order='sequence, name', limit=MAX_COURSES)
        return [self._course_dict(channel, user) for channel in channels]

    def _course_dict(self, channel, user):
        lessons = _read('slide.slide', [
            ('channel_id', '=', channel.id),
            ('is_category', '=', False),
        ], order='sequence, id', limit=MAX_LESSONS)
        lesson_ids = lessons.ids
        progress, completed = _progress_for(user, channel, lesson_ids)
        name = channel.name or 'Kursus'
        has_cover = bool(getattr(channel, 'image_1920', None))
        return {
            'id': channel.id,
            'name': name,
            'summary': _plain(getattr(channel, 'description', ''), 180),
            'cover_url': ('/web/image/slide.channel/%s/image_1920' % channel.id) if has_cover else '',
            'cover_alt': 'Ilustrasi sampul kursus ' + name,
            'lesson_count': len(lesson_ids),
            'completed_count': completed,
            'progress': progress,
            'progress_label': str(progress) + '% selesai',
            'draft': not _publish_enabled(),
        }

    def _build_tree(self, course_id, user):
        slides = _read('slide.slide', [('channel_id', '=', course_id)],
                       order='sequence, id', limit=MAX_LESSONS)
        chapters = [slide for slide in slides if getattr(slide, 'is_category', False)]
        lesson_rows = [slide for slide in slides if not getattr(slide, 'is_category', False)]
        gate_states = _gate_tree_states(
            _gate_call(TREE_GATE_METHODS, (
                (user, course_id),
                (user.id, course_id),
                (course_id, user.id),
                (course_id,),
            )),
            [slide.id for slide in lesson_rows],
        )

        sections = []
        chapter_groups = []
        for chapter in chapters:
            chapter_groups.append((chapter, []))
        if not chapter_groups:
            chapter_groups.append((None, []))

        for slide in lesson_rows:
            chapter_id = getattr(slide, 'chapter_id', None)
            chapter_id = chapter_id.id if chapter_id else 0
            match = next((row for row in chapter_groups if row[0] and row[0].id == chapter_id), None)
            if match is None:
                match = chapter_groups[-1]
            match[1].append(slide)

        for chapter, rows in chapter_groups:
            lessons = []
            for slide in rows:
                state = gate_states.get(slide.id, _gate_state(None))
                locked = state['lock']
                duration = int(getattr(slide, 'duration', 0) or 0)
                lessons.append({
                    # Konten terkunci tidak dikirim ke browser: hanya statusnya.
                    'id': 0 if locked else slide.id,
                    'name': 'Pelajaran terkunci' if locked else (slide.name or 'Pelajaran'),
                    'type': 'Terkunci' if locked else TYPE_LABELS.get(
                        getattr(slide, 'slide_type', ''), 'Pelajaran'),
                    'duration': 0 if locked else duration,
                    'lock': locked,
                    'status': state['status'],
                    'reason': state['reason'],
                    'code': state['code'],
                    'recommendations': state['recommendations'],
                })
            sections.append({
                'id': chapter.id if chapter else 0,
                'name': (chapter.name or 'Pelajaran') if chapter else 'Pelajaran',
                'lessons': lessons,
            })
        return {'version': TEMPLATE_VERSION, 'sections': sections}

    def _problem_dict(self, problem):
        choices = []
        for index, item in enumerate(_json_list(getattr(problem, 'choices_json', ''))[:MAX_CHOICES]):
            letter = chr(ord('A') + index)
            if isinstance(item, dict):
                key = str(item.get('key') or letter)
                label = str(item.get('label') or item.get('text') or item.get('value') or '')
            else:
                key, label = letter, str(item)
            choices.append({'key': key, 'label': label})

        stem = html_sanitize(getattr(problem, 'stem_html', '') or '')
        code = problem.code or problem.name or str(problem.id)
        return {
            'id': problem.id,
            'code': code,
            'title': problem.name or code,
            'type': problem.type or 'mcq',
            'stem_html': stem,
            'stem_alt': 'Diagram soal ' + code + '. ' + _plain(stem, 90),
            'choices': choices,
            'unit': getattr(problem, 'unit', '') or '',
            'difficulty': int(getattr(problem, 'difficulty', 0) or 0),
        }

    def _lesson_dict(self, slide, user):
        gate = _gate_state(_gate_call(LESSON_GATE_METHODS, (
            (user, slide.id),
            (user.id, slide.id),
            (slide.id, user.id),
            (slide.id,),
        )))
        channel = slide.channel_id
        siblings = _read('slide.slide', [
            ('channel_id', '=', channel.id),
            ('is_category', '=', False),
        ], order='sequence, id', limit=MAX_LESSONS)
        sibling_ids = [row.id for row in siblings]
        position = sibling_ids.index(slide.id) + 1 if slide.id in sibling_ids else 1

        lesson = {
            'id': slide.id,
            'name': slide.name or 'Pelajaran',
            'course_id': channel.id,
            'course_name': channel.name or 'Kursus',
            'type': TYPE_LABELS.get(getattr(slide, 'slide_type', ''), 'Pelajaran'),
            'position': position,
            'total': len(sibling_ids) or 1,
            'summary': _plain(getattr(slide, 'description', ''), 200),
            'gate': gate,
            'body_html': '',
            'problems': [],
            'has_more': False,
        }

        # Konten terkunci tidak dikirim ke browser sama sekali.
        if gate['lock']:
            return lesson

        raw_body = getattr(slide, 'description', '') or getattr(slide, 'html', '') or ''
        lesson['body_html'] = html_sanitize(raw_body)
        if 'akademi.problem' in request.env:
            Problem = request.env['akademi.problem']
            domain = [('slide_id', '=', slide.id)]
            if 'active' in Problem._fields:
                domain.append(('active', '=', True))
            problems = _read('akademi.problem', domain, order='code', limit=MAX_PROBLEMS)
            lesson['problems'] = [self._problem_dict(row) for row in problems]
            lesson['has_more'] = len(problems) >= MAX_PROBLEMS
        return lesson

    @http.route(['/akademi'], type='http', auth='user', website=True,
                sitemap=False, methods=['GET'])
    def akademi_home(self, **kwargs):
        values = self._common_values()
        user = request.env.user
        values['courses'] = self._course_list(user)
        return request.render('akademi_core.portal_home', values)

    @http.route(['/akademi/course/<int:course_id>'], type='http', auth='user',
                website=True, sitemap=False, methods=['GET'])
    def akademi_course(self, course_id, **kwargs):
        values = self._common_values()
        user = request.env.user
        channels = _read('slide.channel', [('id', '=', course_id)], limit=1)
        if not channels:
            return request.not_found()
        values['course'] = self._course_dict(channels, user)
        values['courses'] = self._course_list(user)
        values['tree'] = self._build_tree(course_id, user)
        blocking = [
            item
            for section in values['tree']['sections']
            for item in section['lessons']
            if item['lock'] and item['code'] == 'PREREQUISITE_UNMET'
        ]
        if blocking:
            values['course_gate'] = {
                'code': 'PREREQUISITE_UNMET',
                'reason': blocking[0]['reason'],
                'recommendations': blocking[0]['recommendations'],
            }
        return request.render('akademi_core.portal_course', values)

    @http.route(['/akademi/lesson/<int:lesson_id>'], type='http', auth='user',
                website=True, sitemap=False, methods=['GET'])
    def akademi_lesson(self, lesson_id, **kwargs):
        values = self._common_values()
        user = request.env.user
        slides = _read('slide.slide', [('id', '=', lesson_id)], limit=1)
        if not slides or getattr(slides, 'is_category', False):
            return request.not_found()
        slide = slides
        values['lesson'] = self._lesson_dict(slide, user)
        channel = slide.channel_id
        values['course'] = self._course_dict(channel, user)
        values['tree'] = self._build_tree(channel.id, user)
        values['courses'] = self._course_list(user)
        return request.render('akademi_core.portal_lesson', values)
