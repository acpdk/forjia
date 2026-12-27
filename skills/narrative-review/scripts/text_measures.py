"""What a program can count in the text of a game: long lines, monologues, repeated words.
Not a command."""

from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict

LONG_LINE_WORDS = 25  # a spoken line longer than this is a speech; common practice
LONG_SHARE = 0.10  # more than this share of long lines caps brevity; common practice
MONOLOGUE_RUN = 4  # this many lines in a row by one speaker is a wall of text; common practice
MIN_BARK_VARIANTS = 3  # dialogue-writing default (common practice)
VOICE_MIN_LINES = 5  # a speaker needs this many lines to be measured
VOICE_SPREAD = 0.15  # mean words per line of speakers within 15% of each other; common practice
CHOICE_RATIO = 2.0  # longest choice more than twice the shortest reads as the "right" one
WORD_RE = re.compile(r"[\w']+")


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def bark_set(row: dict) -> str | None:
    """bark.<who>.<situation>.<n> or kind=bark; the set is everything before the last part."""
    line_id = row.get("id", "")
    if row.get("kind", "").lower() == "bark" or line_id.startswith("bark."):
        return line_id.rsplit(".", 1)[0] if "." in line_id else line_id
    return None


def measure(rows: list[dict]) -> tuple[dict, dict[str, list[str]], list[str]]:
    """(measures, flags, hints). A flag caps its dimension; a hint only says where to look. Every
    measure counts words, lines or options, so it holds in any language that writes spaces."""
    spoken = [r for r in rows if r.get("speaker")]
    flags: dict[str, list[str]] = defaultdict(list)
    long_lines = [r["id"] for r in spoken if len(words(r["text"])) > LONG_LINE_WORDS]
    count = max(len(spoken), 1)
    if spoken and len(long_lines) / count > LONG_SHARE:
        flags["brevity"].append(f"{len(long_lines)} of {len(spoken)} spoken lines have more "
                                f"than {LONG_LINE_WORDS} words: {', '.join(long_lines[:5])}")

    walls, run_speaker, run_ids = [], None, []
    for row in [*spoken, {"speaker": None, "id": ""}]:
        if row["speaker"] == run_speaker and bark_set(row) is None:
            run_ids.append(row["id"])
            continue
        if len(run_ids) >= MONOLOGUE_RUN:
            walls.append(f"{run_ids[0]}..{run_ids[-1]} ({len(run_ids)} lines by {run_speaker})")
        run_speaker, run_ids = row["speaker"], [row["id"]]
    if walls:
        flags["flow"].append("walls of text: " + "; ".join(walls[:5]))

    sets = Counter(s for s in (bark_set(r) for r in rows) if s)
    thin = sorted(s for s, n in sets.items() if n < MIN_BARK_VARIANTS)
    if thin:
        flags["barks"].append(f"bark sets with fewer than {MIN_BARK_VARIANTS} variants: "
                              + ", ".join(thin[:8]))
    texts = Counter(" ".join(words(r["text"].lower())) for r in rows if bark_set(r))
    repeated = [t for t, n in texts.items() if n > 1 and t]
    if repeated:
        flags["barks"].append(f"{len(repeated)} bark text(s) used under more than one id")

    per_speaker: dict[str, list[int]] = defaultdict(list)
    for row in spoken:
        if row["speaker"].lower() != "player" and bark_set(row) is None:
            per_speaker[row["speaker"]].append(len(words(row["text"])))
    means = {s: statistics.mean(v) for s, v in per_speaker.items() if len(v) >= VOICE_MIN_LINES}
    spread, hints = None, []
    if len(means) >= 2:
        values = list(means.values())
        spread = (max(values) - min(values)) / max(statistics.mean(values), 1)
        if spread < VOICE_SPREAD:
            hints.append(f"voice: speakers {', '.join(sorted(means))} use the same sentence length "
                         f"(spread {spread:.2f} < {VOICE_SPREAD}): read them with the names hidden")

    choices: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        if row.get("kind", "").lower() == "choice" and "." in row["id"]:
            choices[row["id"].rsplit(".", 1)[0]].append(len(row["text"]))
    lopsided = [g for g, lengths in choices.items()
                if len(lengths) > 1 and max(lengths) > CHOICE_RATIO * max(min(lengths), 1)]
    if lopsided:
        flags["choices"].append("choice options of very different length (the long one reads "
                                "as the right one): " + ", ".join(sorted(lopsided)[:5]))

    measures = {"lines": len(rows), "spoken_lines": len(spoken),
                "speakers": len({r["speaker"] for r in spoken}),
                "long_line_share": round(len(long_lines) / count, 3) if spoken else 0.0,
                "walls_of_text": len(walls), "bark_sets": len(sets),
                "thin_bark_sets": len(thin),
                "voice_spread": None if spread is None else round(spread, 3),
                "mean_words_per_speaker": {s: round(m, 1) for s, m in sorted(means.items())},
                "choice_groups": len(choices)}
    return measures, dict(flags), hints
