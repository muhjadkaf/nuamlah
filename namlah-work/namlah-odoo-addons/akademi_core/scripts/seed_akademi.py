#!/usr/bin/env python3
"""Seed draft kurikulum akademi_core ke dalam Odoo 20 website_slides.

Dijalankan dari ``odoo shell``::

    python odoo-bin shell -d nml --no-http \
        < namlah-odoo-addons/akademi_core/scripts/seed_akademi.py

Skrip ini tidak mengimpor ``odoo`` sehingga dapat diuji dengan env palsu.
Semua objek memakai XML ID stabil di modul ``akademi_core`` dan dibuat ulang
secara idempoten lewat ``ir.model.data``. Tidak ada objek yang dipublish.
"""

from __future__ import annotations

import html
import json
from pathlib import Path

MODULE = "akademi_core"
CONTENT_PATH = Path(__file__).resolve().parents[1] / "content" / "curriculum.json"
DIFFICULTY_TO_INT = {"easy": 2, "medium": 3, "hard": 4}
SEED_MODELS = (
    "slide.channel.tag.group",
    "slide.channel.tag",
    "slide.channel",
    "slide.slide",
    "akademi.problem",
)


def load_curriculum(path=CONTENT_PATH):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _model(env, model_name):
    """Ambil model bila tersedia di registry (fake env pun didukung)."""
    try:
        return env[model_name]
    except KeyError:
        return None


def _fields_of(model):
    return set(getattr(model, "_fields", None) or ())


def _supported(model, values):
    """Buang field yang tidak ada pada model agar seed tahan perbedaan skema."""
    fields = _fields_of(model)
    return {key: value for key, value in values.items() if key in fields}


def draft_values(env, model_name):
    """Nilai yang menjamin draft: aktif, tidak terbit, tidak tampil di web."""
    model = _model(env, model_name)
    if model is None:
        return {}
    fields = _fields_of(model)
    values = {}
    if "active" in fields:
        values["active"] = True
    if "is_published" in fields:
        values["is_published"] = False
    if "website_published" in fields:
        values["website_published"] = False
    return values


def ensure_external_id(env, module, name, model, res_id):
    """Idempotensi gaya ir.model.data, mengikuti pola helpers.py namlah_api."""
    row = env["ir.model.data"].search([
        ("module", "=", module),
        ("name", "=", name),
        ("model", "=", model),
    ], limit=1)
    if isinstance(row, (list, tuple)):
        row = row[0] if row else None
    if row:
        if getattr(row, "res_id", res_id) != res_id:
            row.write({"res_id": res_id})
        return res_id
    env["ir.model.data"].create({
        "module": module,
        "name": name,
        "model": model,
        "res_id": res_id,
        "noupdate": True,
    })
    return res_id


def resolve_external_id(env, module, name, model):
    """Cari res_id dari XML ID; mengikuti pola helpers.py namlah_api."""
    row = env["ir.model.data"].search([
        ("module", "=", module),
        ("name", "=", name),
        ("model", "=", model),
    ], limit=1)
    if isinstance(row, (list, tuple)):
        row = row[0] if row else None
    return row.res_id if row else None


def _new_summary():
    summary = {"created": 0, "skipped": 0, "per_model": {}, "missing_models": []}
    for model_name in SEED_MODELS:
        summary["per_model"][model_name] = {"created": 0, "skipped": 0}
    return summary


def _bump(summary, model_name, status):
    summary[status] += 1
    counters = summary["per_model"].setdefault(model_name, {"created": 0, "skipped": 0})
    counters[status] += 1


def upsert(env, summary, model_name, name, create_values, update_values=None):
    """Buat sekali per XML ID; bila sudah ada, perbarui tanpa menduplikasi."""
    model = _model(env, model_name)
    if model is None:
        if model_name not in summary["missing_models"]:
            summary["missing_models"].append(model_name)
        _bump(summary, model_name, "skipped")
        return None, "skipped"

    existing_id = resolve_external_id(env, MODULE, name, model_name)
    if existing_id:
        record = model.browse(existing_id)
        exists = getattr(record, "exists", None)
        if record and (exists() if exists else True):
            if update_values is not None:
                record.write(_supported(model, update_values))
            _bump(summary, model_name, "skipped")
            return record, "skipped"

    record = model.create(_supported(model, create_values))
    ensure_external_id(env, MODULE, name, model_name, record.id)
    _bump(summary, model_name, "created")
    return record, "created"


