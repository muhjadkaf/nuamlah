"""Model soal akademi dengan koreksi server-only.

Kunci jawaban hanya boleh dibaca oleh guru/admin. Metode ``check_answer``
mengembalikan umpan balik reason-first tanpa pernah menyertakan kunci mentah.
"""
import json

from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

PROBLEM_TYPES = (
    'mcq',
    'numeric_unit',
    'direction',
    'order',
    'select_two',
    'find_error',
    'short_reasoning',
    'sim_param',
)

FEEDBACK_KEYS = (
    'correct',
    'near',
    'wrong_unit',
    'wrong_sign',
    'wrong_concept',
    'skip',
)

# V·A dan V·A·s hanya catatan pembahasan, bukan kunci satuan.
_POWER_NOTES = {'v·a', 'va', 'v*a', 'volt ampere', 'volt-ampere'}
_ENERGY_NOTES = {'v·a·s', 'vas', 'v*a*s', 'watt second', 'watt-second', 'w·s'}

_DEFAULT_REASONS = {
    'correct': 'Alasanmu sudah mengikuti prinsipnya dan hasil akhirnya cocok.',
    'near': 'Penalaranmu sudah dekat. Periksa satu langkah terakhir sebelum menetapkan hasil.',
    'wrong_unit': 'Besarnya mendekati, tetapi satuan akhir belum sesuai konvensi soal.',
    'wrong_sign': 'Besarnya sudah tepat; arah atau tanda jawaban perlu dibalik.',
    'wrong_concept': 'Prinsip yang dipakai belum tepat. Kembali ke ide utama pada lesson ini.',
    'skip': 'Soal dilewati. Pembahasan tersedia untuk menutup celah ini.',
}

_SAFE_FEEDBACK_FIELDS = (
    'reason', 'alasan', 'title', 'judul', 'next', 'next_action',
    'action', 'langkah', 'hint', 'petunjuk',
)

_OPPOSITES = {
    'atas': 'bawah',
    'bawah': 'atas',
    'naik': 'turun',
    'turun': 'naik',
    'kanan': 'kiri',
    'kiri': 'kanan',
    'masuk bidang': 'keluar bidang',
    'keluar bidang': 'masuk bidang',
    'ke dalam': 'ke luar',
    'ke luar': 'ke dalam',
    'ccw': 'cw',
    'cw': 'ccw',
    'berlawanan jarum jam': 'searah jarum jam',
    'searah jarum jam': 'berlawanan jarum jam',
    'q ke p': 'p ke q',
    'p ke q': 'q ke p',
    'q→p': 'p→q',
    'p→q': 'q→p',
}


def _load_json(raw, fallback):
    """Baca JSON dari Text field; kembalikan ``fallback`` bila kosong."""
    if raw in (False, None, ''):
        return fallback
    if isinstance(raw, (dict, list)):
        return raw
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8')
    try:
        return json.loads(raw)
    except (TypeError, ValueError):
        raise UserError(_('Data JSON pada soal tidak sah. Periksa format JSON.')) from None


def _pick(mapping, *names, **kwargs):
    default = kwargs.get('default')
    if not isinstance(mapping, dict):
        return default
    for name in names:
        value = mapping.get(name)
        if value not in (None, ''):
            return value
    return default


def _norm(value):
    """Normalisasi teks untuk perbandingan jawaban."""
    if value is None:
        return ''
    return str(value).strip().casefold()


def _norm_unit(value):
    unit = _norm(value)
    unit = unit.replace('·', '*').replace(' ', '')
    aliases = {
        'watt': 'w', 'watts': 'w',
        'joule': 'j', 'joules': 'j', 'nm': 'j',
    }
    return aliases.get(unit, unit)


def _is_note_unit(unit):
    return unit in _POWER_NOTES or unit in _ENERGY_NOTES


def _as_list(value):
    if value in (None, ''):
        return []
    if isinstance(value, (list, tuple)):
        return list(value)
    return [value]


def _unwrap_answer(answer):
    """Rapikan envelope API ``{'answer': ..., 'hint_level': ...}``."""
    if not isinstance(answer, dict) or 'answer' not in answer:
        return answer
    outer = dict(answer)
    inner = outer.pop('answer')
    if isinstance(inner, dict):
        merged = dict(inner)
        for key, value in outer.items():
            merged.setdefault(key, value)
        return merged
    return dict({'value': inner}, **outer)


