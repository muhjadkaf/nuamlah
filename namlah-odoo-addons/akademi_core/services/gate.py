"""Layanan gate akademi Namlah.

File ini dimiliki oleh agen gate. Seluruh aturan di sini bersifat server-side:
gate tidak pernah mengubah enrolment, member_status, sertifikat, atau mastery
secara permanen. Penempatan diagnostik hanya menghasilkan estimasi provisional.
"""

import re
import uuid
from datetime import datetime, timedelta

from odoo import api, fields, models


KODE_COURSE = ("SCI-00", "MTH-01", "PHY-01", "PHY-02", "PHY-03")
ICP_PUBLISH = "namlah.akademi.publish_enabled"
ICP_CROSS = "namlah.akademi.cross_course_prereq_enabled"

ALASAN_WAIVER = ("ARCHIVED_PREREQUISITE", "MANUAL")

# Home course setiap konsep kanonik. Satu konsep hanya punya satu home course.
HOME_KONSEP = {
    "K": "SCI-00",
    "C": "SCI-00",
    "M1": "MTH-01",
    "M2": "MTH-01",
    "M3": "MTH-01",
    "M4": "MTH-01",
    "M5": "MTH-01",
    "E1": "PHY-01",
    "E2": "PHY-01",
    "B1": "PHY-02",
    "B2": "PHY-02",
    "B3": "PHY-02",
    "I1": "PHY-03",
    "I2": "PHY-03",
    "I3": "PHY-03",
    "I4": "PHY-03",
}

# Chapter MTH-01 memakai label C1..C5, tetapi kunci mastery-nya M1..M5.
BAB_KE_KONSEP = {
    "SCI-00": {"C1": "K", "C2": "K", "C3": "C", "C4": "C"},
    "MTH-01": {"C1": "M1", "C2": "M2", "C3": "M3", "C4": "M4", "C5": "M5"},
    "PHY-01": {"C1": "E1", "C2": "E1", "C3": "E2"},
    "PHY-02": {"C1": "B1", "C2": "B3", "C3": "B2", "C4": "B2"},
    "PHY-03": {"C1": "I1", "C2": "I2", "C3": "I3", "C4": "I4"},
}
KONSEP_KE_BAB = {
    kode: {nilai: kunci for kunci, nilai in peta.items()}
    for kode, peta in BAB_KE_KONSEP.items()
}

# (konsep, ambang, home course, label) untuk gate masuk course.
GATE_COURSE = {
    "PHY-01": [
        ("M1", 0.75, "MTH-01", "MTH-01 C1 / M1"),
        ("M2", 0.80, "MTH-01", "MTH-01 C2 / M2"),
    ],
    "PHY-02": [
        ("M2", 0.80, "MTH-01", "MTH-01 C2 / M2"),
        ("M5", 0.80, "MTH-01", "MTH-01 C5 / M5"),
        ("E1", 0.80, "PHY-01", "PHY-01 E1"),
    ],
    "PHY-03": [
        ("M2", 0.80, "MTH-01", "MTH-01 C2 / M2"),
        ("M4", 0.75, "MTH-01", "MTH-01 C4 / M4"),
        ("B2", 0.80, "PHY-02", "PHY-02 B2"),
        ("B3", 0.80, "PHY-02", "PHY-02 B3"),
        ("E1", 0.80, "PHY-01", "PHY-01 E1"),
        ("E2", 0.80, "PHY-01", "PHY-01 E2"),
    ],
}

# Gate soal kanonik PHY-03-Q17 sampai Q20.
GATE_SOAL = {
    "PHY-03-Q17": [("I3", 0.80, "PHY-03", "PHY-03 I3")],
    "PHY-03-Q18": [
        ("I2", 0.80, "PHY-03", "PHY-03 I2"),
        ("E1", 0.80, "PHY-01", "PHY-01 E1"),
    ],
    "PHY-03-Q19": [
        ("B2", 0.80, "PHY-02", "PHY-02 B2"),
        ("M2", 0.80, "MTH-01", "MTH-01 M2"),
    ],
    "PHY-03-Q20": [
        ("I4", 0.80, "PHY-03", "PHY-03 I4"),
        ("E2", 0.80, "PHY-01", "PHY-01 E2"),
    ],
}

# Soft gate tidak memblokir; hanya mengubah banner, hint, dan urutan saran.
SOFT_COURSE = {
    "PHY-02": [
        ("C", 0.80, "SCI-00", "Periksa asumsi besaran gaya per satuan panjang sebelum soal 19."),
        ("E2", 0.75, "PHY-01", "Gunakan audit daya sebagai pembahasan sebelum masuk C4."),
    ],
    "PHY-03": [
        ("M3", 0.75, "MTH-01", "Tambahan hint untuk laju perubahan arus."),
        ("B1", 0.75, "PHY-02", "Ulangi singkat medan solenoida sebelum C3."),
        ("C", 0.80, "SCI-00", "Periksa konversi satuan dan konsistensi besaran."),
    ],
    "MTH-01": [
        ("K", 0.80, "SCI-00", "Prompt prediksi sebelum sistem dua persamaan."),
    ],
}
SOFT_SOAL = {
    "PHY-03-Q17": [
        ("M3", 0.75, "MTH-01", "Bedakan laju perubahan arus dari nilai arus."),
        ("M4", 0.75, "MTH-01", "Periksa faktor N kuadrat dan konversi panjang."),
        ("C", 0.80, "SCI-00", "Audit satuan panjang sebelum menghitung induktansi."),
    ],
    "PHY-03-Q19": [
        ("C", 0.80, "SCI-00", "Buka banner asumsi gaya per satuan panjang."),
    ],
}

