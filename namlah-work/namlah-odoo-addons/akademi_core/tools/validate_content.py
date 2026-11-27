#!/usr/bin/env python3
"""Validator konten kurikulum akademi_core — offline, stdlib saja.

Memeriksa hasil build_curriculum.py tanpa memerlukan Odoo, jsonschema, atau
paket pihak ketiga. Fungsi ``validate`` dipakai ulang oleh unittest.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONTENT = ROOT / "content" / "curriculum.json"

TEMPLATE_VERSION = "1.0.0"
EXPECTED_COURSES = 5
EXPECTED_LESSONS = 58
# Otoritas: Docs/akademi/KURIKULUM-MULTI-COURSE.md. Agregat 455′ dari
# dokumen detail bukan total yang dipakai.
DURATION_TARGETS = {
    "SCI-00": 70,
    "MTH-01": 150,
    "PHY-01": 80,
    "PHY-02": 120,
    "PHY-03": 140,
}
EXPECTED_TOTAL_MINUTES = sum(DURATION_TARGETS.values())
LESSON_TYPES = {
    "concept", "simulation", "worked_example", "prediction", "challenge", "review",
}
QUESTION_TYPES = {
    "mcq", "numeric_unit", "direction", "order", "select_two",
    "find_error", "short_reasoning", "sim_param",
}
DIFFICULTIES = {"easy", "medium", "hard"}

BANNED_RE = re.compile(
    r"(?<![A-Za-z0-9_])(?:xp|x_local|local_xp|score_local)(?![A-Za-z0-9_])",
    re.IGNORECASE,
)
CJK_RE = re.compile(
    r"[\u1100-\u11ff\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\uac00-\ud7af]"
)
POWER_QUESTION_RE = re.compile(r"Berapa\s+(daya\w*|energi\w*)\b.*\?\s*$", re.IGNORECASE)

# Angka kanonik v1.0.0. Nilai ini tidak boleh diganti oleh angka ilustratif.
CANONICAL_EXPECTATIONS = {
    "PHY-03-Q17": {
        "lesson": "PHY-03-C3-L07",
        "given": {"N": 500, "A_m2": 0.002, "length_cm": 25, "dI_dt_A_s": 20},
        "results": {"L_H": 0.002513, "emf_mV": 50.3,
                    "direction": "menentang kenaikan arus"},
        "display": {"A": "2 × 10⁻³ m²", "length": "25 cm"},
        "markers": ["2 × 10⁻³ m²", "25 cm", "2,513 × 10⁻³ H", "50,3 mV",
                    "menentang kenaikan arus"],
    },
    "PHY-03-Q18": {
        "lesson": "PHY-03-C3-L08",
        "given": {"length_cm": 50, "v_m_s": 10, "B_T": 0.4, "R_ohm": 5},
        "results": {"emf_V": 2.0, "I_A": 0.40, "direction": "Q→P",
                    "rotation": "CCW", "power_W": 0.80, "power_unit": "W"},
        "display": {"length": "50 cm"},
        "markers": ["50 cm", "10 m/s", "0,4 T", "5 Ω", "2,0 V", "0,40 A",
                    "Q→P", "CCW", "0,80 W"],
    },
    "PHY-03-Q19": {
        "lesson": "PHY-03-C3-L09",
        "given": {"I_P_A": 0.4, "d_cm": 10, "F_per_length": 4e-7,
                  "F_per_length_unit": "N/m", "relation": "tolak"},
        "results": {"I_Q_A": 0.50, "direction": "ke bawah"},
        "display": {"d": "10 cm", "force": "4 × 10⁻⁷ N/m"},
        "markers": ["0,4 A", "10 cm", "4 × 10⁻⁷ N/m", "tolak", "0,50 A",
                    "ke bawah"],
    },
    "PHY-03-Q20": {
        "lesson": "PHY-03-C3-L10",
        "given": {"N_p": 400, "N_s": 2000, "V_p_V": 110, "I_p_A": 4},
        "results": {"k": 5, "V_s_V": 550, "I_s_A": 0.80,
                    "power_W": 440, "power_unit": "W"},
        "display": {},
        "markers": ["400", "2000", "110 V", "4 A", "k = 5", "550 V",
                    "0,80 A", "440 W"],
    },
}

REQUIRED_LESSON_FIELDS = (
    "id", "course_id", "chapter", "lesson_type", "objectives", "prerequisites",
    "blocks", "questions", "hints", "feedback_map", "explanation_steps",
    "cfu", "tags", "estimated_seconds", "difficulty", "unit", "answer_key",
    "image", "mastery_weight", "template_version", "x-code", "x-title",
    "x-concepts", "x-external-id", "x-chapter-code", "x-sequence", "x-maps_to",
)


def iter_lessons(data):
    """Kembalikan semua lesson lintas course dan chapter."""
    for course in data.get("courses", []) or []:
        if not isinstance(course, dict):
            continue
        for chapter in course.get("chapters", []) or []:
            if not isinstance(chapter, dict):
                continue
            for lesson in chapter.get("lessons", []) or []:
                if isinstance(lesson, dict):
                    yield course, chapter, lesson


def walk_strings(obj, path="$"):
    """Yield (path, string) untuk setiap nilai string di dalam dokumen."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield from walk_strings(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from walk_strings(value, f"{path}[{index}]")
    elif isinstance(obj, str):
        yield path, obj


