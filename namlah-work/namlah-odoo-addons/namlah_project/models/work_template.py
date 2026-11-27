"""Katalog template program kerja Sarang Semut (pusat, bukan milik koperasi)."""

from odoo import fields, models


class NamlahWorkTemplate(models.Model):
    """Cetakan program kerja yang disediakan platform.

    Bukan `project.*`: ini katalog referensi. Koperasi hanya membaca dan
    memilih; penulisan hanya oleh platform (grup sistem). Hasil pemakaian
    template dibuat sebagai `project.task` lewat Service API `namlah_project`.
    """

    _name = 'x_namlah.work.template'
    _description = 'Template Program Kerja Sarang Semut'
    _order = 'x_sequence, id'

    x_code = fields.Char(string='Kode Template', required=True, index=True)
    x_name = fields.Char(string='Nama Program', required=True)
    # Menu superapp yang memakai template ini. '*' = template umum lintas menu.
    # Guard mutasi namlah_api menolak perubahan data bila menu tidak punya
    # template aktif dengan menuCode ini (atau template umum '*').
    x_menu_code = fields.Char(string='Kode Menu', index=True, default='*')
    x_metadata = fields.Text(
        string='Metadata',
        help='JSON metadata (versi SOP, KPI, SLA, referensi dokumen).',
    )
    x_require_active_task = fields.Boolean(
        string='Wajib Tugas Aktif', default=False,
        help='Pelaksanaan lapangan baru boleh bila actor punya tugas aktif dari template ini.',
    )
    x_kind = fields.Selection(
        [('aktivitas', 'Aktivitas'), ('misi', 'Misi')],
        string='Jenis Hasil', default='aktivitas', required=True, index=True,
    )
    # Beberapa role dipisah koma untuk template misi → satu task per role.
    x_role_code = fields.Char(string='Role Default', help='Daftar role dipisah koma.')
    x_step_codes = fields.Char(string='Kode Step Awal', help='Daftar stepCode dipisah koma.')
    x_required_proof = fields.Char(string='Status Proof Awal')
    x_sop = fields.Text(string='Rujukan SOP')
    x_sequence = fields.Integer(string='Urutan', default=10)
    x_active = fields.Boolean(string='Aktif', default=True)
    x_platform_owned = fields.Boolean(string='Milik Platform', default=True)