# Lesson remedial kanonik dipakai bila data Odoo belum tersedia.
# (kode lesson, alasan, estimasi menit, prioritas)
REMEDIAL = {
    "K": [("SCI-00-C1-L02", "Bedakan pengamatan dari interpretasi.", 7, 1)],
    "C": [
        ("SCI-00-C3-L06", "Latih konversi satuan dan dimensional check.", 7, 1),
        ("SCI-00-C4-L09", "Baca banner asumsi gaya per satuan panjang.", 8, 2),
    ],
    "M1": [("MTH-01-C1-L02", "Kuatkan isolasi variabel dan substitusi.", 8, 1)],
    "M2": [
        ("MTH-01-C2-L06", "Arah tangan kanan serta tarik dan tolak.", 8, 1),
        ("PHY-02-C4-L12", "Terapkan arah pada dua kawat sejajar.", 8, 2),
    ],
    "M3": [("MTH-01-C3-L08", "Bedakan besaran dari laju perubahannya.", 7, 1)],
    "M4": [("MTH-01-C4-L11", "Konversi cm ke m dan faktor N kuadrat.", 10, 1)],
    "M5": [("MTH-01-C5-L14", "Audit konservasi daya dua sisi.", 8, 1)],
    "E1": [
        ("PHY-01-C1-L03", "Bedakan ggl dari arus saat rangkaian putus.", 7, 1),
        ("PHY-01-C2-L05", "Ulangi hukum Ohm pada rangkaian seri.", 8, 2),
    ],
    "E2": [("PHY-01-C3-L08", "Audit daya dengan P sama dengan VI.", 8, 1)],
    "B1": [("PHY-02-C1-L02", "Ulangi medan solenoida dan kawat lurus.", 7, 1)],
    "B2": [
        ("PHY-02-C4-L11", "Substitusi gaya per satuan panjang dengan benar.", 10, 1),
        ("PHY-02-C4-L12", "Bedakan tarik dan tolak sebelum menghitung.", 8, 2),
    ],
    "B3": [("PHY-02-C2-L05", "Latih aturan tangan kanan sebelum besaran.", 8, 1)],
    "I1": [("PHY-03-C1-L02", "Bedakan fluks dari laju perubahan fluks.", 8, 1)],
    "I2": [("PHY-03-C2-L05", "Latih arah ggl gerak dan potensial ujung.", 10, 1)],
    "I3": [
        ("PHY-03-C3-L08", "Hitung induktansi solenoida dan ggl akibat arus.", 10, 1),
        ("MTH-01-C4-L11", "Perbaiki konversi satuan dan N kuadrat.", 10, 2),
    ],
    "I4": [
        ("PHY-03-C4-L11", "Balik rasio trafo dan audit daya.", 10, 1),
        ("PHY-01-C3-L08", "Periksa daya primer sebelum mencari arus sekunder.", 8, 2),
    ],
}

REMEDIAL_SOAL = {
    "PHY-03-Q17": [
        ("MTH-01-C4-L11", "Perbaiki konversi 25 cm dan pemakaian N kuadrat.", 10, 1),
        ("PHY-03-C3-L08", "Hitung ulang L dan ggl 50,3 mV.", 10, 2),
    ],
    "PHY-03-Q18": [
        ("PHY-03-C2-L05", "Tentukan arah Q ke P sebelum menghitung.", 10, 1),
        ("PHY-01-C2-L05", "Pakai hukum Ohm untuk arus 0,40 A.", 8, 2),
    ],
    "PHY-03-Q19": [
        ("PHY-02-C4-L12", "Arah tolak berlawanan, sehingga arus ke bawah.", 8, 1),
        ("MTH-01-C2-L06", "Perkuat arah dan orientasi vektor.", 8, 2),
    ],
    "PHY-03-Q20": [
        ("PHY-03-C4-L11", "Perbaiki rasio arus dan audit 440 W.", 10, 1),
        ("PHY-01-C3-L08", "Pakai daya primer untuk mencari arus sekunder.", 8, 2),
    ],
}

LO_KRITIS = {
    "SCI-00": ("K", "C"),
    "MTH-01": ("M1", "M2", "M3", "M4", "M5"),
    "PHY-01": ("E1", "E2"),
    "PHY-02": ("B1", "B2", "B3"),
    "PHY-03": ("I1", "I2", "I3", "I4"),
}


class _EffectiveMastery(float):
    """Nilai mastery efektif yang tetap bisa dipakai sebagai float biasa.

    Atribut tambahan membawa status provisional dan kedaluwarsa tanpa mengubah
    kontrak nilai 0 sampai 1 yang dikonsumsi pemanggil.
    """

    def __new__(cls, value, provisional=False, expired=False, source=None):
        obj = super(_EffectiveMastery, cls).__new__(cls, float(value))
        obj.provisional = bool(provisional)
        obj.expired = bool(expired)
        obj.source = source or False
        return obj


def _kode_dari_teks(teks):
    if not teks:
        return ""
    calon = re.search(r"\b(SCI-00|MTH-01|PHY-01|PHY-02|PHY-03)\b", str(teks).upper())
    return calon.group(1) if calon else ""


def _kode_soal(teks):
    if teks is None or teks is False:
        return ""
    if hasattr(teks, "_name") and getattr(teks, "code", False):
        teks = teks.code
    if isinstance(teks, int) and not isinstance(teks, bool):
        teks = "Q%s" % teks
    teks = str(teks).strip().upper()
    calon = re.search(r"\bQ\s*0?(1[7-9]|20)\b", teks)
    if not calon:
        return ""
    return "PHY-03-Q%s" % calon.group(1)


def _clamp(value, bawah=0.0, atas=1.0):
    return min(atas, max(bawah, float(value)))


