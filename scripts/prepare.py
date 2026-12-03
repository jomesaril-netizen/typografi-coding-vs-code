"""Prepare a local lyric project from a recording and matching lyric text."""

import argparse
import difflib
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import unicodedata
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from december import timeline_for

ROOT = Path(__file__).resolve().parents[1]
DECEMBER_PRESETS = {"december", "december-closeup"}
CODE_PRESETS = DECEMBER_PRESETS | {"dashboard", "macro-outro"}
AGENT = "typografi-coding-vs-code/1.1 (github.com/jomesaril-netizen/typografi-coding-vs-code)"
FFMPEG = os.environ.get("FFMPEG", "ffmpeg")
FFPROBE = os.environ.get("FFPROBE", "ffprobe")


def fetch(url):
    req = Request(url, headers={"User-Agent": AGENT})
    with urlopen(req, timeout=30) as response:
        return response.read()


def api(url, params):
    return json.loads(fetch(url + "?" + urlencode(params)))


def norm(value):
    return "".join(
        c for c in unicodedata.normalize("NFKC", value).casefold() if c.isalnum()
    )


def spotify(url):
    match = re.fullmatch(
        r"/(?:intl-[^/]+/)?track/([A-Za-z0-9]{22})/?", urlparse(url).path
    )
    if not match or urlparse(url).hostname != "open.spotify.com":
        raise ValueError(
            "Gunakan link track Spotify, atau masukkan judul dan --artist."
        )
    data = fetch("https://open.spotify.com/embed/track/" + match[1]).decode()
    script = re.search(
        r'<script[^>]+id="__NEXT_DATA__"[^>]*>(.*?)</script>', data, re.S
    )
    if not script:
        raise ValueError(
            "Metadata Spotify belum terbaca; agen perlu memeriksa halaman rilis."
        )
    entity = json.loads(script[1])["props"]["pageProps"]["state"]["data"]["entity"]
    return entity


def catalog(query, artist, country):
    data = api(
        "https://itunes.apple.com/search",
        dict(term=" ".join([query, artist]), entity="song", country=country, limit=35),
    )
    choices = []
    for item in data["results"]:
        title = item.get("trackName", "")
        core = re.sub(r"\s*\(feat\..*?\)", "", title, flags=re.I).strip()
        if norm(query) not in (norm(title), norm(core)):
            continue
        if artist and norm(artist) not in [
            norm(a)
            for a in [item["artistName"], *re.split(r", | & ", item["artistName"])]
        ]:
            continue
        choices.append(item)
    artists = {norm(c["artistName"]) for c in choices}
    if not choices or (not artist and len(artists) != 1):
        raise ValueError(
            "Rilis belum pasti. Kandidat: "
            + ", ".join(sorted({c["artistName"] for c in choices})[:6])
        )
    return choices[0]


def official_preview(track, seconds, start):
    urls = []
    # The official song page may offer a longer excerpt than the search API.
    try:
        page = fetch(
            "https://music.apple.com/us/song/" + str(track["trackId"])
        ).decode()
        urls = list(
            dict.fromkeys(
                html.unescape(u)
                for u in re.findall(
                    r'https://audio-ssl\.itunes\.apple\.com/[^"<>\s\\]+?\.m4a', page
                )
            )
        )
    except OSError:
        pass
    # Only accept previews sharing the selected catalog recording's asset folder.
    primary = track.get("previewUrl", "")
    if not primary:
        raise ValueError("Katalog tidak menyediakan preview untuk rilis ini.")
    urls = [u for u in urls if u.rsplit("/", 1)[0] == primary.rsplit("/", 1)[0]]
    ordered = [*urls, primary] if seconds + start > 30 else [primary, *urls]
    return list(dict.fromkeys(ordered))


def length(file):
    raw = subprocess.check_output(
        [
            FFPROBE,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "csv=p=0",
            str(file),
        ]
    )
    return float(raw.strip())


def get_lyrics(track, local):
    if local:
        return Path(local).read_text(encoding="utf-8-sig"), "supplied"
    title = re.sub(r"\s*\(feat\..*?\)", "", track["trackName"], flags=re.I).strip()
    artist = track["artistName"]
    found = api(
        "https://lrclib.net/api/search", dict(track_name=title, artist_name=artist)
    )
    candidates = [
        x
        for x in found
        if norm(x["trackName"]) in (norm(title), norm(track["trackName"]))
        and norm(artist)
        in (
            norm(x["artistName"]),
            norm(re.split(r", | feat\.? | & ", x["artistName"], flags=re.I)[0]),
        )
        and (x.get("plainLyrics") or x.get("syncedLyrics"))
    ]
    if not candidates:
        raise ValueError("Belum ada teks lirik yang cocok di katalog lirik.")
    best = min(
        candidates, key=lambda x: abs(x["duration"] - track["trackTimeMillis"] / 1000)
    )
    return best.get("plainLyrics") or best[
        "syncedLyrics"
    ], "https://lrclib.net/api/get/" + str(best["id"])