def _tolerance(key):
    """Kembalikan (abs_tol, rel_tol) dari kunci jawaban numerik."""
    raw = key.get('tolerance', 1e-6)
    if raw in (None, ''):
        raw = 1e-6
    try:
        if isinstance(raw, dict):
            abs_tol = float(_pick(raw, 'abs', 'absolute', 'abs_tol', default=0.0) or 0.0)
            rel_tol = float(_pick(raw, 'rel', 'relative', 'rel_tol', default=1e-6) or 1e-6)
        elif isinstance(raw, (list, tuple)) and len(raw) == 2:
            abs_tol, rel_tol = float(raw[0] or 0.0), float(raw[1] or 1e-6)
        else:
            abs_tol, rel_tol = 0.0, abs(float(raw))
    except (TypeError, ValueError):
        raise UserError(_('Toleransi kunci jawaban tidak sah.')) from None
    return abs(abs_tol), abs(rel_tol)


class AkademiProblem(models.Model):
    _name = 'akademi.problem'
    _description = 'Soal Akademi'
    _order = 'code'

    name = fields.Char(string='Judul Soal', size=255, required=True)
    code = fields.Char(string='Kode Soal', size=32, required=True, index=True)
    slide_id = fields.Many2one('slide.slide', string='Lesson', index=True, ondelete='set null')
    course_id = fields.Many2one(
        'slide.channel', string='Course', related='slide_id.channel_id',
        store=True, readonly=True, index=True)
    concept = fields.Char(string='Konsep', size=64, required=True, index=True)
    home_course_id = fields.Many2one(
        'slide.channel', string='Course Pemilik Mastery', index=True, ondelete='set null')
    review_only = fields.Boolean(string='Hanya Ulang', default=False)
    type = fields.Selection(
        [(value, value.replace('_', ' ').title()) for value in PROBLEM_TYPES],
        string='Tipe Soal', required=True, default='mcq', index=True)
    stem_html = fields.Html(string='Pertanyaan', required=True, sanitize=True)
    choices_json = fields.Text(string='Opsi Jawaban')
    answer_key_json = fields.Text(
        string='Kunci Jawaban (server-only)',
        groups="akademi.group_teacher,base.group_system", copy=False)
    explanation_html = fields.Html(string='Pembahasan', sanitize=True)
    feedback_map_json = fields.Text(string='Peta Umpan Balik')
    hints_json = fields.Text(string='Tangga Petunjuk')
    difficulty = fields.Integer(string='Kesulitan', default=2)
    variant_seed = fields.Char(string='Seed Varian', size=64, index=True)
    prerequisites_json = fields.Text(string='Prasyarat Soal')
    mastery_weight = fields.Float(string='Bobot Mastery', default=1.0)
    template_version = fields.Char(string='Versi Template', size=16, default='1.0.0')
    unit = fields.Char(string='Satuan Tampil', size=32)
    active = fields.Boolean(string='Aktif', default=True, index=True)

    _code_uniq = models.Constraint('unique(code)', 'Kode soal sudah digunakan.')
    _variant_seed_uniq = models.Constraint(
        'unique(variant_seed)', 'Seed varian sudah digunakan.')

    @api.constrains('type')
    def _check_type(self):
        for rec in self:
            if rec.type not in PROBLEM_TYPES:
                raise ValidationError(
                    _('Tipe soal "%(value)s" tidak dikenal. Pilih salah satu dari delapan tipe kanonik.',
                      value=rec.type))

    @api.constrains('difficulty')
    def _check_difficulty(self):
        for rec in self:
            if not 1 <= rec.difficulty <= 5:
                raise ValidationError(_('Tingkat kesulitan harus berupa bilangan 1 sampai 5.'))

    @api.constrains('template_version')
    def _check_template_version(self):
        for rec in self:
            if rec.template_version != '1.0.0':
                raise ValidationError(_('Template hanya boleh memakai versi 1.0.0.'))

    @api.constrains('mastery_weight')
    def _check_mastery_weight(self):
        for rec in self:
            if not 0.5 <= rec.mastery_weight <= 2.0:
                raise ValidationError(_('Bobot mastery harus berada antara 0.5 dan 2.0.'))

    def _answer_context(self, answer):
        """Ambil konteks hint/attempt tanpa memasukkan kunci jawaban."""
        hint_level = _pick(answer, 'hint_level', 'hint', default=0)
        attempt_no = _pick(answer, 'attempt', 'attempt_no', default=1)
        try:
            hint_level = max(0, min(3, int(hint_level or 0)))
            attempt_no = max(1, int(attempt_no or 1))
        except (TypeError, ValueError):
            hint_level, attempt_no = 0, 1
        if attempt_no > 1 and hint_level == 0:
            hint_level = 1
        saw_explanation = bool(_pick(
            answer, 'saw_explanation', 'explanation_seen', default=False))
        return hint_level, saw_explanation

    def _score_for(self, answer, is_correct):
        if not is_correct:
            return 0.0
        hint_level, saw_explanation = self._answer_context(answer)
        if saw_explanation or hint_level >= 3:
            return 0.3
        return {0: 1.0, 1: 0.7, 2: 0.5}.get(hint_level, 0.3)

    def _feedback_payload(self, category, score):
        feedback_map = _load_json(self.feedback_map_json, {})
        entry = {}
        if isinstance(feedback_map, dict) and isinstance(feedback_map.get(category), dict):
            entry = feedback_map[category]
        elif isinstance(feedback_map, dict) and isinstance(feedback_map.get(category), str):
            entry = {'reason': feedback_map[category]}
        payload = {'category': category}
        for field_name in _SAFE_FEEDBACK_FIELDS:
            if isinstance(entry, dict) and entry.get(field_name) not in (None, ''):
                payload[field_name] = entry[field_name]
        payload.setdefault('reason', _DEFAULT_REASONS.get(category, _DEFAULT_REASONS['wrong_concept']))
        payload['score'] = score
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)

    def _check_numeric(self, answer, key):
        raw_value = _pick(answer, 'value', 'answer', 'number', 'nilai')
        raw_unit = _pick(answer, 'unit', 'satuan', default=self.unit or '')
        if isinstance(raw_value, dict):
            raw_unit = _pick(raw_value, 'unit', 'satuan', default=raw_unit)
            raw_value = _pick(raw_value, 'value', 'answer', 'number')
        if raw_value is None:
            raw_value = answer if not isinstance(answer, dict) else None
        try:
            given = float(str(raw_value).replace(',', '.'))
            expected = float(str(key.get('value', key.get('answer'))).replace(',', '.'))
        except (TypeError, ValueError):
            return 'wrong_concept', False
        expected_unit = _norm_unit(key.get('unit') or self.unit or '')
        given_unit = _norm_unit(raw_unit)
        if expected_unit:
            if _norm(raw_unit) in _POWER_NOTES or _norm(raw_unit) in _ENERGY_NOTES:
                return 'wrong_unit', False
            if given_unit != expected_unit:
                return 'wrong_unit', False
        abs_tol, rel_tol = _tolerance(key)
        limit = max(abs_tol, rel_tol * abs(expected))
        if abs(given - expected) <= limit:
            return 'correct', True
        if given * expected < 0:
            return 'wrong_sign', False
        if abs(given - expected) <= max(limit * 3, 1e-9):
            return 'near', False
        return 'wrong_concept', False

    def _check_direction(self, answer, key):
        expected = _norm(_pick(key, 'direction', 'value', 'answer'))
        given = _norm(_pick(answer, 'direction', 'value', 'answer', 'key'))
        if not given or not expected:
            return 'wrong_concept', False
        if given == expected:
            return 'correct', True
        if _OPPOSITES.get(given) == expected:
            return 'wrong_sign', False
        return 'wrong_concept', False

    def _check_choice(self, answer, key, many=False):
        expected_raw = _pick(key, 'value', 'answers', 'keys', 'answer')
        given_raw = _pick(answer, 'value', 'answers', 'selected', 'answer', 'key')
        if isinstance(given_raw, dict):
            given_raw = _pick(given_raw, 'value', 'answers', 'selected', 'key')
        expected = [_norm(item) for item in _as_list(expected_raw) if item not in (None, '')]
        given = [_norm(item) for item in _as_list(given_raw) if item not in (None, '')]
        if many:
            if not expected or len(given) != 2:
                return 'wrong_concept', False
            if set(given) == set(expected):
                return 'correct', True
            if set(given) & set(expected):
                return 'near', False
            return 'wrong_concept', False
        if not expected or not given:
            return 'wrong_concept', False
        if given[0] == expected[0]:
            return 'correct', True
        if len(expected) == len(given) == 1 and not many:
            return 'wrong_concept', False
        return 'wrong_concept', False

    def _check_order(self, answer, key):
        expected = [_norm(item) for item in _as_list(_pick(key, 'value', 'order', 'answer'))]
        given = [_norm(item) for item in _as_list(_pick(answer, 'value', 'order', 'answer', 'items'))]
        if not expected or len(given) != len(expected):
            return 'wrong_concept', False
        if given == expected:
            return 'correct', True
        if set(given) == set(expected):
            return 'near', False
        return 'wrong_concept', False

    def _check_find_error(self, answer, key):
        expected = _norm(_pick(key, 'value', 'line', 'line_id', 'answer'))
        given = _norm(_pick(answer, 'value', 'line', 'line_id', 'answer', 'key'))
        if not expected or not given:
            return 'wrong_concept', False
        return ('correct', True) if given == expected else ('wrong_concept', False)

    def _check_short_reasoning(self, answer, key):
        text = _norm(_pick(answer, 'text', 'reasoning', 'answer', 'value'))
        keywords = [_norm(word) for word in _as_list(
            _pick(key, 'rubric_keywords', 'keywords', 'value'))]
        if not text:
            return 'skip', False
        if not keywords:
            return 'near', False
        matched = sum(1 for word in keywords if word and word in text)
        if matched == len(keywords):
            return 'correct', True
        if matched * 2 >= len(keywords):
            return 'near', False
        return 'wrong_concept', False

    def check_answer(self, answer_json):
        """Koreksi jawaban di sisi server.

        Dipanggil oleh controller/layanan sebagai helper koreksi server-side.
        Kunci dibaca dengan hak administrator di dalam metode ini, tetapi hasil
        hanya memuat skor, status benar, dan umpan balik; kunci mentah tidak
        pernah dikembalikan. Pembatasan jumlah attempt tetap menjadi tanggung
        jawaban lapisan API.
        """
        self.ensure_one()
        answer = _unwrap_answer(_load_json(answer_json, {}))
        key = _load_json(self.sudo().answer_key_json, {})
        if not isinstance(key, dict):
            raise UserError(_('Kunci jawaban soal belum sah.'))
        if not isinstance(answer, dict):
            answer = {'value': answer}
        skipped = (
            answer.get('skip') is True or answer.get('skipped') is True
            or _norm(_pick(answer, 'value', 'answer')) in {'skip', 'lewati'}
        )
        if skipped:
            category, is_correct = 'skip', False
        elif self.type in ('numeric_unit', 'sim_param'):
            category, is_correct = self._check_numeric(answer, key)
        elif self.type == 'direction':
            category, is_correct = self._check_direction(answer, key)
        elif self.type == 'mcq':
            category, is_correct = self._check_choice(answer, key)
        elif self.type == 'select_two':
            category, is_correct = self._check_choice(answer, key, many=True)
        elif self.type == 'order':
            category, is_correct = self._check_order(answer, key)
        elif self.type == 'find_error':
            category, is_correct = self._check_find_error(answer, key)
        elif self.type == 'short_reasoning':
            category, is_correct = self._check_short_reasoning(answer, key)
        else:
            raise UserError(_('Tipe soal tidak didukung oleh koreksi otomatis.'))
        score = self._score_for(answer, is_correct)
        if self.type == 'short_reasoning' and is_correct:
            # Skor akhir menunggu peninjauan guru terhadap rubric keyword.
            score = min(score, 0.5)
        return {
            'score': score,
            'is_correct': bool(is_correct),
            'feedback_json': self._feedback_payload(category, score),
        }
