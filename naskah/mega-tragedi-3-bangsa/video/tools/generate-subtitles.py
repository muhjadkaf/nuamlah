#!/usr/bin/env python3
"""Buat file SRT otomatis dari shot list episode Mega Tragedi 3 Bangsa.

Sumber: video/episodes/ep-XX.md (kolom Detik dan Voice-over).
Output: video/subtitles/ep-XX.srt.
"""

import argparse
import re
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
EPISODES = BASE / "episodes"
SUBTITLES = BASE / "subtitles"
MAX_CHARS = 42


def timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def split_vo(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    """Potong VO di batas kalimat/klausa, lalu kata bila perlu."""
    text = text.strip().strip('"').strip()
    sentences = re.split(r"(?<=[.!?])\s+", text)
    parts: list[str] = []
    for sentence in sentences:
        sentence = sentence.strip()
        if not sentence:
            continue
        if len(sentence) > max_chars:
            parts.extend(p.strip() for p in re.split(r"(?<=[,;:])\s+", sentence))
        else:
            parts.append(sentence)

    chunks: list[str] = []
    current = ""
    for part in parts:
        for word in part.split():
            candidate = f"{current} {word}".strip()
            if len(candidate) > max_chars and current:
                chunks.append(current)
                current = word
            else:
                current = candidate
    if current:
        chunks.append(current)
    return chunks or [text]


def parse_episode(path: Path) -> list[tuple[int, int, str]]:
    rows: list[tuple[int, int, str]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"^\|\s*\d+\s*\|", line):
            continue
        cols = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cols) < 6:
            continue
        match = re.match(r"(\d+)\s*[–-]\s*(\d+)", cols[1])
        if not match:
            continue
        start, end = int(match.group(1)), int(match.group(2))
        vo = cols[4].strip().strip('"').strip()
        if vo:
            rows.append((start, end, vo))
    return rows


def build_cues(rows: list[tuple[int, int, str]]) -> list[tuple[int, float, float, str]]:
    cues: list[tuple[int, float, float, str]] = []
    index = 1
    for start, end, vo in rows:
        chunks = split_vo(vo)
        weights = [max(1, len(c)) for c in chunks]
        total = sum(weights)
        cursor = float(start)
        for position, (chunk, weight) in enumerate(zip(chunks, weights)):
            duration = (end - start) * weight / total
            cue_end = float(end) if position == len(chunks) - 1 else cursor + duration
            if cue_end <= cursor:
                cue_end = min(cursor + 0.5, float(end))
            cues.append((index, cursor, cue_end, chunk))
            index += 1
            cursor = cue_end
    return cues


def render_srt(cues: list[tuple[int, float, float, str]]) -> str:
    blocks = []
    for index, start, end, text in cues:
        blocks.append(f"{index}\n{timestamp(start)} --> {timestamp(end)}\n{text}\n")
    return "\n".join(blocks)


def generate(episode: int) -> Path:
    source = EPISODES / f"ep-{episode:02d}.md"
    if not source.exists():
        raise FileNotFoundError(source)
    rows = parse_episode(source)
    if not rows:
        raise ValueError(f"Tidak ada baris shot ditemukan di {source}")
    SUBTITLES.mkdir(parents=True, exist_ok=True)
    target = SUBTITLES / f"ep-{episode:02d}.srt"
    target.write_text(render_srt(build_cues(rows)), encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="generate semua episode 01-12")
    parser.add_argument("--episode", type=int, help="generate satu episode, mis. 03")
    args = parser.parse_args()

    if not args.all and args.episode is None:
        parser.error("pilih --all atau --episode N")

    episodes = range(1, 13) if args.all else [args.episode]
    for episode in episodes:
        target = generate(episode)
        print(f"OK {target.name}")


if __name__ == "__main__":
    main()