def align(asr, lyrics):
    # LRC times refer to the full release and cannot be applied directly to a preview.
    lines = [
        re.sub(r"\[\d+:\d+(?:[.:]\d+)?\]", "", line).strip()
        for line in lyrics.splitlines()
    ]
    tokens = [
        (word, i) for i, line in enumerate(lines) for word in line.split() if norm(word)
    ]
    heard = [w for w in asr if norm(w["word"]) and w["end"] > w["start"]]
    if not tokens or len(heard) < 3:
        raise ValueError("Terlalu sedikit kata vokal untuk dicocokkan.")
    # Accept short phonetic spelling errors only inside a strong contiguous
    # match. This also handles a preview starting midway through a verse.
    spoken = [norm(w["word"]) for w in heard]
    written = [norm(x[0]) for x in tokens]
    candidates = {}
    for start in range(len(tokens) - len(heard) + 1):
        window = written[start : start + len(heard)]
        exact = sum(a == b for a, b in zip(spoken, window))
        if exact < max(3, 0.60 * len(heard)):
            continue
        scores = [
            difflib.SequenceMatcher(None, a, b).ratio() for a, b in zip(spoken, window)
        ]
        score = sum(scores) / len(scores)
        if min(scores) >= 0.72 and score >= 0.86:
            candidates.setdefault(tuple(window), (score, start))
    if candidates:
        ranked = sorted(candidates.values(), reverse=True)
        if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 0.04:
            raise ValueError(
                "Dua versi teks hampir sama. Periksa kata yang berbeda di audio."
            )
        start = ranked[0][1]
        return [
            dict(word=v[0], line=v[1], start=w["start"], end=w["end"])
            for w, v in zip(heard, tokens[start:])
        ]
    matcher = difflib.SequenceMatcher(
        None,
        [norm(w["word"]) for w in heard],
        [norm(x[0]) for x in tokens],
        autojunk=False,
    )
    blocks = [b for b in matcher.get_matching_blocks() if b.size]
    covered = sum(b.size for b in blocks)
    if not blocks or covered / len(heard) < 0.78:
        raise ValueError(
            f"Hanya {covered}/{len(heard)} kata ASR cocok. Periksa transkrip dan versi lagu."
        )
    result = []
    prev_a = prev_b = None
    for a, b, n in blocks:
        if prev_a is not None:
            ha, lb = heard[prev_a:a], tokens[prev_b:b]
            if len(ha) != len(lb) or any(
                difflib.SequenceMatcher(None, norm(w["word"]), norm(v[0])).ratio()
                < 0.72
                for w, v in zip(ha, lb)
            ):
                raise ValueError(
                    "Ada kata hilang/berlebih atau urutan berbeda. Periksa audio dan transkrip."
                )
            result.extend(
                dict(word=v[0], line=v[1], start=w["start"], end=w["end"])
                for w, v in zip(ha, lb)
            )
        elif a:
            raise ValueError("Kata pembuka belum terkonfirmasi.")
        result.extend(
            dict(word=v[0], line=v[1], start=w["start"], end=w["end"])
            for w, v in zip(heard[a : a + n], tokens[b : b + n])
        )
        prev_a, prev_b = a + n, b + n
    if prev_a != len(heard):
        raise ValueError("Kata penutup belum terkonfirmasi.")
    return result