class AkademiGate(models.AbstractModel):
    _name = "akademi.gate"
    _description = "Gate prasyarat, penempatan, remedial, dan sertifikat akademi"

    @api.model
    def _model(self, nama):
        """Ambil model dengan sudo; mengembalikan None bila belum terdaftar."""
        try:
            return self.env[nama].sudo()
        except Exception:
            return None

    @api.model
    def _icp_bool(self, kunci, default=False):
        nilai = default
        try:
            nilai = self.env["ir.config_parameter"].sudo().get_param(kunci, default)
        except Exception:
            nilai = default
        if isinstance(nilai, str):
            return nilai.strip().lower() in ("true", "1", "yes", "on")
        return bool(nilai)

    @api.model
    def _ada(self, record, nama_field):
        if record is None:
            return False
        daftar_field = getattr(record, "_fields", None)
        return isinstance(daftar_field, dict) and nama_field in daftar_field

    @api.model
    def _sebagai_datetime(self, nilai):
        if isinstance(nilai, datetime):
            return nilai
        if isinstance(nilai, str) and nilai.strip():
            try:
                return fields.Datetime.from_string(nilai.strip())
            except Exception:
                try:
                    return datetime.fromisoformat(
                        nilai.strip().replace("Z", "+00:00")
                    ).replace(tzinfo=None)
                except Exception:
                    return None
        return None

    @api.model
    def _sekarang(self):
        return self._sebagai_datetime(fields.Datetime.now()) or datetime.utcnow()

    @api.model
    def _teks_datetime(self, nilai):
        try:
            return fields.Datetime.to_string(nilai)
        except Exception:
            return nilai.isoformat(sep=" ")

    @api.model
    def _course_id(self, course):
        if course is None or course is False:
            return False
        if hasattr(course, "_name"):
            if course._name == "slide.channel":
                return course.id or False
            for nama_field in ("channel_id", "course_id"):
                if self._ada(course, nama_field) and course[nama_field]:
                    return course[nama_field].id
            return False
        if isinstance(course, int) and not isinstance(course, bool):
            return course
        if isinstance(course, str):
            teks = course.strip()
            if teks.isdigit():
                return int(teks)
            kode = _kode_dari_teks(teks)
            if kode:
                model = self._model("slide.channel")
                if model is not None:
                    if "code" in model._fields:
                        rec = model.search([("code", "=", kode)], limit=1)
                    else:
                        rec = model.search([("name", "ilike", kode)], limit=1)
                    if isinstance(rec, (list, tuple)):
                        rec = rec[0] if rec else None
                    if rec is not None:
                        return rec.id
        return False

    @api.model
    def _course_code(self, course):
        """Kode course dari field code, atau dari name yang memuat kode kanonik."""
        if not course:
            return ""
        if hasattr(course, "_name"):
            if course._name == "slide.channel":
                for nama_field in ("code", "x_code"):
                    if self._ada(course, nama_field) and course[nama_field]:
                        nilai = str(course[nama_field]).strip()
                        return _kode_dari_teks(nilai) or nilai.upper()
                return _kode_dari_teks(course.name or "") or (course.name or "").strip().upper()
            for nama_field in ("channel_id", "course_id"):
                if self._ada(course, nama_field) and course[nama_field]:
                    return self._course_code(course[nama_field])
        if isinstance(course, (int, str)) and not isinstance(course, bool):
            kode = _kode_dari_teks(course)
            if kode:
                return kode
            model = self._model("slide.channel")
            cid = self._course_id(course)
            if model is not None and cid:
                record = model.browse(cid)
                if isinstance(record, (list, tuple)):
                    record = record[0] if record else None
                if record is not None:
                    return self._course_code(record)
        return ""

    @api.model
    def _status_course(self, course):
        if not course or not hasattr(course, "_name"):
            return ""
        for nama_field in ("status", "state", "x_status"):
            if self._ada(course, nama_field) and course[nama_field]:
                return str(course[nama_field]).strip().lower()
        if self._ada(course, "active") and not course.active:
            return "arsip"
        return "active"

    @api.model
    def _norm_konsep(self, konsep):
        if hasattr(konsep, "_name"):
            konsep = getattr(konsep, "concept", "") or ""
        teks = str(konsep or "").strip().upper()
        if "::" in teks:
            teks = teks.split("::", 1)[1].strip()
        return re.sub(r"\s+", " ", teks)

    @api.model
    def _alias_konsep(self, konsep, kode_course=""):
        """Dukung C1, M1, MTH-01::C1, dan MTH-01::M1 sebagai satu konsep."""
        pokok = self._norm_konsep(konsep)
        if not pokok:
            return []
        alias = {pokok}
        kode = kode_course or HOME_KONSEP.get(pokok, "")
        for kandidat in (kode, HOME_KONSEP.get(pokok, "")):
            if not kandidat:
                continue
            alias.add("%s::%s" % (kandidat, pokok))
            pengganti = BAB_KE_KONSEP.get(kandidat, {}).get(pokok)
            if pengganti:
                alias.add(pengganti)
                alias.add("%s::%s" % (kandidat, pengganti))
            balikan = KONSEP_KE_BAB.get(kandidat, {}).get(pokok)
            if balikan:
                alias.add(balikan)
                alias.add("%s::%s" % (kandidat, balikan))
        return sorted(alias)

    @api.model
    def _record_mastery(self, user_id, course_id, konsep):
        model = self._model("akademi.mastery")
        if model is None or not user_id or "concept" not in model._fields:
            return []
        domain = [("user_id", "=", user_id)]
        cid = self._course_id(course_id)
        if cid:
            domain.append(("course_id", "=", cid))
        alias = self._alias_konsep(konsep, self._course_code(course_id))
        domain.append(("concept", "in", alias))
        try:
            return list(model.search(domain))
        except Exception:
            return []

    @api.model
    def _nilai_decay(self, record, sekarang):
        nilai = float(getattr(record, "mastery", 0.0) or 0.0) if self._ada(record, "mastery") else 0.0
        nilai = _clamp(nilai)
        sumber = getattr(record, "source", False) if self._ada(record, "source") else False
        terakhir = self._sebagai_datetime(
            getattr(record, "last_review_at", False)
            if self._ada(record, "last_review_at")
            else False
        )
        provisional = bool(
            getattr(record, "provisional", False)
            if self._ada(record, "provisional")
            else False
        )
        if provisional:
            batas = min(nilai, 0.85)
            kedaluwarsa = bool(terakhir and sekarang >= terakhir + timedelta(days=1))
            return (0.0 if kedaluwarsa else batas), True, kedaluwarsa, sumber
        if terakhir:
            delta_hari = max(0.0, (sekarang - terakhir).total_seconds() / 86400.0)
            nilai = nilai * (2 ** (-delta_hari / 30.0))
        return _clamp(nilai), False, False, sumber

    @api.model
    def effective_mastery(self, user_id, course_id, concept, as_of=None):
        """Mastery efektif 0-1 dengan peluruhan 30 hari dan aturan provisional H+1."""
        records = self._record_mastery(user_id, course_id, concept)
        if not records:
            return _EffectiveMastery(0.0)
        sekarang = self._sebagai_datetime(as_of) if as_of else self._sekarang()
        sekarang = sekarang or self._sekarang()
        permanen = [r for r in records if not getattr(r, "provisional", False)]
        kumpulan = permanen or records
        terbaik = None
        for record in kumpulan:
            nilai, provisional, kedaluwarsa, sumber = self._nilai_decay(record, sekarang)
            kandidat = (nilai, provisional, kedaluwarsa, sumber)
            if terbaik is None or kandidat[0] > terbaik[0]:
                terbaik = kandidat
        if terbaik is None:
            return _EffectiveMastery(0.0)
        return _EffectiveMastery(
            terbaik[0],
            provisional=terbaik[1],
            expired=terbaik[2],
            source=terbaik[3],
        )

    @api.model
    def effective_mastery_detail(self, user_id, course_id, concept, as_of=None):
        nilai = self.effective_mastery(user_id, course_id, concept, as_of=as_of)
        return {
            "value": float(nilai),
            "provisional": bool(nilai.provisional),
            "expired": bool(nilai.expired),
            "source": nilai.source,
            "concept": self._norm_konsep(concept),
            "course_code": self._course_code(course_id),
        }

    @api.model
    def _konsep_dari_lesson(self, lesson):
        if not lesson:
            return []
        konsep = []
        model_problem = self._model("akademi.problem")
        lid = lesson.id if hasattr(lesson, "_name") else self._course_id(lesson)
        if model_problem is not None and lid and "slide_id" in model_problem._fields:
            try:
                for problem in model_problem.search([("slide_id", "=", lid)]):
                    nilai = self._norm_konsep(getattr(problem, "concept", ""))
                    if nilai:
                        konsep.append(nilai)
            except Exception:
                pass
        if hasattr(lesson, "_name"):
            label = "%s %s" % (
                lesson.name or "",
                " ".join(
                    str(lesson[nama_field])
                    for nama_field in lesson._fields
                    if nama_field.startswith("x_")
                    and lesson._fields[nama_field].type in ("char", "text", "html", "selection")
                    and lesson[nama_field]
                ),
            )
        else:
            label = str(lesson)
        cocok = re.search(
            r"\b(SCI-00|MTH-01|PHY-01|PHY-02|PHY-03)[- ]?C([1-5])-L\d+",
            label.upper(),
        )
        if cocok:
            konsep.append(BAB_KE_KONSEP.get(cocok.group(1), {}).get(cocok.group(2), ""))
        return [item for item in dict.fromkeys(konsep) if item]

    @api.model
    def _edges_prasyarat(self, course_id):
        model = self._model("akademi.prerequisite")
        if model is None:
            return []
        cid = self._course_id(course_id)
        if not cid or "course_id" not in model._fields:
            return []
        try:
            return list(model.search([("course_id", "=", cid)]))
        except Exception:
            return []

    @api.model
    def _syarat_dari_edge(self, edge, kode_target):
        """Ubah baris akademi.prerequisite menjadi syarat (konsep, ambang, home, label)."""
        syarat = []
        ambang = float(getattr(edge, "min_mastery", 0.80) or 0.80) if self._ada(edge, "min_mastery") else 0.80
        ambang = _clamp(ambang)
        if self._ada(edge, "required_lesson_id") and edge.required_lesson_id:
            for konsep in self._konsep_dari_lesson(edge.required_lesson_id):
                syarat.append((konsep, ambang, HOME_KONSEP.get(konsep, ""), "Lesson prasyarat %s" % konsep))
        for nama_field in ("required_concept", "concept"):
            if self._ada(edge, nama_field) and getattr(edge, nama_field, False):
                konsep = self._norm_konsep(getattr(edge, nama_field))
                if konsep:
                    syarat.append((konsep, ambang, HOME_KONSEP.get(konsep, ""), "Konsep prasyarat %s" % konsep))
        if not syarat and self._ada(edge, "code") and edge.code:
            potongan = str(edge.code).upper().split("::")
            if len(potongan) > 1:
                konsep = self._norm_konsep(potongan[1])
                syarat.append((konsep, ambang, HOME_KONSEP.get(konsep, potongan[0]), "Prasyarat %s" % edge.code))
        if not syarat:
            required = getattr(edge, "required_course_id", False) if self._ada(edge, "required_course_id") else False
            kode_required = self._course_code(required)
            for konsep, batas, home, label in GATE_COURSE.get(kode_required, []):
                syarat.append((konsep, min(ambang, batas), home, label))
            if not syarat:
                for konsep in LO_KRITIS.get(kode_required, ()):
                    syarat.append((konsep, ambang, HOME_KONSEP.get(konsep, kode_required), konsep))
        hasil = []
        for konsep, batas, home, label in syarat:
            if not konsep:
                continue
            home = home or HOME_KONSEP.get(konsep, self._course_code(
                getattr(edge, "required_course_id", False) if self._ada(edge, "required_course_id") else False
            ))
            hasil.append((konsep, batas, home, label or konsep))
        return hasil

    @api.model
    def _problem_record(self, problem_code):
        model = self._model("akademi.problem")
        if model is None or not problem_code or "code" not in model._fields:
            return None
        if hasattr(problem_code, "_name") and problem_code._name == "akademi.problem":
            return problem_code
        kode = str(getattr(problem_code, "code", problem_code)).strip()
        try:
            record = model.search([("code", "=", kode)], limit=1)
            if isinstance(record, (list, tuple)):
                record = record[0] if record else None
            return record
        except Exception:
            return None

    @api.model
    def _waiver_aktif(self, user_id, course_id):
        model = self._model("akademi.gate.waiver")
        if model is None or not user_id:
            return None
        cid = self._course_id(course_id)
        domain = [("user_id", "=", user_id)]
        if cid:
            domain.append(("course_id", "=", cid))
        domain.append(("reason", "in", list(ALASAN_WAIVER)))
        if "active" in model._fields:
            domain.append(("active", "=", True))
        try:
            waiver = model.search(domain, limit=1)
            if isinstance(waiver, (list, tuple)):
                waiver = waiver[0] if waiver else None
            return waiver
        except Exception:
            return None

    @api.model
    def _info_waiver(self, waiver):
        if not waiver:
            return None
        approver = getattr(waiver, "approver_id", False) if self._ada(waiver, "approver_id") else False
        return {
            "id": waiver.id,
            "reason": getattr(waiver, "reason", False) if self._ada(waiver, "reason") else "",
            "approver_id": approver.id if approver else False,
            "approver_name": approver.name if approver else "",
            "note": getattr(waiver, "note", "") if self._ada(waiver, "note") else "",
        }

    @api.model
    def _evaluasi_syarat(self, user_id, syarat, kode_target, lintas_aktif, hasil):
        konsep, ambang, home, label = syarat
        home = home or HOME_KONSEP.get(konsep, "")
        lintas = bool(home and kode_target and home != kode_target)
        if lintas and not lintas_aktif:
            hasil["cross_course_ignored"].append({
                "concept": konsep,
                "course_code": home,
                "label": label,
            })
            return None
        home_id = self._course_id(home) if home else False
        if not home_id:
            return {
                "concept": konsep,
                "label": label,
                "course_code": home,
                "required": ambang,
                "actual": 0.0,
                "provisional": False,
                "expired": False,
                "note": "Course home untuk konsep ini belum tersedia.",
            }
        detail = self.effective_mastery_detail(user_id, home_id, konsep)
        if detail["value"] + 1e-9 < ambang:
            return {
                "concept": konsep,
                "label": label,
                "course_code": home,
                "required": ambang,
                "actual": round(detail["value"], 4),
                "provisional": detail["provisional"],
                "expired": detail["expired"],
            }
        return None

    @api.model
    def _kumpulkan_rekomendasi(self, user_id, course_id, konsep_list):
        hasil = []
        dilihat = set()
        for konsep in konsep_list:
            if not konsep:
                continue
            for item in self.recommendations(user_id, course_id, concept=konsep):
                kunci = (item.get("lesson_id"), item.get("satisfies"))
                if kunci in dilihat:
                    continue
                dilihat.add(kunci)
                hasil.append(item)
                if len(hasil) >= 3:
                    return hasil
        return hasil

    @api.model
    def _simpan_hasil(
        self, hasil, allowed, hard=False, soft=False, code=None, reason="", missing=None
    ):
        hasil["allowed"] = bool(allowed)
        hasil["hard"] = bool(hard)
        hasil["soft"] = bool(soft)
        hasil["code"] = code
        hasil["reason"] = reason
        hasil["missing"] = missing or []
        if not hasil["missing"]:
            hasil["recommendations"] = []
        return hasil

    @api.model
    def check(self, user_id, course_id, lesson_id=None, problem_code=None, for_publish=False):
        """Periksa gate. Tidak pernah menulis enrolment, mastery, atau sertifikat."""
        cid = self._course_id(course_id)
        kode = self._course_code(course_id)
        hasil = {
            "allowed": True,
            "hard": False,
            "soft": False,
            "code": None,
            "reason": "",
            "missing": [],
            "recommendations": [],
            "waived": False,
            "waiver": None,
            "course_code": kode,
            "cross_course_ignored": [],
            "soft_missing": [],
            "for_publish": bool(for_publish),
        }
        lintas_aktif = self._icp_bool(ICP_CROSS, True)
        kode_soal = _kode_soal(problem_code)
        problem = self._problem_record(problem_code) if problem_code else None
        hasil["review_only"] = bool(
            getattr(problem, "review_only", False) if problem is not None else False
        )
        hasil["mastery_delta"] = 0.0 if hasil["review_only"] else None
        edges = self._edges_prasyarat(cid)

        syarat = []
        lunak = []
        if kode_soal in GATE_SOAL:
            syarat = list(GATE_SOAL[kode_soal])
            lunak = list(SOFT_SOAL.get(kode_soal, []))
            hasil["problem_code"] = kode_soal
        elif kode in GATE_COURSE:
            syarat = list(GATE_COURSE[kode])
            lunak = list(SOFT_COURSE.get(kode, []))

        if lesson_id:
            for konsep in self._konsep_dari_lesson(lesson_id):
                for item in SOFT_COURSE.get(kode, []):
                    if item[0] == konsep and item not in lunak:
                        lunak.append(item)

        edge_aktif = []
        for edge in edges:
            apakah_aktif = (
                bool(getattr(edge, "active", True)) if self._ada(edge, "active") else True
            )
            jenis = str(getattr(edge, "kind", "hard") or "hard").lower() if self._ada(edge, "kind") else "hard"
            required = getattr(edge, "required_course_id", False) if self._ada(edge, "required_course_id") else False
            kode_required = self._course_code(required)
            lintas = bool(kode_required and kode and kode_required != kode)
            if apakah_aktif and jenis == "hard":
                edge_aktif.append((edge, lintas))
            elif apakah_aktif and jenis == "soft":
                for item in self._syarat_dari_edge(edge, kode):
                    if item not in lunak:
                        lunak.append((item[0], item[1], item[2], "Prasyarat lunak: %s" % item[3]))

        if for_publish:
            publish_aktif = self._icp_bool(ICP_PUBLISH, False)
            if not publish_aktif:
                return self._simpan_hasil(
                    hasil, False, hard=True, code="PUBLISH_DISABLED",
                    reason="Publish dinonaktifkan sampai reviewer ditunjuk.",
                )
            if not lintas_aktif:
                ada_lintas = any(home and kode and home != kode for _, _, home, _ in syarat)
                ada_lintas = ada_lintas or any(lintas for _, lintas in edge_aktif)
                if ada_lintas:
                    return self._simpan_hasil(
                        hasil, False, hard=True, code="CROSS_COURSE_PREREQ_DISABLED",
                        reason="Prasyarat lintas course tidak boleh dipublish saat flag dimatikan.",
                    )
            for edge in edges:
                required = getattr(edge, "required_course_id", False) if self._ada(edge, "required_course_id") else False
                if not required:
                    continue
                if self._status_course(required) not in ("", "active"):
                    return self._simpan_hasil(
                        hasil, False, hard=True, code="PREREQUISITE_INACTIVE",
                        reason="Prasyarat course tidak aktif; publish ditolak.",
                        missing=[{
                            "concept": "",
                            "label": "Prasyarat %s tidak aktif" % (self._course_code(required) or "course"),
                            "course_code": self._course_code(required),
                            "required": 1.0,
                            "actual": 0.0,
                            "provisional": False,
                            "expired": False,
                        }],
                    )
            return self._simpan_hasil(
                hasil, True, reason="Gate publish struktural terpenuhi."
            )

        gagal = []
        for syarat_item in syarat:
            kurang = self._evaluasi_syarat(
                user_id, syarat_item, kode, lintas_aktif, hasil
            )
            if kurang:
                gagal.append(kurang)
        for edge, lintas in edge_aktif:
            for syarat_item in self._syarat_dari_edge(edge, kode):
                if lintas and not lintas_aktif:
                    hasil["cross_course_ignored"].append({
                        "concept": syarat_item[0],
                        "course_code": syarat_item[2],
                        "label": syarat_item[3],
                    })
                    continue
                kurang = self._evaluasi_syarat(
                    user_id, syarat_item, kode, True, hasil
                )
                if kurang:
                    gagal.append(kurang)

        # Deduplikasi missing berdasarkan konsep dan course.
        unik = []
        dilihat = set()
        for item in gagal:
            kunci = (item.get("concept"), item.get("course_code"))
            if kunci in dilihat:
                continue
            dilihat.add(kunci)
            unik.append(item)
        gagal = unik

        if gagal:
            waiver = self._waiver_aktif(user_id, cid) if cid else None
            if waiver:
                info = self._info_waiver(waiver)
                hasil["waived"] = True
                hasil["waiver"] = info
                return self._simpan_hasil(
                    hasil, True, soft=True,
                    reason="Gate dibuka waiver %s oleh %s." % (
                        info.get("reason") or "MANUAL",
                        info.get("approver_name") or "approver tidak tercatat",
                    ),
                    missing=gagal,
                )
            konsep_gagal = [item["concept"] for item in gagal]
            rekomendasi = self._kumpulkan_rekomendasi(user_id, course_id, konsep_gagal)
            hasil["recommendations"] = rekomendasi
            label = ", ".join(item["label"] for item in gagal)
            return self._simpan_hasil(
                hasil, False, hard=True, code="PREREQUISITE_UNMET",
                reason="Prasyarat belum terpenuhi: %s." % label,
                missing=gagal,
            )

        lunak_gagal = []
        for item in lunak:
            kurang = self._evaluasi_syarat(user_id, item, kode, lintas_aktif, hasil)
            if kurang:
                lunak_gagal.append(kurang)
        if lunak_gagal:
            hasil["soft_missing"] = lunak_gagal
            alasan = "; ".join(item["label"] for item in lunak_gagal)
            return self._simpan_hasil(
                hasil, True, soft=True,
                reason="Gate lunak aktif: %s. Enrolment dan mastery tidak diubah." % alasan,
            )
        return self._simpan_hasil(hasil, True, reason="Gate terpenuhi.")

    @api.model
    def _cari_slide_remedial(self, kode_course, konsep, kode_lesson=None):
        model = self._model("slide.slide")
        if model is None:
            return {}
        hasil = {}
        cid = self._course_id(kode_course) if kode_course else False
        kondisi = []
        if "name" in model._fields:
            kondisi.append(("name", "ilike", kode_lesson or konsep))
        for nama_field, field in model._fields.items():
            if (
                nama_field.startswith("x_")
                and field.type in ("char", "text", "html", "selection")
                and "name" != nama_field
            ):
                kondisi.append((nama_field, "ilike", konsep))
        model_problem = self._model("akademi.problem")
        if model_problem is not None and "slide_id" in model_problem._fields:
            try:
                problems = model_problem.search([("concept", "ilike", konsep)])
                ids = [p.slide_id.id for p in problems if getattr(p, "slide_id", False)]
                if ids:
                    kondisi.append(("id", "in", ids))
            except Exception:
                pass
        if not kondisi:
            return hasil
        domain = []
        if cid and "channel_id" in model._fields:
            domain.append("&")
            domain.append(("channel_id", "=", cid))
        domain.extend(["|"] * (len(kondisi) - 1))
        domain.extend(kondisi)
        try:
            slides = model.search(domain, limit=10)
        except Exception:
            return hasil
        for slide in slides:
            hasil[slide.id] = slide
        return hasil

    @api.model
    def recommendations(self, user_id, course_id, concept=None):
        """Maksimal 3 lesson remedial, diurutkan dari prioritas terkecil."""
        kunci = _kode_soal(concept) if concept else ""
        konsep = "" if kunci else self._norm_konsep(concept)
        if not kunci and not konsep:
            return []
        if kunci:
            pola = REMEDIAL_SOAL.get(kunci, [])
            konsep = GATE_SOAL.get(kunci, [("", 0.8, "", "")])[0][0]
        else:
            pola = REMEDIAL.get(konsep, [])
        if not pola:
            pola = [(konsep, "Ulangi konsep %s di home course-nya." % konsep, 8, 1)]
        hasil = []
        dilihat = set()
        for kode_lesson, alasan, est_min, prioritas in pola:
            kode_course = _kode_dari_teks(kode_lesson) or HOME_KONSEP.get(konsep, "")
            calon = self._cari_slide_remedial(kode_course, konsep, kode_lesson)
            slide = None
            for item in calon.values():
                if kode_lesson.upper() in str(item.name or "").upper():
                    slide = item
                    break
                if kode_lesson == konsep and slide is None:
                    slide = item
            if slide is not None:
                lesson_id = slide.id
                if "duration_min" in slide._fields and slide.duration_min:
                    try:
                        est_min = int(slide.duration_min)
                    except (TypeError, ValueError):
                        pass
                identitas = ("odoo", lesson_id)
            else:
                lesson_id = kode_lesson
                identitas = ("kode", kode_lesson)
            if identitas in dilihat:
                continue
            dilihat.add(identitas)
            hasil.append({
                "lesson_id": lesson_id,
                "reason": alasan,
                "est_min": int(est_min),
                "priority": int(prioritas),
                "satisfies": konsep,
            })
        if user_id and not kunci:
            detail = self.effective_mastery_detail(
                user_id, HOME_KONSEP.get(konsep, course_id or ""), konsep
            )
            if detail["value"] >= 0.80:
                for item in hasil:
                    item["reason"] = "Penguatan terjadwal: " + item["reason"]
        hasil.sort(key=lambda item: (item["priority"], item["est_min"]))
        return hasil[:3]

    @api.model
    def placement(self, user_id, answers):
        """Diagnostic placement. Hanya estimasi provisional, tanpa penulisan data."""
        data = answers if isinstance(answers, dict) else {}
        estimasi = {}
        for kunci, nilai in data.items():
            konsep = self._norm_konsep(kunci)
            if not konsep:
                continue
            try:
                skor = _clamp(float(nilai))
            except (TypeError, ValueError):
                skor = 0.0
            estimasi[konsep] = min(skor, 0.85)

        kunci_gate = set(HOME_KONSEP)
        terlewat = sorted(
            konsep for konsep, nilai in estimasi.items() if nilai < 0.80
        )
        gate_terkena = {
            konsep: nilai
            for konsep, nilai in estimasi.items()
            if konsep in kunci_gate
        }
        ada_miss = any(nilai < 0.80 for nilai in gate_terkena.values())
        rata = sum(estimasi.values()) / len(estimasi) if estimasi else 0.0
        lolos = bool(estimasi) and rata >= 0.85 and not ada_miss
        sekarang = self._sekarang()
        tingkat = "LANJUT" if lolos else ("DASAR" if rata >= 0.60 else "PEMULA")
        remediasi = []
        for konsep in terlewat:
            for item in self.recommendations(user_id, None, concept=konsep):
                if item not in remediasi:
                    remediasi.append(item)
        return {
            "attempt_uuid": str(uuid.uuid4()),
            "placement": {
                "level": tingkat,
                "provisional": True,
                "score": round(rata, 4),
                "valid_until": self._teks_datetime(sekarang + timedelta(days=1)),
                "note": "Penempatan sementara; wajib diverifikasi checkpoint H+1.",
            },
            "skip": sorted(konsep for konsep, nilai in estimasi.items() if nilai >= 0.80),
            "mastery_estimates": estimasi,
            "hard_gate": {
                "passed": lolos,
                "bypassed_by_diagnostic": lolos,
                "threshold": 0.85,
                "missing": terlewat,
                "active_prerequisite_changed": False,
                "note": "Diagnostic tidak pernah menandai prasyarat sebagai active.",
            },
            "remediation": remediasi[:6],
        }

    @api.model
    def can_publish(self, record_or_course):
        """Publish hanya menyala bila ICP aktif dan gate lintas course lolos."""
        if not self._icp_bool(ICP_PUBLISH, False):
            return False
        cid = False
        if isinstance(record_or_course, dict):
            for kunci in ("course_id", "channel_id", "course"):
                if record_or_course.get(kunci):
                    cid = self._course_id(record_or_course[kunci])
                    if cid:
                        break
        elif hasattr(record_or_course, "_name"):
            cid = self._course_id(record_or_course)
        else:
            cid = self._course_id(record_or_course)
        if not cid:
            return False
        hasil = self.check(False, cid, for_publish=True)
        return bool(hasil.get("allowed"))

    @api.model
    def _challenge_ids(self, course_id):
        model = self._model("slide.slide")
        cid = self._course_id(course_id)
        if model is None or not cid or "channel_id" not in model._fields:
            return []
        try:
            slides = model.search([("channel_id", "=", cid)])
        except Exception:
            return []
        ids = []
        for slide in slides:
            label = "%s %s" % (
                slide.name or "",
                " ".join(
                    str(slide[nama_field])
                    for nama_field in slide._fields
                    if nama_field.startswith("x_")
                    and slide._fields[nama_field].type in ("char", "text", "html", "selection")
                    and slide[nama_field]
                ),
            ).upper()
            if "CHALLENGE" in label or "TANTANGAN" in label:
                ids.append(slide.id)
        return ids

    @api.model
    def _challenge_complete(self, user_id, course_id):
        ids = self._challenge_ids(course_id)
        if not ids:
            return False
        for nama_field in ("x_completed", "x_challenge_done", "x_is_done", "completed"):
            model = self._model("slide.slide")
            if model is None or nama_field not in model._fields:
                continue
            try:
                if model.search([("id", "in", ids), (nama_field, "=", True)], limit=1):
                    return True
            except Exception:
                continue
        model_partner = self._model("slide.slide.partner")
        user_model = self._model("res.users")
        partner_id = False
        if user_model is not None:
            try:
                partner_id = user_model.browse(user_id).partner_id.id
            except Exception:
                partner_id = False
        if model_partner is not None and partner_id:
            try:
                if model_partner.search([
                    ("slide_id", "in", ids),
                    ("partner_id", "=", partner_id),
                    ("completed", "=", True),
                ], limit=1):
                    return True
            except Exception:
                pass
        model_attempt = self._model("akademi.attempt")
        if model_attempt is None:
            return False
        try:
            problems = self._model("akademi.problem").search([
                ("slide_id", "in", ids),
                ("code", "ilike", "CHALLENGE"),
            ])
        except Exception:
            problems = []
        if not problems:
            return False
        problem_ids = list(problems.ids) if hasattr(problems, "ids") else [p.id for p in problems]
        try:
            return bool(model_attempt.search([
                ("user_id", "=", user_id),
                ("problem_id", "in", problem_ids),
                ("is_correct", "=", True),
            ], limit=1))
        except Exception:
            return False

    @api.model
    def _konteks_benar(self, user_id, course_id):
        model = self._model("akademi.attempt")
        cid = self._course_id(course_id)
        if model is None or not cid or not user_id:
            return set()
        if "problem_id" not in model._fields:
            return set()
        domain = [
            ("user_id", "=", user_id),
            ("is_correct", "=", True),
            ("problem_id.course_id", "=", cid),
        ]
        try:
            attempts = model.search(domain)
        except Exception:
            return set()
        konteks = set()
        for attempt in attempts:
            problem = getattr(attempt, "problem_id", False)
            if not problem or getattr(problem, "review_only", False):
                continue
            kode = str(getattr(problem, "code", "") or "")
            sesi = str(getattr(attempt, "session_uuid", "") or "")
            konteks.add((kode, sesi))
        return konteks

    @api.model
    def certificate_ready(self, user_id, course_id):
        """Kelayakan sertifikat berupa boolean. Tidak pernah mengeluarkan URL."""
        try:
            if not user_id or not course_id:
                return False
            if not self.can_publish(course_id):
                return False
            kode = self._course_code(course_id)
            lo_kritis = LO_KRITIS.get(kode, ())
            if not lo_kritis:
                return False
            for konsep in lo_kritis:
                detail = self.effective_mastery_detail(
                    user_id, HOME_KONSEP.get(konsep, kode), konsep
                )
                if detail["provisional"] or detail["expired"]:
                    return False
                if detail["value"] + 1e-9 < 0.80:
                    return False
            if not self._challenge_complete(user_id, course_id):
                return False
            konteks = self._konteks_benar(user_id, course_id)
            if len(konteks) < 2:
                return False
            if len({item[0] for item in konteks if item[0]}) < 2:
                return False
            return True
        except Exception:
            return False

    @api.model
    def state_for_tree(self, user, course_id):
        """Snapshot status semua lesson non-kategori untuk peta course portal."""
        hasil = {}
        if hasattr(user, "_name") and getattr(user, "_name") == "res.users":
            user_id = user.id
        elif isinstance(user, bool):
            user_id = False
        elif isinstance(user, int) and not isinstance(user, bool):
            user_id = user
        elif isinstance(user, str) and user.strip().isdigit():
            user_id = int(user.strip())
        elif hasattr(user, "id") and isinstance(getattr(user, "id"), int):
            user_id = user.id
        else:
            user_id = False

        cid = self._course_id(course_id)
        model = self._model("slide.slide")
        if not cid or model is None or "channel_id" not in model._fields:
            return hasil
        domain = [("channel_id", "=", cid)]
        if "is_category" in model._fields:
            domain.append(("is_category", "=", False))
        try:
            slides = model.search(domain, limit=200)
        except Exception:
            return hasil
        slides = list(slides)

        for lesson in slides:
            if not getattr(lesson, "id", False):
                continue
            try:
                status_gate = self.check(user_id, cid, lesson_id=lesson.id)
            except Exception:
                status_gate = {
                    "allowed": False,
                    "code": "GATE_UNAVAILABLE",
                    "reason": "Status prasyarat belum tersedia dari server.",
                    "recommendations": [],
                }
            allowed = bool(status_gate.get("allowed"))
            lock = not allowed
            kode_gate = str(status_gate.get("code") or "")
            kode_lesson = str(
                getattr(lesson, "code", False) or getattr(lesson, "name", "") or ""
            )
            alasan = str(
                status_gate.get("reason")
                or ("Pelajaran tersedia." if allowed else "Prasyarat belum terpenuhi.")
            )
            hasil[lesson.id] = {
                "allowed": allowed,
                "lock": lock,
                "status": "locked" if lock else "open",
                "reason": alasan,
                "code": kode_gate if lock else kode_lesson,
                "recommendations": list(status_gate.get("recommendations") or []),
            }
        return hasil

    @api.model
    def state_for_lesson(self, user, lesson_id):
        """Status satu lesson untuk pemutar portal; deny-by-default bila tidak ada."""
        deny = {
            "allowed": False,
            "lock": True,
            "status": "locked",
            "reason": "Pelajaran tidak ditemukan.",
            "code": "LESSON_NOT_FOUND",
            "recommendations": [],
        }
        if hasattr(user, "_name") and getattr(user, "_name") == "res.users":
            user_id = user.id
        elif isinstance(user, bool):
            user_id = False
        elif isinstance(user, int) and not isinstance(user, bool):
            user_id = user
        elif isinstance(user, str) and user.strip().isdigit():
            user_id = int(user.strip())
        elif hasattr(user, "id") and isinstance(getattr(user, "id"), int):
            user_id = user.id
        else:
            user_id = False

        model = self._model("slide.slide")
        if model is None:
            return deny
        if hasattr(lesson_id, "_name") and getattr(lesson_id, "_name") == "slide.slide":
            lesson = lesson_id
        else:
            if hasattr(lesson_id, "id") and isinstance(getattr(lesson_id, "id"), int):
                lid = lesson_id.id
            elif isinstance(lesson_id, int) and not isinstance(lesson_id, bool):
                lid = lesson_id
            elif isinstance(lesson_id, str) and lesson_id.strip().isdigit():
                lid = int(lesson_id.strip())
            else:
                return deny
            try:
                lesson = model.search([("id", "=", lid)], limit=1)
                if isinstance(lesson, (list, tuple)):
                    lesson = lesson[0] if lesson else None
            except Exception:
                return deny
        if not lesson or not getattr(lesson, "id", False):
            return deny

        channel = getattr(lesson, "channel_id", False)
        cid = channel.id if channel else False
        if not cid:
            return deny
        try:
            status_gate = self.check(user_id, cid, lesson_id=lesson.id)
        except Exception:
            status_gate = {
                "allowed": False,
                "code": "GATE_UNAVAILABLE",
                "reason": "Status prasyarat belum tersedia dari server.",
                "recommendations": [],
            }
        allowed = bool(status_gate.get("allowed"))
        lock = not allowed
        kode_gate = str(status_gate.get("code") or "")
        kode_lesson = str(
            getattr(lesson, "code", False) or getattr(lesson, "name", "") or ""
        )
        return {
            "allowed": allowed,
            "lock": lock,
            "status": "locked" if lock else "open",
            "reason": str(
                status_gate.get("reason")
                or ("Pelajaran tersedia." if allowed else "Prasyarat belum terpenuhi.")
            ),
            "code": kode_gate if lock else kode_lesson,
            "recommendations": list(status_gate.get("recommendations") or []),
        }
