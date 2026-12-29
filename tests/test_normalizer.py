import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from normalizer import Normalizer, fold, harmony
from otsenka import chat, distance, measure
from podgotovka import build, sentences


def small():
    rows = ["сәлем сабақ қашан басталады өзімнің көлігім бар",
            "қазақ көлігі бүгін үйге сен келесің бе жақсы ма",
            "әке өте үлкен ғалым үшін ұл таң қаһар іші",
            "жолдың оң жақ терең көл жағасы", "он бес қол"] + ["он қол"] * 9
    return Normalizer(build(rows))


class SmallModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.norm = small()

    def test_phrases(self):
        cases = [
            ("", ""), (" \t\n ", " \t\n "), ("салем", "сәлем"),
            ("САЛЕМ", "СӘЛЕМ"), ("СаЛеМ", "СәЛеМ"), ("сәлем", "сәлем"),
            ("сабак кашан басталады", "сабақ қашан басталады"),
            ("озимнин колигим бар", "өзімнің көлігім бар"),
            ("завтра запись бар ма", "завтра запись бар ма"),
            ("Правага", "Праваға"), ("картага", "картаға"),
            ("бугин  уйге\nкелесин?", "бүгін  үйге\nкелесің?"),
            ("«салем»,\tсабак!", "«сәлем»,\tсабақ!"),
            ("@салем салем", "@салем сәлем"), ("@сабак_01", "@сабак_01"),
            ("https://site.kz/салем?сабак", "https://site.kz/салем?сабак"),
            ("www.example.kz/салем", "www.example.kz/салем"),
            ("test.kz/сабак", "test.kz/сабак"), ("салем@site.kz", "салем@site.kz"),
            ("123,45 08:20", "123,45 08:20"), ("abcсалем", "abcсалем"),
            ("салем123", "салем123"), ("🇰🇿салем👋🏽", "🇰🇿сәлем👋🏽"),
            ("салем-сабак", "сәлем-сабақ"), ("Әке", "Әке"), ("оте", "өте"),
            ("улкен", "үлкен"), ("галым", "ғалым"), ("ул", "ұл"),
            ("тан", "таң"), ("кахар", "қаһар"), ("иши", "іші"),
            ("ушын", "үшін"), ("бүгин", "бүгін"), ("озымнын", "өзімнің"),
            ("он", "он"), ("кол", "қол"), ("терен кол", "терең көл"),
            ("кол жагасы", "көл жағасы"), ("он жак", "оң жақ"),
            ("жолдын он", "жолдың оң"), ("он бес", "он бес"),
            ("ъььъ", "ъььъ"), ("привет", "привет"), ("х" * 50, "х" * 50)
        ]
        for raw, gold in cases:
            with self.subTest(raw=raw):
                self.assertEqual(self.norm.normalize(raw), gold)

    def test_nine_letters(self):
        self.assertEqual(fold("әғқңөұүһі"), "агкноуухи")

    def test_alternate(self):
        self.assertEqual(fold("әғқңөұүһі", True), "агкноуухы")

    def test_no_alias_overwrite(self):
        self.assertEqual(Normalizer(build(["әрі ары"])).normalize("ары"), "ары")

    def test_suffix(self):
        self.assertEqual(self.norm.normalize("колигимнин"), "көлігімнің")

    def test_trigrams(self):
        self.assertEqual(self.norm.guess("салем"), "сәлем")

    def test_unseen_stem(self):
        self.assertNotIn("көлігімнің", self.norm.counts)
        self.assertEqual(self.norm.unknown("колигимнин"), "көлігімнің")

    def test_hybrid(self):
        self.assertEqual(self.norm.unknown("правага"), "праваға")

    def test_fallback_disabled(self):
        norm = Normalizer(dict(self.norm.data, use_y=False))
        self.assertEqual(norm.known("ушын"), [])

    def test_missing_bigram(self):
        norm = Normalizer(dict(self.norm.data, pairs={}))
        self.assertEqual(norm.normalize("он жак"), "он жақ")

    def test_tied_count(self):
        norm = Normalizer(build(["көл қол"]))
        self.assertEqual(norm.normalize("кол"), "көл")

    def test_unrelated_pair_pruned(self):
        self.assertNotIn("сәлем сабақ", self.norm.data["pairs"])

    def test_context_pair_saved(self):
        self.assertEqual(self.norm.data["pairs"]["оң жақ"], 1)

    def test_empty_path(self):
        self.assertEqual(self.norm.path([]), [])

    def test_letter_model(self):
        self.assertEqual(self.norm.data["grams"]["^^қ"], 13)

    def test_literal_baseline(self):
        stats, _ = measure([("он", "оң")], self.norm, "ввод")
        self.assertEqual(stats[0], (0, 1))

    def test_frequency_baseline(self):
        stats, _ = measure([("он жак", "оң жақ")], self.norm, "частота")
        self.assertEqual(stats[0], (1, 2))

    def test_cer_zero(self):
        stats, _ = measure([("он жак", "оң жақ")], self.norm, "модель")
        self.assertEqual(stats[-1], (0, 5))

    def test_single_unknown(self):
        self.assertEqual(self.norm.options("ппп"), ["ппп"])

    def test_harmony(self):
        self.assertEqual([harmony(c) for c in "өақ"], [1, -1, 0])

    def test_no_change_on_tie(self):
        self.assertEqual(Normalizer(build(["қала кала"])).guess("кала"), "кала")

    def test_block_russian(self):
        self.assertEqual(Normalizer(build(["қақ"])).normalize("как"), "как")

    def test_frequencies(self):
        self.assertEqual(self.norm.counts["қол"], 10)

    def test_alternatives(self):
        self.assertEqual(set(self.norm.options("кол")), {"қол", "көл"})

    def test_existing_letters(self):
        self.assertEqual(self.norm.options("көл"), ["көл"])

    def test_empty_training(self):
        with self.assertRaises(ValueError):
            build(["!"])

    def test_bad_model(self):
        with patch.object(Path, "read_text", return_value="{"):
            with self.assertRaises(json.JSONDecodeError):
                Normalizer()

    def test_distance(self):
        self.assertEqual(distance("абв", "бва"), 2)

    def test_measures(self):
        stats, _ = measure([("салем кол", "сәлем кол"), ("ду", "дү")], self.norm, "модель")
        self.assertEqual(stats, [(1, 2), (1, 1), (0, 2), (0, 1), (0, 2), (2, 10)])

    def test_chat_reader(self):
        with TemporaryDirectory() as folder:
            path = Path(folder) / "sample.tsv"
            path.write_text("быр\tбір\n", encoding="utf-8")
            self.assertEqual(list(chat(path)), [("быр", "бір")])
            for bad in ("без разделителя", "не\tда", "а\tә\tә"):
                path.write_text(bad, encoding="utf-8")
                with self.assertRaises(ValueError):
                    list(chat(path))

    def test_iob(self):
        with TemporaryDirectory() as folder, patch("podgotovka.DATA", Path(folder)):
            path = Path(folder) / "raw" / "IOB2_train.txt"
            path.parent.mkdir()
            path.write_text("а O\nб O\n\nв O", encoding="utf-8")
            self.assertEqual(list(sentences("train")), ["а б", "в"])
            path.write_text("а", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(sentences("train"))