def find_full_recording(track, out):
    """Search artist uploads when the official preview cannot cover the clip."""
    tool = os.environ.get("YT_DLP", "yt-dlp")
    artist, title = track["artistName"], track["trackName"]
    core = re.sub(r"\s*\(feat\..*?\)", "", title, flags=re.I).strip()
    search = f"ytsearch5:{artist} {core} official audio"
    raw = subprocess.check_output(
        [tool, "--flat-playlist", "--dump-single-json", search], timeout=90
    )
    channels = {
        norm(artist + suffix)
        for suffix in ("", " - Topic", "VEVO", " Music", " Official")
    }
    for entry in json.loads(raw).get("entries") or []:
        if (
            not entry
            or norm(entry.get("channel") or entry.get("uploader") or "") not in channels
        ):
            continue
        name = re.sub(
            r"\s*[\[(]\s*(?:official (?:audio|music video|video|lyrics? video)|audio|lyrics? video)\s*[\])]",
            "",
            entry["title"],
            flags=re.I,
        )
        name = re.sub(r"^" + re.escape(artist) + r"\s*[-–:]\s*", "", name, flags=re.I)
        clean = re.search(r"[\[(]clean(?: version)?[\])]", name, re.I)
        if track.get("trackExplicitness") == "cleaned" and not clean:
            continue
        if clean:
            if track.get("trackExplicitness") == "explicit":
                continue
            name = name[: clean.start()] + name[clean.end() :]
        name = re.sub(r"\bft\.?\s+", "feat ", name, flags=re.I)
        if norm(name) not in {norm(title), norm(core)}:
            continue
        if abs((entry.get("duration") or 0) - track["trackTimeMillis"] / 1000) > 5:
            continue
        ident = entry.get("id", "")
        if not re.fullmatch(r"[\w-]{11}", ident):
            continue
        url = "https://www.youtube.com/watch?v=" + ident
        filename = subprocess.check_output(
            [
                tool,
                "--no-playlist",
                "-f",
                "bestaudio/best",
                "-o",
                str(out / "recording.%(ext)s"),
                "--print",
                "after_move:filepath",
                url,
            ],
            text=True,
            timeout=240,
        )
        return Path(filename.strip().splitlines()[-1]), url
    raise ValueError("Pencarian kanal artis belum menemukan rekaman yang cocok.")


def make_cues(words, duration, max_lyric_chars=26):
    groups = []
    last_end = 0
    for w in words:
        word, a, b = w["word"], w["start"], w["end"]
        if (
            not isinstance(word, str)
            or not word.strip()
            or any(c.isspace() for c in word)
            or not (last_end <= a < b <= duration)
        ):
            raise ValueError(f"Kata/timestamp tidak valid: {w!r}")
        if (
            not groups
            or groups[-1][-1]["line"] != w["line"]
            or (
                max_lyric_chars is not None
                and (
                    a - last_end > 0.6
                    or sum(len(x["word"]) + 1 for x in groups[-1]) + len(word) > max_lyric_chars
                )
            )
        ):
            groups.append([])
        groups[-1].append(w)
        last_end = b
    cues = []
    for group in groups:
        prefix = 'sing!("'
        text = prefix
        marks = []
        for i, w in enumerate(group):
            if i:
                # Hold the previous word across silence; expose separator on next onset.
                if w["start"] > marks[-1][0]:
                    marks.append([w["start"], len(text)])
                text += " "
            text += w["word"].replace("\\", "\\\\").replace('"', '\\"')
            marks.append([w["end"], len(text)])
        text += '");'
        cues.append(
            dict(
                at=group[0]["start"],
                end=group[-1]["end"],
                code=text,
                initialCount=len(prefix),
                sungCount=len(text) - 3,
                marks=marks[:-1],
                words=group,
            )
        )
    if not cues:
        raise ValueError("Tidak ada lirik untuk dirender.")
    return cues


def save(file, data):
    file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def code_profile(value):
    catalog = json.loads((ROOT / "assets/languages.json").read_text(encoding="utf-8"))
    name = value.strip().casefold()
    for key, profile in catalog["languages"].items():
        if name in {key, profile["name"].casefold(), *profile["aliases"]}:
            return key, profile
    raise ValueError(f"Bahasa kode '{value}' tidak dikenal. Pilih dari katalog bahasa.")


def code_literal(word, escape):
    if escape == "shell":
        return word.replace("'", "'\"'\"'")
    if escape == "single-double":
        return word.replace("'", "''")
    text = word.replace("\\", "\\\\")
    if escape in {"single-slash", "single-dollar"}:
        text = text.replace("'", "\\'")
    else:
        text = text.replace('"', '\\"')
    if escape in {"dollar", "single-dollar"}:
        return text.replace("$", "\\$")
    if escape == "hash":
        return text.replace("#{", "\\#{")
    return text


