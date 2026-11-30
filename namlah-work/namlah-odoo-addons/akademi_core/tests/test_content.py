#!/usr/bin/env python3
"""Ujian offline untuk konten, validator, dan seed akademi_core.

Menjalankan::

    python3 -m unittest discover -s \
        /home/mintbag/Desktop/NUAMLAH/namlah-odoo-addons/akademi_core/tests \
        -p 'test_content*.py'
"""

from __future__ import annotations

import copy
import json
import sys
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for _folder in ("tools", "scripts"):
    _path = str(ROOT / _folder)
    if _path not in sys.path:
        sys.path.insert(0, _path)

import seed_akademi  # noqa: E402
import validate_content as validator  # noqa: E402

CONTENT_PATH = ROOT / "content" / "curriculum.json"

FIELDS = {
    "ir.model.data": {key: "" for key in ("module", "name", "model", "res_id", "noupdate")},
    "slide.channel.tag.group": {key: "" for key in (
        "name", "sequence", "is_published", "website_published")},
    "slide.channel.tag": {key: "" for key in (
        "name", "sequence", "group_id", "is_published", "website_published")},
    "slide.channel": {key: "" for key in (
        "name", "description", "enroll", "visibility", "sequence", "tag_ids",
        "active", "is_published", "website_published")},
    "slide.slide": {key: "" for key in (
        "name", "channel_id", "is_category", "sequence", "slide_category",
        "is_preview", "html_content", "completion_time", "active",
        "is_published", "website_published")},
    "akademi.problem": {key: "" for key in (
        "name", "code", "slide_id", "course_id", "home_course_id", "review_only",
        "concept", "type", "stem_html", "choices_json", "answer_key_json",
        "explanation_html", "feedback_map_json", "hints_json", "difficulty",
        "variant_seed", "prerequisites_json", "mastery_weight",
        "template_version", "unit", "active")},
}


class FakeRecord:
    def __init__(self, model, record_id, values):
        self._fake_model = model
        self.id = record_id
        self.values = dict(values)

    def __getattr__(self, name):
        try:
            return self.values[name]
        except KeyError as exc:
            raise AttributeError(name) from exc

    def exists(self):
        return True

    def write(self, values):
        self.values.update(values)
        return True


class FakeMissing:
    id = 0

    def exists(self):
        return False

    def __bool__(self):
        return False


class FakeModel:
    def __init__(self, env, name):
        self.env = env
        self.name = name
        self._fields = dict(FIELDS[name])

    def search(self, domain, limit=None):
        records = list(self.env.store[self.name].values())
        for field, operator, value in domain:
            if operator != "=":
                raise ValueError(f"Operator palsu tidak didukung: {operator}")
            records = [record for record in records
                       if getattr(record, field, None) == value]
        return records[:limit] if limit else records

    def browse(self, record_id):
        return self.env.store[self.name].get(record_id, FakeMissing())

    def create(self, values):
        record_id = self.env.next_id[self.name]
        self.env.next_id[self.name] += 1
        record = FakeRecord(self.name, record_id, values)
        self.env.store[self.name][record_id] = record
        return record


class FakeEnv:
    """Env minimal yang cukup untuk seed_akademi.seed()."""

    def __init__(self):
        self.store = {name: {} for name in FIELDS}
        self.next_id = {name: 1 for name in FIELDS}
        self.models = {}

    def __getitem__(self, name):
        if name not in FIELDS:
            raise KeyError(name)
        if name not in self.models:
            self.models[name] = FakeModel(self, name)
        return self.models[name]

    def __contains__(self, name):
        return name in FIELDS


def all_lessons(data):
    return [lesson for course in data["courses"]
            for chapter in course["chapters"]
            for lesson in chapter["lessons"]]


class ContentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(CONTENT_PATH.read_text(encoding="utf-8"))

    def test_validator_menerima_baseline_secara_deterministik(self):
        snapshot = copy.deepcopy(self.data)
        self.assertEqual(validator.validate(self.data), [])
        self.assertEqual(validator.validate(self.data), [])
        self.assertEqual(self.data, snapshot)
        self.assertEqual(
            validator.structure_fingerprint(self.data),
            validator.structure_fingerprint(snapshot),
        )
        self.assertEqual(validator.main([str(CONTENT_PATH)]), 0)

    def test_jumlah_course_chapter_lesson_dan_problem(self):
        lessons = all_lessons(self.data)
        chapters = sum(len(course["chapters"]) for course in self.data["courses"])
        self.assertEqual(len(self.data["courses"]), 5)
        self.assertEqual(chapters, 20)
        self.assertEqual(len(lessons), 58)
        self.assertEqual(len(self.data["problems"]), 58)
        self.assertEqual(len({lesson["x-code"] for lesson in lessons}), 58)
        self.assertEqual(len({p["code"] for p in self.data["problems"]}), 58)
        self.assertEqual(
            [f"PHY-03-Q{number}" for number in (17, 18, 19, 20)],
            [p["code"] for p in self.data["problems"] if p.get("canonical")],
        )

    def test_target_durasi_per_course_dan_total_560(self):
        targets = {
            "SCI-00": 70,
            "MTH-01": 150,
            "PHY-01": 80,
            "PHY-02": 120,
            "PHY-03": 140,
        }
        self.assertEqual(validator.EXPECTED_TOTAL_MINUTES, 560)
        self.assertEqual(self.data["total_minutes"], 560)
        totals = {}
        for course in self.data["courses"]:
            minutes = sum(
                lesson["estimated_seconds"]
                for chapter in course["chapters"]
                for lesson in chapter["lessons"]
            ) // 60
            totals[course["code"]] = minutes
            self.assertEqual(course["duration_minutes"], minutes)
        self.assertEqual(totals, targets)
        self.assertEqual(sum(totals.values()), 560)

        bad = copy.deepcopy(self.data)
        bad["courses"][0]["chapters"][0]["lessons"][0]["estimated_seconds"] += 60
        errors = validator.validate(bad)
        self.assertTrue(
            any("durasi" in error for error in errors), errors
        )

    def test_skala_durasi_tidak_mengubah_identitas_dan_urutan_lesson(self):
        lessons = {lesson["x-code"]: lesson for lesson in all_lessons(self.data)}
        canonical_titles = {
            "PHY-03-C3-L07": "Bedah soal 17: ggl self-induksi solenoida",
            "PHY-03-C3-L08": "Bedah soal 18: ggl gerak, arah, dan audit daya",
            "PHY-03-C3-L09": "Bedah soal 19: gaya antar kawat dan keputusan satuan",
            "PHY-03-C3-L10": "Bedah soal 20: trafo ideal dan kekekalan daya",
        }
        for code, title in canonical_titles.items():
            self.assertEqual(lessons[code]["x-title"], title)
            self.assertEqual(lessons[code]["lesson_type"], "worked_example")
        for course in self.data["courses"]:
            for chapter in course["chapters"]:
                sequences = [lesson["x-sequence"] for lesson in chapter["lessons"]]
                self.assertEqual(sequences, list(range(1, len(sequences) + 1)))

    def test_tipe_lesson_memakai_enam_nilai_kanonik(self):
        for lesson in all_lessons(self.data):
            self.assertIn(lesson["lesson_type"], validator.LESSON_TYPES)
            if lesson["x-code"].startswith("PHY-03-"):
                self.assertIn(lesson["lesson_type"], validator.LESSON_TYPES)
        types = Counter(lesson["lesson_type"] for lesson in all_lessons(self.data))
        self.assertEqual(set(types), validator.LESSON_TYPES)

    def test_duplikat_kode_lesson_ditolak(self):
        bad = copy.deepcopy(self.data)
        lessons = all_lessons(bad)
        lessons[-1]["x-code"] = lessons[0]["x-code"]
        errors = validator.validate(bad)
        self.assertTrue(any("kode lesson duplikat" in error for error in errors), errors)

    def test_duplikat_kode_problem_ditolak(self):
        bad = copy.deepcopy(self.data)
        bad["problems"][-1]["code"] = bad["problems"][0]["code"]
        errors = validator.validate(bad)
        self.assertTrue(any("kode problem duplikat" in error for error in errors), errors)

    def test_perubahan_angka_kanonik_ditolak(self):
        bad = copy.deepcopy(self.data)
        canonical = {entry["code"]: entry for entry in bad["canonical_problems"]}
        canonical["PHY-03-Q17"]["results"]["L_H"] = 0.0025
        canonical["PHY-03-Q20"]["results"]["power_W"] = 400
        errors = validator.validate(bad)
        self.assertTrue(any("PHY-03-Q17" in error and "L_H" in error for error in errors), errors)
        self.assertTrue(any("PHY-03-Q20" in error and "power_W" in error for error in errors), errors)

    def test_cjk_dan_identifier_terlarang_ditolak(self):
        bad = copy.deepcopy(self.data)
        lesson = all_lessons(bad)[0]
        lesson["x-title"] = "中文 judul"
        lesson["xp"] = 10
        errors = validator.validate(bad)
        self.assertTrue(any("aksara CJK" in error for error in errors), errors)
        self.assertTrue(any("identifier terlarang" in error or "kunci terlarang" in error
                            for error in errors), errors)

    def test_kunci_jawaban_harus_server_only(self):
        bad = copy.deepcopy(self.data)
        bad["answer_key_policy"]["access"] = "client"
        lesson = all_lessons(bad)[0]
        next(iter(lesson["answer_key"].values()))["x-access"] = "client"
        errors = validator.validate(bad)
        self.assertTrue(any("answer_key_policy.access" in error for error in errors), errors)
        self.assertTrue(any("server_only" in error for error in errors), errors)

    def test_satuan_daya_dan_energi_dijaga(self):
        bad = copy.deepcopy(self.data)
        bad["units"]["power"] = "V·A"
        errors = validator.validate(bad)
        self.assertTrue(any("satuan daya harus 'W'" in error for error in errors), errors)
        self.assertTrue(any("catatan pembahasan" in error for error in errors), errors)

    def test_seed_dua_kali_tidak_menduplikasi(self):
        env = FakeEnv()
        first = seed_akademi.seed(env)
        self.assertEqual(first["created"], 1 + 5 + 5 + 20 + 58 + 58)
        counts_after_first = {
            name: len(records) for name, records in env.store.items()
        }
        self.assertEqual(len(env.store["slide.channel"]), 5)
        self.assertEqual(len(env.store["slide.slide"]), 78)
        self.assertEqual(len(env.store["akademi.problem"]), 58)

        second = seed_akademi.seed(env)
        self.assertEqual(second["created"], 0)
        self.assertEqual(
            {name: len(records) for name, records in env.store.items()},
            counts_after_first,
        )
        self.assertEqual(second["skipped"], first["created"])

        external_names = {
            row.name for row in env.store["ir.model.data"].values()
            if row.model == "akademi.problem"
        }
        for number in (17, 18, 19, 20):
            self.assertIn(f"problem_phy_03_q{number}", external_names)
        self.assertEqual(
            len([name for name in external_names if name.startswith("problem_")]), 58
        )

        for model_name, flag in (("slide.channel", "is_published"),
                                 ("slide.slide", "is_published")):
            for record in env.store[model_name].values():
                self.assertIs(record.values[flag], False)
                self.assertIs(record.values["website_published"], False)
                self.assertIs(record.values["active"], True)
        for record in env.store["slide.channel"].values():
            self.assertEqual(record.values["enroll"], "invite")
            self.assertEqual(record.values["visibility"], "connected")

    def test_seed_tahan_model_problem_belum_tersedia(self):
        fields = seed_akademi.FIELDS if hasattr(seed_akademi, "FIELDS") else FIELDS
        saved = fields.pop("akademi.problem")
        try:
            env = FakeEnv()
            summary = seed_akademi.seed(env)
            self.assertIn("akademi.problem", summary["missing_models"])
            self.assertEqual(len(env.store["slide.slide"]), 78)
        finally:
            fields["akademi.problem"] = saved


if __name__ == "__main__":
    unittest.main()