def walk_keys(obj, path="$"):
    """Yield (path, kunci) untuk setiap kunci objek di dalam dokumen."""
    if isinstance(obj, dict):
        for key, value in obj.items():
            yield f"{path}.{key}", str(key)
            yield from walk_keys(value, f"{path}.{key}")
    elif isinstance(obj, list):
        for index, value in enumerate(obj):
            yield from walk_keys(value, f"{path}[{index}]")


def _duplicates(values):
    return sorted(code for code, count in Counter(values).items() if count > 1)


def _answer_unit(question, lesson):
    answer = question.get("answer")
    if isinstance(answer, dict) and answer.get("unit"):
        return answer["unit"]
    if question.get("unit"):
        return question["unit"]
    return lesson.get("unit")


def validate(data):
    """Kembalikan daftar temuan. Daftar kosong berarti konten valid."""
    errors = []
    if not isinstance(data, dict):
        return ["dokumen bukan objek JSON"]

    if data.get("template_version") != TEMPLATE_VERSION:
        errors.append("template_version harus '1.0.0'")
    if data.get("tag_group") != "Akademi":
        errors.append("tag_group harus 'Akademi'")

    courses = data.get("courses")
    if not isinstance(courses, list):
        return errors + ["kunci 'courses' harus berupa daftar"]
    if len(courses) != EXPECTED_COURSES:
        errors.append(f"jumlah course harus {EXPECTED_COURSES}, diperoleh {len(courses)}")

    lessons = [lesson for _, _, lesson in iter_lessons(data)]
    if len(lessons) != EXPECTED_LESSONS:
        errors.append(f"jumlah lesson harus {EXPECTED_LESSONS}, diperoleh {len(lessons)}")

    # Durasi memakai peta induk, bukan agregat 455′ dari dokumen detail.
    if data.get("total_minutes") != EXPECTED_TOTAL_MINUTES:
        errors.append(
            f"total_minutes harus {EXPECTED_TOTAL_MINUTES}, diperoleh {data.get('total_minutes')!r}"
        )
    minutes_by_course = {}
    for course, _, lesson in iter_lessons(data):
        code = course.get("code") if isinstance(course, dict) else None
        seconds = lesson.get("estimated_seconds")
        if isinstance(seconds, (int, float)):
            minutes_by_course[code] = minutes_by_course.get(code, 0) + seconds / 60
    for course in courses:
        if not isinstance(course, dict):
            continue
        code = course.get("code")
        expected = DURATION_TARGETS.get(code)
        if expected is None:
            errors.append(f"course {code}: tidak memiliki target durasi kanonik")
            continue
        actual = minutes_by_course.get(code)
        if actual != expected:
            errors.append(
                f"course {code}: total durasi lesson harus {expected} menit, diperoleh {actual}"
            )
        if course.get("duration_minutes") != expected:
            errors.append(
                f"course {code}: duration_minutes harus {expected}, "
                f"diperoleh {course.get('duration_minutes')!r}"
            )
    grand_total = sum(minutes_by_course.values())
    if grand_total != EXPECTED_TOTAL_MINUTES:
        errors.append(
            f"total durasi lesson harus {EXPECTED_TOTAL_MINUTES} menit, diperoleh {grand_total}"
        )

    problems = data.get("problems")
    if not isinstance(problems, list):
        errors.append("kunci 'problems' harus berupa daftar")
        problems = []
    if len(problems) != len(lessons):
        errors.append(
            f"jumlah problem harus sama dengan lesson ({len(lessons)}), diperoleh {len(problems)}"
        )

    # Kode unik: course, chapter, lesson, problem, dan gabungan semuanya.
    namespaces = {"course": [], "chapter": [], "lesson": [], "problem": []}
    for course in courses:
        if not isinstance(course, dict):
            errors.append("entri course bukan objek")
            continue
        namespaces["course"].append(str(course.get("code", "")))
        chapters = course.get("chapters")
        if not isinstance(chapters, list):
            errors.append(f"course {course.get('code')}: chapters bukan daftar")
            continue
        for chapter in chapters:
            if not isinstance(chapter, dict):
                errors.append(f"course {course.get('code')}: chapter bukan objek")
                continue
            namespaces["chapter"].append(str(chapter.get("code", "")))
    for lesson in lessons:
        namespaces["lesson"].append(str(lesson.get("x-code", "")))
    for problem in problems:
        if not isinstance(problem, dict):
            errors.append("entri problem bukan objek")
            continue
        namespaces["problem"].append(str(problem.get("code", "")))
    for namespace, values in namespaces.items():
        if "" in values:
            errors.append(f"kode {namespace} kosong ditemukan")
        dupes = _duplicates(values)
        if dupes:
            errors.append(f"kode {namespace} duplikat: {', '.join(dupes)}")
    combined = [code for values in namespaces.values() for code in values if code]
    dupes = _duplicates(combined)
    if dupes:
        errors.append(f"kode lintas objek duplikat: {', '.join(dupes)}")

    lesson_by_code = {lesson.get("x-code"): lesson for lesson in lessons}
    problem_by_code = {
        problem.get("code"): problem for problem in problems if isinstance(problem, dict)
    }

    # Struktur lesson mengikuti SCHEMA-LESSON.json (subset yang dapat dicek offline).
    for lesson in lessons:
        code = lesson.get("x-code", "<tanpa kode>")
        missing = [field for field in REQUIRED_LESSON_FIELDS if field not in lesson]
        if missing:
            errors.append(f"lesson {code}: field wajib hilang: {', '.join(missing)}")
        ltype = lesson.get("lesson_type")
        if ltype not in LESSON_TYPES:
            errors.append(f"lesson {code}: lesson_type tidak valid: {ltype!r}")
        if str(code).startswith("PHY-03-") and ltype not in LESSON_TYPES:
            errors.append(f"lesson {code}: tipe di luar enam tipe kanonik PHY-03")
        if lesson.get("template_version") != TEMPLATE_VERSION:
            errors.append(f"lesson {code}: template_version bukan 1.0.0")
        if lesson.get("difficulty") not in DIFFICULTIES:
            errors.append(f"lesson {code}: difficulty tidak valid")
        seconds = lesson.get("estimated_seconds")
        if not isinstance(seconds, int) or not 60 <= seconds <= 900:
            errors.append(f"lesson {code}: estimated_seconds di luar 60..900")
        weight = lesson.get("mastery_weight")
        if not isinstance(weight, (int, float)) or not 0 < weight <= 1:
            errors.append(f"lesson {code}: mastery_weight di luar (0, 1]")
        questions = lesson.get("questions")
        if not isinstance(questions, list) or not questions:
            errors.append(f"lesson {code}: minimal satu questions wajib ada")
        else:
            for question in questions:
                if not isinstance(question, dict):
                    errors.append(f"lesson {code}: soal bukan objek")
                    continue
                qtype = question.get("type")
                if qtype not in QUESTION_TYPES:
                    errors.append(f"lesson {code}: tipe soal tidak valid: {qtype!r}")
                if qtype in ("mcq", "direction", "select_two") and not question.get("options"):
                    errors.append(f"lesson {code}: opsi wajib untuk {qtype}")
                if qtype in ("numeric_unit", "sim_param"):
                    if not question.get("unit") or "tolerance" not in question:
                        errors.append(f"lesson {code}: unit dan tolerance wajib untuk {qtype}")
                    answer = question.get("answer")
                    if not isinstance(answer, dict) or not answer.get("unit"):
                        errors.append(f"lesson {code}: jawaban numerik wajib memuat unit")
        answer_key = lesson.get("answer_key")
        if not isinstance(answer_key, dict) or not answer_key:
            errors.append(f"lesson {code}: answer_key wajib ada")
        else:
            for qid, entry in answer_key.items():
                if not isinstance(entry, dict) or entry.get("x-access") != "server_only":
                    errors.append(
                        f"lesson {code}: answer_key[{qid}] belum ditandai server_only"
                    )
        hints = lesson.get("hints")
        if not isinstance(hints, list) or not hints:
            errors.append(f"lesson {code}: hints wajib ada")
        elif any(not isinstance(group, list) or len(group) != 3 for group in hints):
            errors.append(f"lesson {code}: setiap hints harus memuat tiga level")
        blocks = lesson.get("blocks")
        if not isinstance(blocks, list) or len(blocks) < 2:
            errors.append(f"lesson {code}: minimal dua blocks wajib ada")

    # Problem: kunci jawaban server-only dan metadata stabil.
    for problem in problems:
        if not isinstance(problem, dict):
            continue
        code = problem.get("code", "<tanpa kode>")
        if not problem.get("xml_id"):
            errors.append(f"problem {code}: xml_id wajib ada")
        if not problem.get("lesson_code") or problem["lesson_code"] not in lesson_by_code:
            errors.append(f"problem {code}: lesson_code tidak dikenal")
        if problem.get("template_version") != TEMPLATE_VERSION:
            errors.append(f"problem {code}: template_version bukan 1.0.0")
        if problem.get("type") not in QUESTION_TYPES:
            errors.append(f"problem {code}: type tidak valid")
        answer_key = problem.get("answer_key")
        if not isinstance(answer_key, dict) or answer_key.get("x-access") != "server_only":
            errors.append(f"problem {code}: answer_key belum ditandai server_only")

    # Empat angka kanonik: nilai, tampilan, cermin problem, dan teks lesson.
    canonical = data.get("canonical_problems")
    if not isinstance(canonical, list) or len(canonical) != len(CANONICAL_EXPECTATIONS):
        errors.append("canonical_problems harus memuat empat entri kanonik")
        canonical = []
    canonical_by_code = {
        item.get("code"): item for item in canonical if isinstance(item, dict)
    }
    for code, spec in CANONICAL_EXPECTATIONS.items():
        entry = canonical_by_code.get(code)
        if not isinstance(entry, dict):
            errors.append(f"angka kanonik {code} hilang")
            continue
        for section in ("given", "results"):
            actual = entry.get(section)
            if not isinstance(actual, dict):
                errors.append(f"{code}: {section} hilang")
                continue
            for key, expected in spec[section].items():
                if key not in actual:
                    errors.append(f"{code}: {section}.{key} hilang")
                elif actual[key] != expected:
                    errors.append(
                        f"{code}: {section}.{key} harus {expected!r}, diperoleh {actual[key]!r}"
                    )
        display = entry.get("given", {}).get("display", {})
        for key, expected in spec["display"].items():
            if display.get(key) != expected:
                errors.append(f"{code}: tampilan {key} harus {expected!r}")
        problem = problem_by_code.get(code)
        if not isinstance(problem, dict):
            errors.append(f"problem kanonik {code} hilang dari daftar problems")
        elif problem.get("canonical_data") != entry:
            errors.append(f"problem {code}: canonical_data tidak cocok dengan canonical_problems")
        lesson = lesson_by_code.get(spec["lesson"])
        if not isinstance(lesson, dict):
            errors.append(f"lesson kanonik {spec['lesson']} hilang")
        else:
            maps_to = [str(item) for item in lesson.get("x-maps_to", [])]
            if code[-2:] not in maps_to:
                errors.append(f"lesson {spec['lesson']}: x-maps_to belum memuat {code[-2:]}")
            blob = json.dumps(lesson, ensure_ascii=False)
            for marker in spec["markers"]:
                if marker not in blob:
                    errors.append(f"lesson {spec['lesson']}: penanda kanonik {marker!r} hilang")

    # Satuan: W untuk daya, J untuk energi. V·A/V·A·s hanya catatan.
    units = data.get("units")
    if not isinstance(units, dict):
        errors.append("kunci 'units' hilang")
    else:
        if units.get("power") != "W":
            errors.append("satuan daya harus 'W'")
        if units.get("energy") != "J":
            errors.append("satuan energi harus 'J'")
        notes = units.get("notes_only")
        if not isinstance(notes, list) or not set(notes).issubset({"V·A", "V·A·s"}):
            errors.append("notes_only hanya boleh memuat V·A dan V·A·s")
    for path, text in walk_strings(data):
        if "V·A" in text and not path.startswith("$.units.notes_only"):
            errors.append(f"{path}: V·A/V·A·s hanya boleh menjadi catatan pembahasan")
    for lesson in lessons:
        for question in lesson.get("questions", []) or []:
            if not isinstance(question, dict):
                continue
            match = POWER_QUESTION_RE.search(str(question.get("stem", "")))
            if not match:
                continue
            expected = "W" if match.group(1).lower().startswith("daya") else "J"
            actual = _answer_unit(question, lesson)
            if actual != expected:
                errors.append(
                    f"lesson {lesson.get('x-code')}: satuan jawaban harus {expected}, diperoleh {actual!r}"
                )

    # Teks Indonesia, tanpa CJK, tanpa identifier gamification terlarang.
    for path, text in walk_strings(data):
        if CJK_RE.search(text):
            errors.append(f"{path}: memuat aksara CJK")
        if BANNED_RE.search(text):
            errors.append(f"{path}: memuat identifier terlarang")
    for path, key in walk_keys(data):
        if BANNED_RE.search(key):
            errors.append(f"{path}: kunci terlarang {key!r}")

    # Kebijakan kunci jawaban.
    policy = data.get("answer_key_policy")
    if not isinstance(policy, dict) or policy.get("access") != "server_only":
        errors.append("answer_key_policy.access harus 'server_only'")
    else:
        groups = set(policy.get("allowed_groups", []) or [])
        if not {"akademi.group_teacher", "base.group_system"}.issubset(groups):
            errors.append("answer_key_policy.allowed_groups harus memuat teacher dan admin")

    return errors