def _escape(value):
    return html.escape("" if value is None else str(value), quote=True)


def _paragraph(text):
    return f"<p>{_escape(text)}</p>"


def lesson_html(lesson):
    """HTML aman untuk slide article; tidak pernah memuat answer_key."""
    parts = ["<section>", f"<h2>{_escape(lesson.get('x-title') or lesson.get('id'))}</h2>"]
    for question in lesson.get("questions", []) or []:
        if isinstance(question, dict):
            parts.append(_paragraph(question.get("stem", "")))
    for block in (lesson.get("blocks", []) or [])[:2]:
        if isinstance(block, dict):
            parts.append(_paragraph(block.get("body", "")))
    parts.append("</section>")
    return "".join(parts)


def problem_values(env, problem, lesson, channel):
    model = _model(env, "akademi.problem")
    fields = _fields_of(model) if model is not None else set()
    answer = problem.get("answer")
    unit = (
        answer.get("unit")
        if isinstance(answer, dict) and answer.get("unit")
        else (lesson.get("unit") or "1")
    )
    lesson_title = lesson.get("x-title") or problem.get("lesson_code") or problem["code"]
    values = {
        "name": f"{problem['code']} — {lesson_title}",
        "code": problem["code"],
        "slide_id": lesson.get("_seed_id"),
        "concept": problem.get("concept") or "C",
        "type": problem.get("type"),
        "stem_html": _paragraph(problem.get("stem", "")),
        "choices_json": json.dumps(problem.get("options", []), ensure_ascii=False),
        "answer_key_json": json.dumps(problem.get("answer_key", {}), ensure_ascii=False),
        "explanation_html": "<ol>" + "".join(
            f"<li>{_escape(step)}</li>" for step in problem.get("explanation", [])
        ) + "</ol>",
        "feedback_map_json": json.dumps(problem.get("feedback_map", {}), ensure_ascii=False),
        "hints_json": json.dumps(problem.get("hints", []), ensure_ascii=False),
        "prerequisites_json": json.dumps(lesson.get("prerequisites", []), ensure_ascii=False),
        "difficulty": DIFFICULTY_TO_INT.get(lesson.get("difficulty"), 2),
        "variant_seed": problem.get("variant_seed", ""),
        "mastery_weight": problem.get("mastery_weight", 1.0),
        "template_version": problem.get("template_version", "1.0.0"),
        "unit": unit,
        "active": True,
    }
    if channel is not None:
        field = (getattr(model, "_fields", {}) or {}).get("course_id") if model else None
        is_related = bool(getattr(field, "related", None))
        if "course_id" in fields and not is_related:
            values["course_id"] = channel.id
    if "review_only" in fields:
        values["review_only"] = False
    return _supported(model, values) if model is not None else values


