from odoo import fields, models


class PabiProjectProject(models.Model):
    """Metadata dokumen PROKERCAB pada project (wadah aktivitas koloni)."""

    _inherit = 'project.project'

    x_pabi_doc_code = fields.Char(
        string='Kode Dokumen Proker', index=True,
        help='Kode unik dokumen PROGRAM KERJA CABANG, mis. PROKERCAB-JEMBER-2025-2030.')
    x_pabi_doc_title = fields.Char(string='Judul Dokumen Proker')
    x_pabi_organization = fields.Char(string='Pimpinan Cabang')
    x_pabi_period = fields.Char(string='Periode')


class PabiProjectTask(models.Model):
    """Struktur Departemen → Program → Keluaran/Manfaat pada aktivitas koloni."""

    _inherit = 'project.task'

    x_pabi_kind = fields.Selection(
        selection=[
            ('department', 'Departemen'),
            ('program', 'Program'),
            ('output', 'Keluaran (Output)'),
            ('outcome', 'Manfaat (Outcome)'),
        ],
        string='Jenis Proker', default='program', index=True,
    )
    x_pabi_code = fields.Char(string='Kode Proker', index=True)
    x_pabi_department = fields.Char(string='Departemen')
    x_pabi_output = fields.Text(string='Keluaran (Output)')
    x_pabi_outcome = fields.Text(string='Manfaat (Outcome)')
    x_pabi_source_text = fields.Text(
        string='Teks Sumber',
        help='Kutipan asli dari dokumen PROKERCAB yang menjadi sumber aktivitas ini.')
