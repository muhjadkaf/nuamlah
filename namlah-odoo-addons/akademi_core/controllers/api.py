"""API publik Namlah Akademi v1 (/api/akademi/v1).

Semua endpoint memakai sesi portal Odoo sebagai satu-satunya sumber identitas.
Kunci jawaban, status kunci, dan skor akhir selalu dihitung di server.
"""
import hashlib
import html as html_lib
import inspect
import json
import logging
import re
import uuid
from datetime import datetime, time

from odoo import fields, http
from odoo.addons.namlah_api.controllers._decorators import namlah_route
from odoo.addons.namlah_api.controllers.helpers import json_error, json_ok, read_json_body
from odoo.http import request
from odoo.tools.mail import html_sanitize

try:
    from odoo.addons.namlah_api.controllers.forum_helpers import get_forum as _get_namlah_forum
except Exception:  # pragma: no cover - modul forum helper opsional
    _get_namlah_forum = None

_logger = logging.getLogger(__name__)

TEMPLATE_VERSION = '1.0.0'
UUID4_RE = re.compile(
    r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',
    re.IGNORECASE,
)
PAGE_SIZE = 24
FORUM_NAME = 'Akademi Diskusi'
KARMA_DAILY_CAP = 200
GATE_CODE = 'PREREQUISITE_UNMET'
FEEDBACK_ORDER = ('reason', 'evidence', 'correction', 'result', 'next')
HINT_SESSION_KEY = 'akademi_hint_levels'


# ------------------------------------------------------------------ util umum

def _json_loads(value, default=None):
    if value is None or value is False:
        return default
    if isinstance(value, (dict, list, tuple)):
        return value
    try:
        return json.loads(str(value))
    except (TypeError, ValueError):
        return default


def _jsonable(value):
    """Bersihkan nilai sebelum diserialisasi; kunci jawaban dibuang."""
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {
            str(key): _jsonable(item)
            for key, item in value.items()
            if 'answer_key' not in str(key).lower() and 'kunci_jawaban' not in str(key).lower()
        }
    if isinstance(value, (list, tuple, set, frozenset)):
        return [_jsonable(item) for item in value]
    if getattr(value, '_name', None) and getattr(value, 'ids', None) is not None:
        return list(value.ids) if len(value.ids) != 1 else value.ids[0]
    if isinstance(value, datetime):
        return fields.Datetime.to_string(value)
    return str(value)


def _field(record, names, default=None):
    """Ambil field pertama yang tersedia (kompatibel dengan skema Odoo)."""
    fields_map = getattr(record, '_fields', {}) or {}
    for name in names:
        if name in fields_map:
            try:
                value = record[name]
            except Exception:
                continue
            if value not in (None, False, ''):
                return value
    return default


def _sanitize(value):
    try:
        return html_sanitize(value or '', strip_style=True)
    except Exception:
        return ''