def seed(env):
    """Masukkan seluruh kurikulum sebagai draft. Mengembalikan ringkasan."""
    data = load_curriculum()
    summary = _new_summary()

    group, _ = upsert(
        env, summary, "slide.channel.tag.group", "tag_group_akademi",
        {
            "name": data.get("tag_group", "Akademi"),
            "sequence": 10,
            "is_published": False,
            "website_published": False,
        },
        {
            "name": data.get("tag_group", "Akademi"),
            "is_published": False,
            "website_published": False,
        },
    )

    tags = {}
    for course in data["courses"]:
        if group is None:
            break
        tag_name = course["tag"]["external_id"]
        tag_values = {
            "name": course["code"],
            "sequence": 10,
            "group_id": group.id,
            "is_published": False,
            "website_published": False,
        }
        tag, _ = upsert(
            env, summary, "slide.channel.tag", tag_name, tag_values,
            {"name": course["code"], "group_id": group.id,
             "is_published": False, "website_published": False},
        )
        tags[course["code"]] = tag

    difficulty_by_lesson = {}
    for course in data["courses"]:
        for chapter in course["chapters"]:
            for lesson in chapter["lessons"]:
                difficulty_by_lesson[lesson["x-code"]] = lesson.get("difficulty")

    problem_by_lesson = {problem["lesson_code"]: problem for problem in data["problems"]}

    for course_index, course in enumerate(data["courses"], start=1):
        channel_values = {
            "name": course["name"],
            "description": _paragraph(course.get("description", "")),
            "enroll": "invite",
            "visibility": "connected",
            "sequence": course_index * 10,
            "active": True,
            "is_published": False,
            "website_published": False,
        }
        tag = tags.get(course["code"])
        if tag is not None:
            channel_values["tag_ids"] = [(6, 0, [tag.id])]
        channel, _ = upsert(
            env, summary, "slide.channel", course["external_id"],
            channel_values, channel_values,
        )
        if channel is None:
            continue

        for chapter_index, chapter in enumerate(course["chapters"], start=1):
            chapter_seq = chapter_index * 100
            chapter_values = {
                "name": chapter["title"],
                "channel_id": channel.id,
                "is_category": True,
                "sequence": chapter_seq,
                "slide_category": "document",
                "is_preview": False,
                "active": True,
                "is_published": False,
                "website_published": False,
            }
            chapter_values.update(draft_values(env, "slide.slide"))
            chapter_record, _ = upsert(
                env, summary, "slide.slide", chapter["external_id"],
                chapter_values, chapter_values,
            )

            for lesson_index, lesson in enumerate(chapter["lessons"], start=1):
                lesson_values = {
                    "name": lesson.get("x-title") or lesson["id"],
                    "channel_id": channel.id,
                    "is_category": False,
                    "sequence": chapter_seq + lesson_index,
                    "slide_category": "article",
                    "html_content": lesson_html(lesson),
                    "completion_time": round(lesson.get("estimated_seconds", 300) / 60, 4),
                    "is_preview": False,
                    "active": True,
                    "is_published": False,
                    "website_published": False,
                }
                lesson_values.update(draft_values(env, "slide.slide"))
                lesson_record, _ = upsert(
                    env, summary, "slide.slide", lesson["x-external-id"],
                    lesson_values, lesson_values,
                )

                problem = problem_by_lesson.get(lesson["x-code"])
                if problem is None or lesson_record is None:
                    continue
                # Field turunan dipakai pembentuk nilai, bukan ditulis ke Odoo.
                lesson_with_id = dict(lesson)
                lesson_with_id["difficulty"] = difficulty_by_lesson.get(
                    lesson["x-code"], lesson.get("difficulty")
                )
                lesson_with_id["_seed_id"] = lesson_record.id
                problem_values_for_seed = problem_values(
                    env, problem, lesson_with_id, channel
                )
                upsert(
                    env, summary, "akademi.problem", problem["xml_id"],
                    problem_values_for_seed, problem_values_for_seed,
                )

    return summary


def print_summary(summary):
    print("Ringkasan seed akademi_core:")
    for model_name in SEED_MODELS:
        counters = summary["per_model"].get(model_name, {"created": 0, "skipped": 0})
        print(
            f"  {model_name}: dibuat {counters['created']}, "
            f"dilewati {counters['skipped']}"
        )
    print(f"  TOTAL: dibuat {summary['created']}, dilewati {summary['skipped']}")
    if summary["missing_models"]:
        print(
            "  Model belum tersedia (minta agen models/koordinator): "
            + ", ".join(summary["missing_models"])
        )
    print("  Status: semua course dan lesson draft; enroll invite; tidak ada publish.")


# ``env`` disuntikkan oleh odoo shell. Jangan menjalankan apa pun saat diimpor.
try:
    _shell_env = env  # noqa: F821
except NameError:
    _shell_env = None

if _shell_env is not None:
    print_summary(seed(_shell_env))
