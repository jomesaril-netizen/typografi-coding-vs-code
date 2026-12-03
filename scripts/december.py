"""Build the word-timed timeline for the December close-up template."""

from pathlib import PurePath


# Poses from the original 32.3-second December cut, in milliseconds.
CAMERA = (
    (0, 8, 8, -5, 2.63),
    (4600, 14, -9, 4, 2.90),
    (9100, 9, 6, -6, 2.72),
    (14500, 12, -7, 3, 2.88),
    (19100, 10, 7, -4, 2.56),
    (22300, 8, 3, -4, 2.65),
    (23750, 8, 3, -4, 1.43),
    (25000, 13, -9, 5, .96),
    (26300, 8, 3, -4, 2.62),
    (31000, 10, 5, -3, 2.68),
    (32300, 9, 5, -3, 2.68),
)
OPENERS = ("dengar", "ingat", "cerita", "jalan", "nyala")
CHAINS = ("lanjut", "sambung", "simpan")
COLORS = ("str", "fn", "kw", "var", "fn", "str", "kw", "err")


def timeline_for(song, *, closeup=False):
    duration = song["duration"] * 1000
    rate = duration / CAMERA[-1][0]
    stem = PurePath(song["file"]).stem
    profile = song.get("codeProfile")
    header = profile["example"].splitlines()[0] if profile else f"fn {stem}() {{"
    lines = [dict(
        id="header", instant=True, appearAtMs=0,
        tokens=[dict(text=header, role="type")],
    )]
    previous_end = 0
    verse_index = -1
    cues = song["cues"]
    for index, cue in enumerate(cues):
        words = cue["words"]
        verse = words[0]["line"]
        continuation = index > 0 and verse == cues[index - 1]["words"][0]["line"]
        ends_verse = index == len(cues) - 1 or verse != cues[index + 1]["words"][0]["line"]
        if not continuation:
            verse_index += 1
        name = CHAINS[index % len(CHAINS)] if continuation else OPENERS[verse_index % len(OPENERS)]
        dot = "." if continuation else ""
        prefix = profile["prefix"] if profile else f'{dot}{name}("'
        suffix = profile["suffix"] if profile else ('");' if ends_verse else '")')
        vocal_start = cue["at"] * 1000
        # Leave room for the caret to return before a new prefix, while
        # reserving part of the gap to type the prefix before the vocal.
        handoff = min(155, (vocal_start - previous_end) * .6) if index else 0
        start = max(previous_end + handoff, vocal_start - (390 if index else 640))
        first_span = words[0]["end"] * 1000 - vocal_start
        prefix_end = max(vocal_start, start + min(100, first_span * .28))
        if closeup:
            start = max(0, vocal_start - 360) if not index else min(
                vocal_start, max(previous_end + 250, vocal_start - 225)
            )
            prefix_end = vocal_start
        tokens = []
        if len(prefix) > 2:
            split_fraction = .5 if closeup else (len(prefix) - 2) / len(prefix)
            split = start + (prefix_end - start) * split_fraction
            tokens.append(dict(text=prefix[:-2], role="fn", startMs=start, endMs=split))
            tokens.append(dict(text=prefix[-2:], role="gold", startMs=split, endMs=prefix_end))
        else:
            tokens.append(dict(text=prefix, role="gold", startMs=start, endMs=prefix_end))
        first_lyric = len(tokens)
        color = COLORS[index % len(COLORS)]
        for i, word in enumerate(words):
            text = word.get("display", word["word"].replace("\\", "\\\\").replace('"', '\\"'))
            text = (" " if i else "") + text
            word_start = max(prefix_end, word["start"] * 1000)
            word_end = word["end"] * 1000
            reserve = min(105, (word_end - word_start) * .28) if i == len(words) - 1 else 0
            if closeup:
                typed_end = min(word_end, word_start + len(text) * 112)
            else:
                typed_end = min(word_end - reserve, word_start + len(text) * 60)
            tokens.append(dict(
                text=text, role=color, lyric=True, startMs=word_start,
                endMs=typed_end, squiggle=color == "err",
            ))
        end = min(cue["end"] * 1000, typed_end + 105)
        if closeup:
            next_onset = cues[index + 1]["at"] * 1000 if index + 1 < len(cues) else duration
            end = min(next_onset, typed_end + 90)
        tokens.append(dict(text=suffix, role="gold", startMs=typed_end, endMs=end))
        line = dict(
            id=f"line{index}", indent=2 if continuation and not profile else 1,
            startMs=start, endMs=end, tokens=tokens,
        )
        if not closeup and index % 8 == 2 and prefix_end - start >= 210:
            line["autocomplete"] = dict(
                triggerMs=start + 100, endMs=prefix_end - 50,
                items=[prefix.rstrip('("'), song["file"]],
            )
        if index % 8 == 6:
            line["selection"] = dict(
                tokenIndex=first_lyric, startMs=tokens[first_lyric]["startMs"],
                endMs=tokens[first_lyric]["endMs"],
            )
        if index % 8 == 1 and not profile:
            line["inlayHint"] = dict(atMs=end, text="&str")
        lines.append(line)
        previous_end = end

    return dict(
        meta=dict(
            width=576, height=1024, durationMs=duration, filename=song["file"],
            project=stem, functionName=profile["name"] if profile else f"fn {stem}",
            terminalShowAtMs=23800 * rate, closeup=closeup,
            terminalCommand=f"> {song['file']}" if profile else "$ cargo run --release",
        ),
        lines=lines,
        camera=[
            dict(
                atMs=at * rate,
                rx=rx * .52 if closeup else rx,
                ry=ry * .36 if closeup else ry,
                rz=rz * .52 if closeup else rz,
                zoom=.95 + (zoom - 2) * .06 if closeup else zoom,
            )
            for at, rx, ry, rz, zoom in CAMERA
        ],
    )