def _etag(payload):
    raw = json.dumps(payload, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def _current_user():
    user = getattr(request.env, 'user', None)
    if not user or getattr(user, '_is_public', lambda: False)():
        return None
    return user


def _unauthorized():
    return json_error(401, 'Sesi portal tidak aktif. Silakan masuk dulu.')


def _find(model_name, record_id, label):
    """Ambil record aktif atau kembalikan respons 404JSON."""
    if model_name not in request.env:
        return None, json_error(404, '%s tidak ditemukan.' % label)
    record = request.env[model_name].sudo().browse(record_id).exists()
    if not record:
        return None, json_error(404, '%s tidak ditemukan.' % label)
    return record, None


def _page():
    raw = request.httprequest.args.get('page')
    try:
        page = int(raw or 1)
    except (TypeError, ValueError):
        page = 1
    return max(1, page)


def _course_code(course):
    return str(_field(course, ('code', 'x_code', 'x_namlah_code'), '') or
               'CRS-%03d' % course.id)


def _lesson_code(lesson):
    return str(_field(lesson, ('code', 'x_code', 'x_namlah_code'), '') or
               'LES-%04d' % lesson.id)


def _lesson_type(lesson):
    return str(_field(lesson, ('lesson_type', 'x_type', 'slide_category', 'slide_type'),
                      'concept'))


def _cover_url(course):
    external = _field(course, ('image_url', 'cover_url'), '')
    if external:
        return str(external)
    if _field(course, ('image_1920',), None):
        return '/web/image/slide.channel/%s/image_1920' % course.id
    return None


def _completion_rate(course, partner_id):
    slide_model = request.env['slide.slide'].sudo()
    partner_model = request.env['slide.slide.partner'].sudo()
    total = slide_model.search_count([
        ('channel_id', '=', course.id),
        ('is_category', '=', False),
        ('active', '=', True),
    ])
    if not total:
        return 0.0
    done = partner_model.search_count([
        ('channel_id', '=', course.id),
        ('partner_id', '=', partner_id),
        ('completed', '=', True),
    ])
    return round(100.0 * done / total, 2)


def _partner_ids_for(user):
    partner = user.partner_id
    return partner.id if partner else None


# -------------------------------------------------------------- gate & model

def _call_model(model_name, method_name, **values):
    """Panggil metode model dengan aman, menyesuaikan nama parameter.

    Model gate, mastery, dan problem dibuat agen lain. Pemanggilan dilakukan
    lewat introspectasi supaya perbedaan nama argumen tidak memecah API.
    """
    if model_name not in request.env:
        return None
    method = getattr(request.env[model_name], method_name, None)
    if not callable(method):
        return None
    try:
        signature = inspect.signature(method)
        params = signature.parameters
        accepts_extra = any(
            item.kind == inspect.Parameter.VAR_KEYWORD
            for item in params.values()
        )
        kwargs = {
            key: value for key, value in values.items()
            if accepts_extra or key in params
        }
        return method(**kwargs)
    except TypeError:
        try:
            return method(*[value for value in values.values() if value is not None])
        except Exception:
            return None
    except Exception:
        _logger.warning('Metode %s.%s gagal dipanggil', model_name, method_name,
                        exc_info=True)
        return None


def _gate_state(result):
    """Normalisasi hasil akademi.gate.check ke bentuk kanonik."""
    state = {
        'hard': False,
        'soft': False,
        'reason': '',
        'recommendations': [],
    }
    if result is None:
        return state
    if isinstance(result, bool):
        state['hard'] = not result
    elif isinstance(result, (tuple, list)):
        if result:
            state['hard'] = not bool(result[0])
        if len(result) > 1:
            state['reason'] = str(result[1] or '')
        if len(result) > 2:
            state['recommendations'] = result[2]
    elif isinstance(result, dict):
        state['hard'] = bool(any(result.get(key) for key in (
            'hard', 'hard_gate', 'locked', 'blocked', 'prerequisite_unmet',
        )))
        if not state['hard'] and result.get('allowed') is False:
            state['hard'] = True
        if not state['hard'] and result.get('can_access') is False:
            state['hard'] = True
        state['soft'] = bool(any(result.get(key) for key in (
            'soft', 'soft_gate', 'warning',
        )))
        state['reason'] = str(result.get('reason') or result.get('message') or
                              result.get('banner') or '')
        state['recommendations'] = (
            result.get('recommendations') or result.get('remediation') or []
        )
    else:
        state['hard'] = not bool(result)
    if state['hard'] and not state['reason']:
        state['reason'] = 'Prasyarat course ini belum terpenuhi.'
    state['recommendations'] = _jsonable(state['recommendations']) or []
    if not isinstance(state['recommendations'], list):
        state['recommendations'] = [state['recommendations']]
    return state


def _gate_check(user_id=None, course_id=None, lesson_id=None, problem_id=None,
                problem_code=None, concept=None):
    result = _call_model(
        'akademi.gate', 'check',
        user_id=user_id,
        partner_id=_partner_ids_for(request.env.user) if user_id else None,
        course_id=course_id,
        channel_id=course_id,
        lesson_id=lesson_id,
        slide_id=lesson_id,
        problem_id=problem_id,
        problem_code=problem_code,
        concept=concept,
    )
    return _gate_state(result)


def _gate_error(state):
    return json_error(
        403,
        'Prasyarat belum terpenuhi.',
        code=GATE_CODE,
        reason=state.get('reason') or 'Prasyarat course ini belum terpenuhi.',
        recommendations=state.get('recommendations') or [],
    )


def _mastery_value(user_id, course_id, concept):
    if user_id is None or 'akademi.mastery' not in request.env:
        return 0.0
    model = request.env['akademi.mastery'].sudo()
    fields_map = model._fields
    domain = []
    if 'user_id' in fields_map:
        domain.append(('user_id', '=', user_id))
    if course_id and 'course_id' in fields_map:
        domain.append(('course_id', '=', course_id))
    if concept and 'concept' in fields_map:
        domain.append(('concept', '=', concept))
    rows = model.search(domain)
    if not rows or 'mastery' not in fields_map:
        return 0.0
    return max(float(row.mastery or 0.0) for row in rows)


def _recompute_mastery(user_id, course, concept):
    """Hitung ulang mastery dari attempt dan kembalikan perubahannya."""
    if user_id is None or not course or not concept:
        return 0.0
    if 'akademi.mastery' not in request.env:
        return 0.0
    model = request.env['akademi.mastery'].sudo()
    fields_map = model._fields
    domain = [
        ('user_id', '=', user_id),
        ('course_id', '=', course.id),
        ('concept', '=', concept),
    ]
    before = _mastery_value(user_id, course.id, concept)
    rows = model.search(domain)
    if not rows:
        values = {
            'user_id': user_id,
            'course_id': course.id,
            'concept': concept,
            'source': 'attempt',
        }
        if 'home_course_id' in fields_map:
            values['home_course_id'] = course.id
        try:
            rows = model.create(values)
        except Exception:
            _logger.warning('Gagal membuat baris mastery untuk konsep %s', concept,
                            exc_info=True)
            return 0.0
    try:
        rows.recompute_from_attempts()
    except Exception:
        _logger.warning('Gagal menghitung ulang mastery konsep %s', concept,
                        exc_info=True)
        return 0.0
    after = _mastery_value(user_id, course.id, concept)
    return round(after - before, 6)


# ------------------------------------------------------------------ hints

def _hint_text(data, level):
    """Ambil teks petunjuk level 1-3 dari JSON tangga petunjuk."""
    entry = None
    if isinstance(data, dict):
        for key in (str(level), level, 'H%d' % level, 'level_%d' % level):
            if key in data:
                entry = data[key]
                break
    elif isinstance(data, (list, tuple)):
        if data and isinstance(data[0], (list, tuple)):
            group = data[0]
            if len(group) >= level:
                entry = group[level - 1]
            elif len(data) >= level:
                entry = data[level - 1]
        elif len(data) >= level:
            entry = data[level - 1]
    if isinstance(entry, (list, tuple)):
        entry = entry[0] if entry else None
    if isinstance(entry, dict):
        for key in ('text', 'hint', 'content', 'petunjuk', 'isi'):
            if entry.get(key):
                return str(entry[key])
        return ''
    return str(entry or '')


def _hint_key(user_id, problem_id):
    return '%s:%s' % (user_id, problem_id)


def _remember_hint(user_id, problem_id, level):
    """Catat level petunjuk tertinggi untuk penalti karma attempt berikutnya."""
    try:
        session = request.session
        if session is None:
            return
        saved = dict(session.get(HINT_SESSION_KEY) or {})
        key = _hint_key(user_id, problem_id)
        saved[key] = max(int(saved.get(key) or 0), int(level or 0))
        session[HINT_SESSION_KEY] = saved
    except Exception:
        _logger.info('Session tidak dapat menyimpan pemakaian petunjuk.', exc_info=True)


def _take_hint_level(user_id, problem_id):
    """Ambil dan hapus catatan petunjuk yang sudah dipakai peserta."""
    try:
        session = request.session
        if session is None:
            return 0
        saved = dict(session.get(HINT_SESSION_KEY) or {})
        level = int(saved.pop(_hint_key(user_id, problem_id), 0) or 0)
        session[HINT_SESSION_KEY] = saved
        return min(3, max(0, level))
    except Exception:
        return 0


def _explanation_steps(problem):
    raw = str(_field(problem, ('explanation_html',), '') or '')
    if not raw:
        return []
    parts = re.findall(r'<li[^>]*>(.*?)</li>', raw, flags=re.IGNORECASE | re.DOTALL)
    if not parts:
        parts = re.findall(r'<p[^>]*>(.*?)</p>', raw, flags=re.IGNORECASE | re.DOTALL)
    steps = []
    for part in parts:
        text = html_lib.unescape(re.sub(r'<[^>]+>', ' ', part))
        text = ' '.join(text.split())
        if text:
            steps.append(text)
    return steps[:5]


# ------------------------------------------------------------------ forum

def _forum_id(env):
    if _get_namlah_forum is not None:
        try:
            forum_id = _get_namlah_forum(env.sudo())
            if forum_id and env['forum.forum'].sudo().browse(int(forum_id)).exists():
                return int(forum_id)
        except Exception:
            _logger.info('Helper forum namlah_api tidak tersedia; pakai forum akademi.')
    forum = env['forum.forum'].sudo().search([('name', '=', FORUM_NAME)], limit=1)
    return forum.id if forum else None


def _forum_payload(post):
    parent = _field(post, ('parent_id',), None)
    return {
        'id': post.id,
        'post_id': post.id,
        'parent_id': parent.id if parent else None,
        'accepted': bool(_field(post, ('is_correct',), False)),
        'title': str(_field(post, ('name',), '') or ''),
        'content': _sanitize(str(_field(post, ('content',), '') or '')),
        'author': post.create_uid.name if post.create_uid else '',
        'forum_id': post.forum_id.id if post.forum_id else None,
        'created_at': fields.Datetime.to_string(post.create_date) if post.create_date else '',
        'reply_count': int(_field(post, ('child_count',), 0) or 0),
    }


def _create_forum_post(body, parent_id=None):
    user = _current_user()
    if not user:
        return None, _unauthorized()
    env = request.env
    forum_id = _forum_id(env)
    if not forum_id:
        return None, json_error(404, 'Forum Akademi Diskusi tidak ditemukan.')
    content = str(body.get('content') or body.get('body') or
                  body.get('message') or '').strip()
    if not content:
        return None, json_error(400, 'Isi postingan wajib diisi.')
    if len(content) > 10000:
        return None, json_error(400, 'Isi postingan terlalu panjang.')
    title = str(body.get('name') or body.get('title') or '').strip()[:200]
    if not title:
        title = content[:72]

    values = {
        'name': title,
        'content': content,
        'forum_id': forum_id,
        'state': 'active',
    }
    if parent_id:
        parent = env['forum.post'].sudo().browse(int(parent_id)).exists()
        if not parent:
            return None, json_error(404, 'Post induk tidak ditemukan.')
        values['parent_id'] = parent.id
        if not values['name']:
            values['name'] = 'Balasan'
    try:
        post = env['forum.post'].sudo().create(values)
    except Exception:
        _logger.warning('Gagal membuat forum.post', exc_info=True)
        return None, json_error(503, 'Post forum gagal disimpan.')
    return post, None


def _post_created_response(post):
    return json_ok({
        'post_id': post.id,
        'parent_id': post.parent_id.id if post.parent_id else None,
        'accepted': bool(post.is_correct) if 'is_correct' in post._fields else False,
    }, status=201)


# --------------------------------------------------------------- controller

class NamlahAkademiApi(http.Controller):

    # ------------------------------------------------------------- courses
    @namlah_route(
        '/api/akademi/v1/courses', type='http', auth='user', methods=['GET'],
        csrf=False, peran=['member'], scope=['akademi'],
    )
    def courses_list(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        args = request.httprequest.args
        tag = (args.get('tag') or '').strip()
        page = _page()
        domain = [('active', '=', True)]
        if tag:
            domain.append(('tag_ids.name', 'ilike', tag))
        courses = request.env['slide.channel'].sudo().search(
            domain, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE, order='sequence asc, id asc')
        total = request.env['slide.channel'].sudo().search_count(domain)
        partner_id = _partner_ids_for(user)
        items = []
        for course in courses:
            items.append({
                'id': course.id,
                'code': _course_code(course),
                'name': course.name or '',
                'cover_url': _cover_url(course),
                'progress': _completion_rate(course, partner_id) if partner_id else 0.0,
                'lesson_count': request.env['slide.slide'].sudo().search_count([
                    ('channel_id', '=', course.id),
                    ('is_category', '=', False),
                    ('active', '=', True),
                ]),
            })
        return json_ok({'courses': items, 'page': page, 'total': total})

    @namlah_route(
        '/api/akademi/v1/courses/<int:course_id>/tree', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def course_tree(self, course_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        course, error = _find('slide.channel', course_id, 'Course')
        if error:
            return error
        if not course.active:
            return json_error(404, 'Course tidak ditemukan.')
        partner_id = _partner_ids_for(user)
        sections = []
        categories = request.env['slide.slide'].sudo().search([
            ('channel_id', '=', course.id),
            ('is_category', '=', True),
            ('active', '=', True),
        ], order='sequence asc, id asc')
        for category in categories:
            lessons = request.env['slide.slide'].sudo().search([
                ('category_id', '=', category.id),
                ('is_category', '=', False),
                ('active', '=', True),
            ], order='sequence asc, id asc')
            lesson_items = []
            for lesson in lessons:
                done = False
                if partner_id:
                    done = bool(request.env['slide.slide.partner'].sudo().search_count([
                        ('slide_id', '=', lesson.id),
                        ('partner_id', '=', partner_id),
                        ('completed', '=', True),
                    ]))
                state = _gate_check(
                    user_id=user.id, course_id=course.id,
                    lesson_id=lesson.id, concept=_lesson_type(lesson),
                )
                locked = state['hard']
                lesson_items.append({
                    'id': lesson.id,
                    'code': _lesson_code(lesson),
                    'type': _lesson_type(lesson),
                    'status': 'completed' if done else ('locked' if locked else 'available'),
                    'lock': locked,
                    'reason': state['reason'] if locked or state['soft'] else '',
                })
            sections.append({
                'id': category.id,
                'name': category.name or '',
                'lessons': lesson_items,
            })
        return json_ok({'version': TEMPLATE_VERSION, 'sections': sections})

    @namlah_route(
        '/api/akademi/v1/curriculum/tree', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def curriculum_tree(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        include = (request.httprequest.args.get('include') or '').lower()
        with_prerequisites = 'prerequisites' in include
        courses = request.env['slide.channel'].sudo().search(
            [('active', '=', True)], order='sequence asc, id asc')
        prereq_model = request.env['akademi.prerequisite'].sudo() \
            if 'akademi.prerequisite' in request.env else None
        items = []
        for course in courses:
            edges = []
            if with_prerequisites and prereq_model is not None:
                fields_map = prereq_model._fields
                domain = [('course_id', '=', course.id)]
                if 'active' in fields_map:
                    domain.append(('active', '=', True))
                for edge in prereq_model.search(domain, order='id asc'):
                    target = _field(edge, ('required_course_id',), None)
                    lesson = _field(edge, ('required_lesson_id',), None)
                    edges.append({
                        'code': str(_field(edge, ('code',), '') or ''),
                        'from': _course_code(target) if target else None,
                        'to': _course_code(course),
                        'source_course_id': target.id if target else None,
                        'target_course_id': course.id,
                        'required_lesson_id': lesson.id if lesson else None,
                        'kind': str(_field(edge, ('kind',), 'soft') or 'soft'),
                        'min_mastery': float(_field(edge, ('min_mastery',), 0.8) or 0.8),
                    })
            chapters = []
            categories = request.env['slide.slide'].sudo().search([
                ('channel_id', '=', course.id),
                ('is_category', '=', True),
                ('active', '=', True),
            ], order='sequence asc, id asc')
            for category in categories:
                lessons = request.env['slide.slide'].sudo().search([
                    ('category_id', '=', category.id),
                    ('is_category', '=', False),
                    ('active', '=', True),
                ], order='sequence asc, id asc')
                chapters.append({
                    'id': category.id,
                    'name': category.name or '',
                    'lessons': [{
                        'id': lesson.id,
                        'code': _lesson_code(lesson),
                        'type': _lesson_type(lesson),
                    } for lesson in lessons],
                })
            items.append({
                'code': _course_code(course),
                'course_id': course.id,
                'name': course.name or '',
                'edges': edges,
                'chapters': chapters,
            })
        return json_ok({'courses': items, 'version': TEMPLATE_VERSION})

    # ------------------------------------------------------------- lessons
    @namlah_route(
        '/api/akademi/v1/lessons/<int:lesson_id>', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def lesson_detail(self, lesson_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        lesson, error = _find('slide.slide', lesson_id, 'Pelajaran')
        if error:
            return error
        if not lesson.active or lesson.is_category:
            return json_error(404, 'Pelajaran tidak ditemukan.')
        html_content = _sanitize(str(_field(lesson, ('html_content', 'description'), '') or ''))
        problems = []
        problem_model = request.env['akademi.problem'].sudo() \
            if 'akademi.problem' in request.env else None
        if problem_model is not None:
            fields_map = problem_model._fields
            domain = [('slide_id', '=', lesson.id)]
            if 'active' in fields_map:
                domain.append(('active', '=', True))
            for problem in problem_model.search(domain, order='code asc, id asc'):
                choices = _json_loads(_field(problem, ('choices_json',), ''), []) or []
                hints = _json_loads(_field(problem, ('hints_json',), ''), []) or []
                problems.append(_jsonable({
                    'id': problem.id,
                    'code': str(_field(problem, ('code',), '') or ''),
                    'name': str(_field(problem, ('name',), '') or ''),
                    'type': str(_field(problem, ('type',), 'mcq') or 'mcq'),
                    'concept': str(_field(problem, ('concept',), '') or ''),
                    'stem_html': _sanitize(str(_field(problem, ('stem_html',), '') or '')),
                    'choices': choices,
                    'hints': hints,
                    'difficulty': int(_field(problem, ('difficulty',), 2) or 2),
                    'unit': str(_field(problem, ('unit',), '') or ''),
                    'review_only': bool(_field(problem, ('review_only',), False)),
                    'template_version': str(_field(
                        problem, ('template_version',), TEMPLATE_VERSION) or TEMPLATE_VERSION),
                }))
        payload = {
            'id': lesson.id,
            'course_id': lesson.channel_id.id if lesson.channel_id else None,
            'code': _lesson_code(lesson),
            'name': lesson.name or '',
            'type': _lesson_type(lesson),
            'html': html_content,
            'content_html': html_content,
            'template_version': TEMPLATE_VERSION,
            'problems': problems,
        }
        etag = _etag(payload)
        return json_ok(dict(payload, etag=etag), headers={'ETag': '"%s"' % etag})

    @namlah_route(
        '/api/akademi/v1/lessons/<int:lesson_id>/start', type='http', auth='user',
        methods=['POST'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def lesson_start(self, lesson_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        lesson, error = _find('slide.slide', lesson_id, 'Pelajaran')
        if error:
            return error
        if not lesson.active or lesson.is_category:
            return json_error(404, 'Pelajaran tidak ditemukan.')
        state = _gate_check(user_id=user.id,
                            course_id=lesson.channel_id.id if lesson.channel_id else None,
                            lesson_id=lesson.id)
        if state['hard']:
            return _gate_error(state)
        return json_ok({
            'session_uuid': str(uuid.uuid4()),
            'server_ts': fields.Datetime.to_string(fields.Datetime.now()),
        })

    # ------------------------------------------------------------- attempts
    @namlah_route(
        '/api/akademi/v1/problems/<int:problem_id>/attempts', type='http',
        auth='user', methods=['POST'], csrf=False,
        peran=['member'], scope=['akademi'],
    )
    def problem_attempt(self, problem_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        headers = request.httprequest.headers
        key = str(headers.get('Idempotency-Key') or '').strip()
        if not UUID4_RE.fullmatch(key):
            return json_error(400, 'Header Idempotency-Key wajib berupa UUID v4.')
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa objek JSON.')

        problem, error = _find('akademi.problem', problem_id, 'Soal')
        if error:
            return error
        if 'active' in problem._fields and not problem.active:
            return json_error(404, 'Soal tidak ditemukan.')

        try:
            duration_ms = int(body.get('duration_ms'))
        except (TypeError, ValueError):
            return json_error(400, 'duration_ms wajib berupa bilangan bulat.')
        if duration_ms < 300:
            return json_error(400, 'duration_ms minimal 300 milidetik.')

        try:
            confidence = int(body.get('confidence', 3))
        except (TypeError, ValueError):
            return json_error(400, 'confidence harus antara 1 sampai 5.')
        if confidence < 1 or confidence > 5:
            return json_error(400, 'confidence harus antara 1 sampai 5.')
        try:
            hint_level = int(body.get('hint_level') or 0)
        except (TypeError, ValueError):
            hint_level = 0
        if 'hint' in body and body.get('hint'):
            hint_level = max(hint_level, 1)
        seen_hint_level = _take_hint_level(user.id, problem_id)
        hint_level = min(3, max(hint_level, seen_hint_level))

        occurred_at = fields.Datetime.now()
        if body.get('occurred_at'):
            try:
                text = str(body['occurred_at']).strip().replace('Z', '+00:00')
                parsed = datetime.fromisoformat(text)
                occurred_at = parsed.replace(tzinfo=None)
            except ValueError:
                return json_error(400, 'occurred_at tidak valid.')
        session_uuid = str(body.get('session_uuid') or '').strip()[:64]
        if not session_uuid:
            return json_error(400, 'session_uuid wajib diisi.')
        if 'answer' not in body:
            return json_error(400, 'answer wajib diisi.')

        attempt_model = request.env['akademi.attempt'].sudo()
        existing = attempt_model.search([('attempt_uuid', '=', key)], limit=1)
        if not existing:
            event_uid = str(body.get('event_uid') or body.get('eventId') or
                            'evt-' + key)[:128]
            existing = attempt_model.search([('event_uid', '=', event_uid)], limit=1)
        if not existing and key != event_uid:
            existing = attempt_model.search([('event_uid', '=', key)], limit=1)
        if existing:
            return json_ok(_attempt_response(existing))

        course = _field(problem, ('course_id',), None) or \
            _field(problem, ('slide_id', 'channel_id'), None)
        course_id = course.id if course else None
        concept = str(_field(problem, ('concept',), '') or '')
        problem_code = str(_field(problem, ('code',), '') or '')
        slide = _field(problem, ('slide_id',), None)
        gate = _gate_check(
            user_id=user.id, course_id=course_id,
            lesson_id=slide.id if slide else None,
            problem_id=problem.id, problem_code=problem_code, concept=concept,
        )
        if gate['hard']:
            return _gate_error(gate)

        answer_payload = {
            'answer': _jsonable(body.get('answer')),
            'confidence': confidence,
            'hint_level': hint_level,
        }
        answer_text = json.dumps(answer_payload, ensure_ascii=False, sort_keys=True)
        checked = _check_answer(problem, answer_payload, answer_text)
        correct = checked['correct']
        score = checked['score']
        previous = attempt_model.search([
            ('user_id', '=', user.id),
            ('problem_id', '=', problem.id),
        ], limit=1)
        first_try = not previous
        if correct:
            base_award = 20 if first_try else 10
        elif checked['near']:
            base_award = 5
        else:
            base_award = 0
        if hint_level:
            base_award -= 5
        award = base_award
        feedback = _build_feedback(problem, checked, correct, gate['recommendations'])
        stored_feedback = dict(feedback)
        stored_feedback['explanation_steps'] = _explanation_steps(problem)
        stored_feedback['recommendations'] = _jsonable(gate['recommendations']) or []

        feedback_json = json.dumps(
            _jsonable(stored_feedback), ensure_ascii=False, sort_keys=True)
        vals = {
            'problem_id': problem.id,
            'attempt_uuid': key,
            'event_uid': event_uid,
            'session_uuid': session_uuid,
            'answer_json': answer_text,
            'is_correct': correct,
            'score': score,
            'feedback_json': feedback_json,
            'duration_ms': duration_ms,
            'occurred_at': fields.Datetime.to_string(occurred_at),
            'karma_awarded': award,
            'mastery_delta': 0.0,
        }
        fields_map = attempt_model._fields
        if 'user_id' in fields_map:
            vals['user_id'] = user.id
        guest_uuid = str(body.get('guest_uuid') or '').strip()
        if 'guest_uuid' in fields_map and UUID4_RE.fullmatch(guest_uuid):
            vals['guest_uuid'] = guest_uuid

        try:
            with request.env.cr.savepoint():
                attempt = attempt_model.create(vals)
                granted = _award_karma(user.id, base_award, key)
                if granted != award and 'karma_awarded' in fields_map:
                    attempt.sudo().write({'karma_awarded': granted})
                award = granted
                delta = 0.0
                review_only = bool(_field(problem, ('review_only',), False))
                home_course = _field(problem, ('home_course_id',), None) or course
                if not review_only and not gate['soft'] and home_course:
                    delta = _recompute_mastery(user.id, home_course, concept)
                if 'mastery_delta' in fields_map and delta:
                    attempt.sudo().write({'mastery_delta': delta})
        except Exception:
            _logger.warning('Gagal menyimpan attempt akademi', exc_info=True)
            retry = attempt_model.search([('attempt_uuid', '=', key)], limit=1)
            if retry:
                return json_ok(_attempt_response(retry))
            return json_error(503, 'Attempt gagal disimpan. Silakan ulangi.')

        return json_ok(_attempt_response(attempt))

    @namlah_route(
        '/api/akademi/v1/problems/<int:problem_id>/hints', type='http',
        auth='user', methods=['POST'], csrf=False,
        peran=['member'], scope=['akademi'],
    )
    def problem_hints(self, problem_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        problem, error = _find('akademi.problem', problem_id, 'Soal')
        if error:
            return error
        body = read_json_body()
        if not isinstance(body, dict):
            body = {}
        raw_level = body.get('level', 1)
        try:
            level = int(raw_level)
        except (TypeError, ValueError):
            return json_error(400, 'level harus berupa bilangan bulat 1 sampai 3.')
        if level < 1 or level > 3:
            return json_error(400, 'level harus antara 1 sampai 3.')
        data = _json_loads(_field(problem, ('hints_json',), ''), []) or []
        text = _hint_text(data, level)
        _remember_hint(user.id, problem.id, level)
        return json_ok({'level': level, 'text': text})

    @namlah_route(
        '/api/akademi/v1/lessons/<int:lesson_id>/complete', type='http',
        auth='user', methods=['POST'], csrf=False,
        peran=['member'], scope=['akademi'],
    )
    def lesson_complete(self, lesson_id):
        user = _current_user()
        if not user:
            return _unauthorized()
        lesson, error = _find('slide.slide', lesson_id, 'Pelajaran')
        if error:
            return error
        if not lesson.active or lesson.is_category or not lesson.channel_id:
            return json_error(404, 'Pelajaran tidak ditemukan.')
        gate = _gate_check(user_id=user.id, course_id=lesson.channel_id.id,
                           lesson_id=lesson.id)
        if gate['hard']:
            return _gate_error(gate)
        partner_id = _partner_ids_for(user)
        if not partner_id:
            return json_error(403, 'Akun tidak terhubung ke partner.')
        model = request.env['slide.slide.partner'].sudo()
        domain = [
            ('slide_id', '=', lesson.id),
            ('partner_id', '=', partner_id),
            ('channel_id', '=', lesson.channel_id.id),
        ]
        row = model.search(domain, limit=1)
        values = {'completed': True}
        if 'quiz_score' in model._fields:
            score = _best_score(user.id, lesson.id)
            if score is not None:
                values['quiz_score'] = score
        try:
            if row:
                row.write(values)
            else:
                values.update({
                    'slide_id': lesson.id,
                    'partner_id': partner_id,
                    'channel_id': lesson.channel_id.id,
                })
                model.create(values)
        except Exception:
            _logger.warning('Gagal menandai lesson selesai', exc_info=True)
            return json_error(503, 'Penyimpanan progres gagal.')

        publish_enabled = request.env['ir.config_parameter'].sudo().get_bool(
            'namlah.akademi.publish_enabled', False)
        can_publish = bool(_call_model(
            'akademi.gate', 'can_publish',
            record_or_course=lesson.channel_id,
            course_id=lesson.channel_id.id,
        ))
        certificate_ready = bool(_call_model(
            'akademi.gate', 'certificate_ready',
            user_id=user.id, course_id=lesson.channel_id.id,
            partner_id=partner_id,
        ))
        certificate_url = None
        if publish_enabled and can_publish and certificate_ready:
            certificate_url = '/akademi/sertifikat/%s' % lesson.channel_id.id
        return json_ok({
            'completed': True,
            'completion_rate': _completion_rate(lesson.channel_id, partner_id),
            'certificate_url': certificate_url,
        })

    # --------------------------------------------------------------- "me"
    @namlah_route(
        '/api/akademi/v1/me/progress', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def me_progress(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        partner_id = _partner_ids_for(user)
        model = request.env['slide.slide.partner'].sudo()
        rows = model.search([('partner_id', '=', partner_id)]) if partner_id else model
        by_course = {}
        for row in rows:
            if not row.channel_id:
                continue
            bucket = by_course.setdefault(row.channel_id.id, {'done': 0, 'total': 0})
            bucket['total'] += 1
            if row.completed:
                bucket['done'] += 1
        courses = []
        total_done = 0
        total_slides = 0
        for course_id, bucket in by_course.items():
            course = request.env['slide.channel'].sudo().browse(course_id).exists()
            rate = _completion_rate(course, partner_id) if course else 0.0
            total_done += bucket['done']
            total_slides += bucket['total']
            courses.append({
                'course_id': course_id,
                'code': _course_code(course) if course else '',
                'name': course.name if course else '',
                'completed': bucket['done'],
                'total': bucket['total'],
                'completion_rate': rate,
                'progress': rate,
            })
        overall = round(100.0 * total_done / total_slides, 2) if total_slides else 0.0
        return json_ok({
            'user_id': user.id,
            'partner_id': partner_id,
            'courses': courses,
            'completed': total_done,
            'total': total_slides,
            'completion_rate': overall,
        })

    @namlah_route(
        '/api/akademi/v1/me/mastery', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def me_mastery(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        items = []
        if 'akademi.mastery' in request.env:
            model = request.env['akademi.mastery'].sudo()
            fields_map = model._fields
            rows = model.search([('user_id', '=', user.id)])
            for row in rows:
                course = _field(row, ('course_id',), None)
                items.append({
                    'course_id': course.id if course else None,
                    'course_code': _course_code(course) if course else '',
                    'concept': str(_field(row, ('concept',), '') or ''),
                    'mastery': float(_field(row, ('mastery',), 0.0) or 0.0),
                    'ease_factor': float(_field(row, ('ease_factor',), 2.5) or 2.5),
                    'interval_days': int(_field(row, ('interval_days',), 0) or 0),
                    'next_review_at': fields.Datetime.to_string(row.next_review_at)
                    if 'next_review_at' in fields_map and row.next_review_at else None,
                    'last_review_at': fields.Datetime.to_string(row.last_review_at)
                    if 'last_review_at' in fields_map and row.last_review_at else None,
                    'provisional': bool(_field(row, ('provisional',), False)),
                    'source': str(_field(row, ('source',), '') or ''),
                    'review_only': bool(_field(row, ('review_only',), False)),
                })
        return json_ok({'user_id': user.id, 'mastery': items, 'total': len(items)})

    # --------------------------------------------------------------- forum
    @namlah_route(
        '/api/akademi/v1/forum/threads', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def forum_threads_list(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        forum_id = _forum_id(request.env)
        if not forum_id:
            return json_error(404, 'Forum Akademi Diskusi tidak ditemukan.')
        page = _page()
        domain = [
            ('forum_id', '=', forum_id),
            ('state', '=', 'active'),
            ('parent_id', '=', False),
        ]
        model = request.env['forum.post'].sudo()
        total = model.search_count(domain)
        rows = model.search(
            domain, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE,
            order='create_date desc, id desc')
        return json_ok({
            'threads': [_forum_payload(row) for row in rows],
            'total': total,
            'page': page,
        })

    @namlah_route(
        '/api/akademi/v1/forum/threads', type='http', auth='user',
        methods=['POST'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def forum_threads_create(self):
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa objek JSON.')
        post, error = _create_forum_post(body)
        if error:
            return error
        return _post_created_response(post)

    @namlah_route(
        '/api/akademi/v1/forum/posts', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def forum_posts_list(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        forum_id = _forum_id(request.env)
        if not forum_id:
            return json_error(404, 'Forum Akademi Diskusi tidak ditemukan.')
        args = request.httprequest.args
        domain = [('forum_id', '=', forum_id), ('state', '=', 'active')]
        parent_raw = args.get('parent_id') or args.get('thread_id') or args.get('parentId')
        if parent_raw:
            try:
                domain.append(('parent_id', '=', int(parent_raw)))
            except (TypeError, ValueError):
                return json_error(400, 'parent_id tidak valid.')
        page = _page()
        model = request.env['forum.post'].sudo()
        total = model.search_count(domain)
        rows = model.search(
            domain, limit=PAGE_SIZE, offset=(page - 1) * PAGE_SIZE,
            order='create_date asc, id asc')
        return json_ok({
            'posts': [_forum_payload(row) for row in rows],
            'total': total,
            'page': page,
        })

    @namlah_route(
        '/api/akademi/v1/forum/posts', type='http', auth='user',
        methods=['POST'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def forum_posts_create(self):
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa objek JSON.')
        parent_id = body.get('parent_id', body.get('parentId'))
        if parent_id in ('', None):
            parent_id = None
        else:
            try:
                parent_id = int(parent_id)
            except (TypeError, ValueError):
                return json_error(400, 'parent_id tidak valid.')
        post, error = _create_forum_post(body, parent_id=parent_id)
        if error:
            return error
        return _post_created_response(post)

    # --------------------------------------------------------- diagnostics
    @namlah_route(
        '/api/akademi/v1/diagnostics/placement', type='http', auth='user',
        methods=['POST'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def diagnostics_placement(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        body = read_json_body()
        if not isinstance(body, dict):
            return json_error(400, 'Body harus berupa objek JSON.')
        answers = body.get('answers', body.get('jawaban'))
        if answers is None:
            answers = body
        if not isinstance(answers, (list, tuple, dict)):
            return json_error(400, 'answers wajib berupa larik atau objek.')
        attempt_uuid = str(body.get('attempt_uuid') or '').strip()
        if not UUID4_RE.fullmatch(attempt_uuid):
            attempt_uuid = str(uuid.uuid4())
        result = _call_model(
            'akademi.gate', 'placement',
            user_id=user.id, partner_id=_partner_ids_for(user),
            answers=answers, attempt_uuid=attempt_uuid,
            course_id=body.get('course_id'),
        )
        if not isinstance(result, dict):
            return json_error(503, 'Layanan penempatan belum tersedia.')
        placement = result.get('placement')
        estimates = result.get('mastery_estimates', [])
        if estimates is None:
            estimates = []
        return json_ok({
            'attempt_uuid': str(result.get('attempt_uuid') or attempt_uuid),
            'placement': _jsonable(placement),
            'skip': _jsonable(result.get('skip') or []) or [],
            'mastery_estimates': _jsonable(estimates),
            'hard_gate': bool(result.get('hard_gate')),
            'remediation': _jsonable(result.get('remediation') or []) or [],
        })

    @namlah_route(
        '/api/akademi/v1/remediation/recommendations', type='http', auth='user',
        methods=['GET'], csrf=False, peran=['member'], scope=['akademi'],
    )
    def remediation_recommendations(self):
        user = _current_user()
        if not user:
            return _unauthorized()
        args = request.httprequest.args
        course_id = None
        if args.get('course_id'):
            try:
                course_id = int(args['course_id'])
            except (TypeError, ValueError):
                return json_error(400, 'course_id tidak valid.')
            course = request.env['slide.channel'].sudo().browse(course_id).exists()
            if not course:
                return json_error(404, 'Course tidak ditemukan.')
        concept = (args.get('concept') or '').strip()
        result = _call_model(
            'akademi.gate', 'recommendations',
            user_id=user.id, partner_id=_partner_ids_for(user),
            course_id=course_id, concept=concept,
        )
        if result is None:
            result = []
        if isinstance(result, dict):
            result = result.get('recommendations') or result.get('remediation') or []
        return json_ok({'recommendations': _jsonable(result) or []})


# ------------------------------------------------------- helper attempt

def _check_answer(problem, answer_payload, answer_text):
    """Jalankan pemeriksaan server-only pada akademi.problem."""
    result = None
    try:
        result = problem.check_answer(answer_text)
    except TypeError:
        try:
            result = problem.check_answer(answer_payload)
        except Exception:
            result = None
    except Exception:
        _logger.warning('check_answer gagal pada soal %s', problem.id, exc_info=True)
    checked = {
        'correct': False,
        'score': 0.0,
        'reason': '',
        'near': False,
        'feedback_html': '',
        'next_action': '',
        'category': '',
    }
    parsed = result
    if isinstance(parsed, str):
        parsed = _json_loads(parsed, {})
    if isinstance(parsed, (tuple, list)):
        parts = list(parsed)
        parsed = {
            'correct': parts[0] if parts else False,
            'score': parts[1] if len(parts) > 1 else 0.0,
            'reason': parts[2] if len(parts) > 2 else '',
        }
    if not isinstance(parsed, dict):
        parsed = {'correct': bool(parsed)}
    checked['correct'] = bool(parsed.get('correct', parsed.get('is_correct', False)))
    try:
        checked['score'] = float(parsed.get(
            'score', 1.0 if checked['correct'] else 0.0))
    except (TypeError, ValueError):
        checked['score'] = 0.0
    checked['score'] = min(1.0, max(0.0, checked['score']))
    feedback = _json_loads(parsed.get('feedback_json') or parsed.get('feedback'), {})
    if not isinstance(feedback, dict):
        feedback = {}
    category = str(parsed.get('category') or feedback.get('category') or '')
    checked['category'] = category
    checked['reason'] = str(
        parsed.get('reason') or parsed.get('status') or
        feedback.get('reason') or feedback.get('alasan') or category)
    checked['near'] = bool(parsed.get('near')) or category in (
        'near', 'wrong_unit', 'wrong_sign') or checked['reason'].lower() in (
        'near', 'wrong_unit', 'wrong_sign', 'hampir')
    checked['feedback_html'] = str(
        parsed.get('feedback_html') or parsed.get('explanation_html') or
        feedback.get('html') or '')
    checked['next_action'] = str(feedback.get('next') or feedback.get('next_action') or
                                 feedback.get('action') or feedback.get('langkah') or '')
    return checked


def _build_feedback(problem, checked, correct, recommendations=None):
    """Susun umpan balik reason-first: reason, evidence, correction, result, next."""
    feedback_map = _json_loads(_field(problem, ('feedback_map_json',), ''), {}) or {}
    category = checked.get('category') or ''
    aliases = {
        'near': 'unit_error',
        'wrong_unit': 'unit_error',
        'wrong_sign': 'unit_error',
        'wrong_concept': 'concept_confusion',
        'skip': 'concept_confusion',
    }
    entry = {}
    if isinstance(feedback_map, dict):
        candidate = (feedback_map.get(category) or
                     feedback_map.get(aliases.get(category, '')) or
                     feedback_map.get(checked.get('reason')))
        if isinstance(candidate, dict):
            entry = candidate
        elif isinstance(candidate, str):
            entry = {'reason': candidate}
    reason_text = str(entry.get('reason') or checked.get('reason') or
                      ('Benar. Jawabanmu sudah tepat.' if correct else
                       'Belum tepat. Periksa kembali langkah dan satuannya.'))
    steps = _explanation_steps(problem)
    sections = {
        'reason': reason_text,
        'evidence': str(entry.get('evidence') or ''),
        'correction': str(entry.get('correction') or entry.get('rationale') or
                          (steps[0] if steps else '')),
        'result': str(entry.get('result') or
                      ('Jawaban benar.' if correct else 'Jawaban belum tepat.')),
        'next': str(entry.get('next') or entry.get('next_step') or
                    checked.get('next_action') or ''),
    }
    labels = {
        'reason': 'Alasan',
        'evidence': 'Bukti',
        'correction': 'Perbaikan',
        'result': 'Hasil',
        'next': 'Langkah berikutnya',
    }
    parts = ['<div class="akademi-feedback" aria-live="polite">']
    for key in FEEDBACK_ORDER:
        value = sections.get(key) or ''
        parts.append('<p class="akademi-feedback-%s"><strong>%s:</strong> %s</p>' % (
            key, labels[key], html_lib.escape(value)))
    parts.append('</div>')
    payload = dict(sections)
    payload['feedback_html'] = _sanitize(''.join(parts))
    payload['recommendations'] = _jsonable(recommendations) or []
    return payload


def _attempt_response(attempt):
    """Rekonstruksi respons lama persis dari baris attempt tersimpan."""
    feedback = _json_loads(_field(attempt, ('feedback_json',), ''), {}) or {}
    if not isinstance(feedback, dict):
        feedback = {}
    ordered = {}
    for key in FEEDBACK_ORDER:
        ordered[key] = str(feedback.get(key) or '')
    html = feedback.get('feedback_html')
    if not html:
        parts = ['<div class="akademi-feedback" aria-live="polite">']
        for key in FEEDBACK_ORDER:
            parts.append('<p class="akademi-feedback-%s">%s</p>' % (
                key, html_lib.escape(ordered[key])))
        parts.append('</div>')
        html = ''.join(parts)
    steps = _jsonable(feedback.get('explanation_steps') or []) or []
    recommendations = _jsonable(feedback.get('recommendations') or []) or []
    return {
        'correct': bool(_field(attempt, ('is_correct',), False)),
        'score': float(_field(attempt, ('score',), 0.0) or 0.0),
        'feedback_html': _sanitize(str(html)),
        'karma_awarded': int(_field(attempt, ('karma_awarded',), 0) or 0),
        'mastery_delta': float(_field(attempt, ('mastery_delta',), 0.0) or 0.0),
        'feedback': ordered,
        'explanation_steps': steps if isinstance(steps, list) else [steps],
        'recommendations': (recommendations if isinstance(recommendations, list)
                            else [recommendations]),
    }


def _tracking_gain(row):
    """Baca delta karma dari tracking, termasuk bentuk old_value/new_value."""
    fields_map = getattr(row, '_fields', {})
    for key in ('gain', 'change', 'delta'):
        if key in fields_map and row[key] not in (False, None):
            return int(row[key] or 0)
    old_value = int(row.old_value or 0) if 'old_value' in fields_map else 0
    new_value = int(row.new_value or 0) if 'new_value' in fields_map else old_value
    return new_value - old_value


def _karma_used_today(user_id):
    if 'gamification.karma.tracking' not in request.env:
        return 0
    model = request.env['gamification.karma.tracking'].sudo()
    fields_map = model._fields
    date_field = 'tracking_date' if 'tracking_date' in fields_map else 'create_date'
    today = datetime.combine(fields.Datetime.now().date(), time.min)
    rows = model.search([
        ('user_id', '=', user_id),
        (date_field, '>=', fields.Datetime.to_string(today)),
    ])
    return sum(max(0, _tracking_gain(row)) for row in rows)


def _award_karma(user_id, wanted, attempt_uuid=None):
    """Satu tracking karma untuk satu attempt unik; karma mengikuti tracking."""
    if 'gamification.karma.tracking' not in request.env:
        return 0
    user = request.env['res.users'].sudo().browse(user_id).exists()
    if not user:
        return 0
    current = int(user.karma or 0)
    wanted = int(wanted or 0)
    if wanted > 0:
        remaining = max(0, KARMA_DAILY_CAP - _karma_used_today(user_id))
        wanted = min(wanted, remaining)
    target = max(0, current + wanted)
    granted = target - current

    model = request.env['gamification.karma.tracking'].sudo()
    fields_map = model._fields
    origin = 'akademi.attempt,%s' % (attempt_uuid or 'tanpa-uuid')
    if attempt_uuid:
        domain = [('user_id', '=', user.id)]
        if 'origin_ref' in fields_map:
            domain.append(('origin_ref', '=', origin))
        elif 'reason' in fields_map:
            domain.append(('reason', 'ilike', attempt_uuid))
        existing = model.search(domain, limit=1)
        if existing:
            return _tracking_gain(existing)

    values = {
        'user_id': user.id,
        'reason': 'Akademi: attempt %s (%+d karma)' % (attempt_uuid or '-', granted),
    }
    if 'old_value' in fields_map:
        values['old_value'] = current
    if 'new_value' in fields_map:
        values['new_value'] = target
    for key in ('gain', 'change', 'delta'):
        if key in fields_map:
            values[key] = granted
            break
    if 'origin_ref' in fields_map:
        values['origin_ref'] = origin
    try:
        tracking = model.create(values)
    except Exception:
        _logger.warning('Gagal menulis tracking karma untuk user %s', user_id,
                        exc_info=True)
        return 0
    if hasattr(user, 'invalidate_recordset'):
        user.invalidate_recordset([
            key for key in ('karma', 'karma_tracking_ids') if key in user._fields
        ])
    karma_field = user._fields.get('karma')
    if karma_field is not None and not getattr(karma_field, 'computed', False):
        try:
            user.write({'karma': target})
        except Exception:
            _logger.warning('Gagal menyinkronkan karma Odoo untuk user %s', user_id,
                            exc_info=True)
    return _tracking_gain(tracking) or granted


def _best_score(user_id, lesson_id):
    if 'akademi.attempt' not in request.env:
        return None
    model = request.env['akademi.attempt'].sudo()
    fields_map = model._fields
    domain = [('user_id', '=', user_id)]
    if 'problem_id' in fields_map:
        domain.append(('problem_id.slide_id', '=', lesson_id))
    rows = model.search(domain)
    scores = [float(row.score) for row in rows
              if 'score' in fields_map and row.score is not False]
    return max(scores) if scores else None
