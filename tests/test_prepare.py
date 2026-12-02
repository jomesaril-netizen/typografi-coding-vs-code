import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare


class LyricsTests(unittest.TestCase):
    def test_partial_preview_uses_its_own_clock_and_spelling(self):
        text = "Sebelum mulai\nCahaya jatuh di sini lagi"
        heard = [
            dict(word=w, start=a, end=b)
            for w, a, b in [
                ("cahaya", 0, 0.3),
                ("jatuh", 0.3, 0.51),
                ("di", 0.7, 0.9),
                ("sini", 0.9, 1.15),
                ("lagi", 1.2, 1.5),
            ]
        ]
        words = prepare.align(heard, text)
        cue = prepare.make_cues(words, 1.5)[0]
        self.assertEqual(cue["code"], 'sing!("Cahaya jatuh di sini lagi");')
        self.assertEqual(cue["at"], 0)
        self.assertIn([0.7, len('sing!("Cahaya jatuh')], cue["marks"])
        self.assertEqual(cue["sungCount"], len(cue["code"]) - 3)

    def test_wrong_version_or_missing_word_is_not_exported(self):
        words = [
            dict(word=w, start=i, end=i + 0.5)
            for i, w in enumerate("aku tetap mau pulang sekarang".split())
        ]
        for text in ("lagu lain tanpa hubungan", "aku tetap tidak mau pulang sekarang"):
            with self.assertRaises(ValueError):
                prepare.align(words, text)

    def test_bad_word_ranges_are_rejected(self):
        with self.assertRaises(ValueError):
            prepare.make_cues(
                [
                    dict(word="a", start=0, end=1, line=0),
                    dict(word="b", start=0.7, end=1.4, line=0),
                ],
                2,
            )

    def test_metadata_stays_inside_html_script(self):
        with tempfile.TemporaryDirectory() as path:
            out = Path(path)
            info = dict(title="</script> test", artist="Test", duration=1)
            prepare.build(out, info, [dict(word="kata", start=0.1, end=0.6, line=0)])
            stage = (out / "index.html").read_text(encoding="utf-8")
            self.assertIn(r"\u003c/script>", stage)
            self.assertEqual(stage.count("</script>"), 1)

    def test_spotify_track_resolver(self):
        data = dict(title="Judul", artists=[dict(name="Artis")])
        fake = (
            '<script id="__NEXT_DATA__">'
            + json.dumps(
                {"props": {"pageProps": {"state": {"data": {"entity": data}}}}}
            )
            + "</script>"
        )
        with patch.object(prepare, "fetch", return_value=fake.encode()):
            self.assertEqual(
                prepare.spotify("https://open.spotify.com/track/" + "a" * 22 + "?si=1"),
                data,
            )