def structure_fingerprint(data):
    """Sidik jari deterministik untuk uji idempotensi struktur data."""
    payload = {
        "courses": [course.get("code") for course in data.get("courses", [])],
        "chapters": [
            [course.get("code"), chapter.get("code")]
            for course in data.get("courses", [])
            for chapter in course.get("chapters", [])
        ],
        "lessons": [
            [lesson.get("x-code"), lesson.get("lesson_type"),
             lesson.get("estimated_seconds"), lesson.get("x-concepts")]
            for _, _, lesson in iter_lessons(data)
        ],
        "problems": [
            [problem.get("code"), problem.get("lesson_code"), problem.get("xml_id")]
            for problem in data.get("problems", [])
        ],
        "canonical": [
            [entry.get("code"), entry.get("results")]
            for entry in data.get("canonical_problems", [])
        ],
    }
    encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    path = Path(args[0]) if args else DEFAULT_CONTENT
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"GAGAL: {path}: {exc}", file=sys.stderr)
        return 1

    errors = validate(data)
    if errors:
        for error in errors:
            print(f"GAGAL: {error}", file=sys.stderr)
        print(f"Validasi gagal: {len(errors)} temuan.", file=sys.stderr)
        return 1

    lessons = [lesson for _, _, lesson in iter_lessons(data)]
    chapters = sum(len(course.get("chapters", [])) for course in data["courses"])
    print(
        "Validasi berhasil: "
        f"{len(data['courses'])} course, {chapters} chapter, "
        f"{len(lessons)} lesson, {len(data['problems'])} problem, "
        f"{data.get('total_minutes')} menit, "
        f"{len(data['canonical_problems'])} angka kanonik."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