def script_json(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c")


def build(out, info, words):
    preset = info.get("preset", "december" if info.get("code_language") else "macro")
    dashboard_outro = preset == "macro-outro"
    uses_dashboard = dashboard_outro or preset == "dashboard"
    max_chars = 26
    if preset == "december-closeup":
        max_chars = None
    elif preset in {"december", "macro-outro"}:
        max_chars = 16
    song = dict(
        title=info["title"],
        artist=info["artist"],
        file=(re.sub(r"[^\w]+", "_", info["title"]).strip("_") or "lagu") + ".rs",
        duration=info["duration"],
        audio="clip.m4a",
        offset=0,
        cues=make_cues(words, info["duration"], max_chars),
    )
    templates = {
        "macro": "macro.html", "macro-outro": "macro.html",
        "classic": "panggung.html", "dashboard": "dashboard.html", "december": "december.html",
        "december-closeup": "december.html",
    }
    if uses_dashboard or (preset in DECEMBER_PRESETS and info.get("code_language")):
        language, profile = code_profile(info.get("code_language", "typescript"))
        song.update(file=profile["file"], codeLanguage=language, codeProfile=profile)
        for cue in song["cues"]:
            cue["words"] = [
                {**word, "display": code_literal(word["word"], profile["escape"])}
                for word in cue["words"]
            ]
    if dashboard_outro:
        seconds = min(2.25, info["duration"] * .35)
        song["dashboardOutro"] = {
            "at": info["duration"] - seconds,
            "transition": min(.72, seconds * .44),
        }
        song["fps"] = 60
    if preset in DECEMBER_PRESETS:
        song.update(fps=60, silent=True)
    assets = ROOT / "assets"
    stage = (assets / templates[preset]).read_text(encoding="utf-8")
    payload = "const song = " + script_json(song) + ";"
    if preset != "classic":
        shutil.copytree(ROOT / "assets/fonts", out / "fonts", dirs_exist_ok=True)
        stage = stage.replace("/* SONG_DATA */", payload)
        if preset in DECEMBER_PRESETS:
            stage = stage.replace("/* TIMELINE_DATA */", "const timeline = " + script_json(timeline_for(song, closeup=preset == "december-closeup")) + ";")
        if uses_dashboard:
            for name in ("dashboard.css", "dashboard.js"):
                shutil.copy2(assets / name, out / name)
        if dashboard_outro:
            dashboard = (assets / "dashboard-outro.html").read_text(encoding="utf-8")
            dashboard = dashboard.replace("/* SONG_DATA */", payload)
            setup = (assets / "dashboard-outro.js").read_text(encoding="utf-8")
            setup = setup.replace("/* DASHBOARD_HTML */ ''", script_json(dashboard))
            stage = stage.replace("/* OUTRO_SETUP */", setup)
    else:
        a = stage.index("const song = ")
        b = stage.index("document.title", a)
        stage = stage[:a] + payload + "\n" + stage[b:]
    (out / "index.html").write_text(stage, encoding="utf-8")
    print(
        f"HTML siap: {out / 'index.html'} ({len(words)} kata, {info['duration']} detik)"
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="?", help="Judul atau link track Spotify")
    parser.add_argument("--preset", choices=("december", "december-closeup", "macro", "classic", "dashboard", "macro-outro"), help="Gaya editor (default macro)")
    parser.add_argument("--code-language", help="Bahasa kode untuk december, december-closeup, dashboard, atau macro-outro")
    parser.add_argument("--artist", default="")
    parser.add_argument("--country", default="ID")
    parser.add_argument("--duration", type=float, default=30)
    parser.add_argument(
        "--start", type=float, default=0, help="Detik relatif ke audio sumber"
    )
    parser.add_argument("--audio", type=Path, help="Rekaman lokal opsional")
    parser.add_argument("--lyrics", help="Teks lirik lokal opsional")
    parser.add_argument(
        "--model", default="small", help="Model faster-whisper atau folder model lokal"
    )
    parser.add_argument("--language", help="Kode bahasa vokal, misalnya id")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--reviewed",
        type=Path,
        help="Daftar kata bertimestamp yang sudah diperiksa agen",
    )
    parser.add_argument(
        "--realign",
        action="store_true",
        help="Cocokkan kembali transcript.json dan lyrics.txt tanpa mengunduh ulang",
    )
    args = parser.parse_args()
    selected_language = None
    if args.code_language:
        if args.preset and args.preset not in CODE_PRESETS:
            parser.error("--code-language memakai preset december, december-closeup, dashboard, atau macro-outro")
        try:
            selected_language, _ = code_profile(args.code_language)
        except ValueError as error:
            parser.error(str(error))
    out = args.out
    if args.reviewed or args.realign:
        info = json.loads((out / "source.json").read_text(encoding="utf-8"))
        if not (out / "clip.m4a").is_file():
            raise ValueError("clip.m4a hilang")
        words = (
            json.loads(args.reviewed.read_text(encoding="utf-8-sig"))
            if args.reviewed
            else align(
                json.loads((out / "transcript.json").read_text(encoding="utf-8")),
                (out / "lyrics.txt").read_text(encoding="utf-8-sig"),
            )
        )
        if args.preset:
            info["preset"] = args.preset
        if selected_language:
            if info.get("preset") not in CODE_PRESETS:
                info["preset"] = "december"
            info["code_language"] = selected_language
        info.setdefault("preset", "classic")
        build(out, info, words)
        save(out / "source.json", info)
        save(out / "words.json", words)
        return
    if not args.query or not (
        0 < args.duration <= 300 and math.isfinite(args.start) and args.start >= 0
    ):
        parser.error("Isi judul/link, duration 0–300 detik dan start non-negatif.")
    from faster_whisper import WhisperModel
    import numpy as np

    entity = (
        spotify(args.query)
        if args.query.startswith("https://open.spotify.com/")
        else None
    )
    query, artist = (
        (entity["title"], entity["artists"][0]["name"])
        if entity
        else (args.query, args.artist)
    )
    if entity:
        track = dict(
            trackName=query,
            artistName=artist,
            trackTimeMillis=entity["duration"],
            trackViewUrl=args.query.split("?")[0],
            trackExplicitness="explicit" if entity["isExplicit"] else "notExplicit",
        )
        try:
            candidate = catalog(query, artist, args.country)
            if (candidate["trackExplicitness"] == "explicit") == entity[
                "isExplicit"
            ] and abs(candidate["trackTimeMillis"] - entity["duration"]) <= 2500:
                track.update(candidate)
        except (OSError, ValueError):
            pass
    elif args.audio and args.lyrics and artist:
        track = dict(
            trackName=query,
            artistName=artist,
            trackTimeMillis=round(length(args.audio) * 1000),
            trackViewUrl=None,
        )
    else:
        track = catalog(query, artist, args.country)
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(
            "Pilih folder hasil kosong agar pekerjaan sebelumnya tetap aman."
        )
    source = args.audio
    source_url = str(source) if source else None
    if not source:
        urls = (
            official_preview(track, args.duration, args.start)
            if track.get("previewUrl")
            else []
        )
        sp_preview = (entity.get("audioPreview") or {}).get("url") if entity else None
        if sp_preview and urlparse(sp_preview).scheme == "https":
            urls.insert(0, sp_preview)
        for url in dict.fromkeys(urls):
            try:
                temp = out / "preview.m4a"
                temp.write_bytes(fetch(url))
                if length(temp) + 0.025 >= args.start + args.duration:
                    source, source_url = temp, url
                    break
            except (OSError, subprocess.CalledProcessError) as e:
                print(f"Preview dilewati: {e}", file=sys.stderr)
        if not source:
            print(
                "Preview belum cukup; mencari rekaman di kanal artis.", file=sys.stderr
            )
            source, source_url = find_full_recording(track, out)
    if length(source) + 0.025 < args.start + args.duration:
        raise ValueError("Sumber terlalu pendek.")
    clip = out / "clip.m4a"
    subprocess.run(
        [
            FFMPEG,
            "-v",
            "error",
            "-n",
            "-ss",
            str(args.start),
            "-i",
            str(source),
            "-t",
            str(args.duration),
            "-map",
            "0:a:0",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            str(clip),
        ],
        check=True,
    )
    info = dict(
        title=track["trackName"],
        artist=track["artistName"],
        preset=args.preset or ("december" if selected_language else "macro"),
        release=track["trackViewUrl"],
        source=source_url,
        start=args.start,
        duration=args.duration,
        explicitness=track.get("trackExplicitness"),
    )
    if selected_language:
        info["code_language"] = selected_language
    save(out / "source.json", info)
    pcm = subprocess.check_output(
        [
            FFMPEG,
            "-v",
            "error",
            "-i",
            str(clip),
            "-ar",
            "16000",
            "-ac",
            "1",
            "-f",
            "f32le",
            "-",
        ]
    )
    model = WhisperModel(args.model, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(
        np.frombuffer(pcm, dtype="<f4"),
        language=args.language,
        word_timestamps=True,
        beam_size=3,
        temperature=0,
        condition_on_previous_text=False,
    )
    heard = [
        dict(
            word=w.word.strip(),
            start=max(0, w.start),
            end=min(args.duration, w.end),
            line=i,
        )
        for i, s in enumerate(segments)
        for w in s.words
        if w.word.strip() and w.end > w.start
    ]
    save(out / "transcript.json", heard)
    lyrics, origin = get_lyrics(track, args.lyrics)
    info["lyricSource"] = origin
    save(out / "source.json", info)
    (out / "lyrics.txt").write_text(lyrics, encoding="utf-8")
    words = align(heard, lyrics)
    save(out / "words.json", words)
    build(out, info, words)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, ImportError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
