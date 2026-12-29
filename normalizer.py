import json
import math
import re
import sys
from pathlib import Path

MODEL = Path(__file__).parent / "docs" / "model.json"
SPECIAL = "әғқңөұүһі"
TABLE = str.maketrans(SPECIAL, "агкноуухи")
LETTERS = dict(а="аә", г="гғ", к="кқ", н="нң", о="оө", у="уұү", х="хһ", и="иі")
ENDINGS = ("ларыңыз леріңіз лардың лердің дардың дердің тардың тердің "
           "ның нің дың дің тың тің лар лер дар дер тар тер мын мін сың сің сыңдар сіңдер "
           "ға ге қа ке да де та те ым ім ын ін ымның імнің ы і м ң").split()
ENDINGS.sort(key=len, reverse=True)
TOKENS = re.compile(r"(?:https?://|www\.|@|[\w.-]+@|[\w.-]+\.(?:[a-z]{2,}|қаз|рф)\b)\S*"
                    r"|(?<!\w)([а-яёәғқңөұүһі]+)(?!\w)", re.I)


def words(text):
    return (m for m in TOKENS.finditer(text) if m[1])


def fold(text, y=False):
    return (text.replace("і", "ы") if y else text).translate(TABLE)


def index(model, y):
    lex = {}
    for word in model["counts"]:
        lex.setdefault(fold(word), []).append(word)
    if y:
        for word in model["counts"]:
            if "і" in word and fold(word, True) not in lex:
                lex[fold(word, True)] = lex[fold(word)]
    return lex


def harmony(ch):
    if ch in "әеөүі":
        return 1
    return -1 if ch in "аоұы" else 0


class Normalizer:
    def __init__(self, model=None):
        self.data = json.loads(MODEL.read_text(encoding="utf-8")) if model is None else model
        self.counts = self.data["counts"]
        self.ru = set(self.data["ru"]) - {"он"}
        self.lex = index(self.data, self.data["use_y"])

    def known(self, word):
        return [w for w in self.lex.get(fold(word), [])
                if all(a == b or b in LETTERS.get(a, a) or (a == "ы" and b == "і")
                       for a, b in zip(word, w))]

    def guess(self, word):
        # Оставляем шесть лучших начал, иначе число вариантов растёт как 3**n.
        beam = [(0, "^^", 0)]
        for ch in word + "$":
            choices = []
            for score, start, tone in beam:
                p = start[-2:]
                total = self.data["prefix"].get(p, 0)
                for c in LETTERS.get(ch, ch):
                    n = self.data["grams"].get(p + c, 0)
                    value = score + math.log((n + 0.1) / (total + 5))
                    if harmony(c) * tone < 0:
                        value -= 2
                    choices.append((value, start + c, harmony(c) or tone))
            beam = sorted(choices, reverse=True)[:6]
        best, text, _ = beam[0]
        if len(beam) > 1 and best - beam[1][0] >= 2 and best > -3 * len(word):
            return text[2:-1]
        return word

    def unknown(self, word):
        if not 4 <= len(word) <= 40:
            return word
        text = "^" + word
        odds = sum(self.data["odds"].get(text[i:i+2], 0) for i in range(len(word)))
        for end in ENDINGS:
            root = word[:-len(end)]
            if len(root) < 3 or not word.endswith(fold(end)):
                continue
            if root in self.ru:
                return root + end if len(end) > 1 else word
            stems = self.known(root)
            if stems and odds < 0:
                stem = max(stems, key=self.counts.get)
                tone = next((harmony(c) for c in reversed(stem) if harmony(c)), 0)
                if tone * harmony(end[0]) >= 0:
                    return stem + end
        return word if odds >= 0 else self.guess(word)

    def options(self, word):
        if word in self.ru:
            return [word]
        return self.known(word) or [self.unknown(word)]

    def path(self, line):
        # Витерби: для каждого конца храним счёт лучшего пути и шаг назад.
        scores, steps = {"": 0}, []
        for word in line:
            current, back = {}, {}
            for b in self.options(word):
                n = self.counts.get(b, 1)
                for a, score in scores.items():
                    pair = self.data["pairs"].get(a + " " + b, 0)
                    bonus = math.log1p(300000 * pair / (self.counts.get(a, 1) * n))
                    value = score + math.log(n) + bonus
                    if b not in current or value > current[b]:
                        current[b], back[b] = value, a
            scores = current
            steps.append(back)
        last = max(scores, key=scores.get)
        result = []
        for back in reversed(steps):
            result.append(last)
            last = back[last]
        return result[::-1]

    def normalize(self, text):
        matches = list(words(text))
        result, pos = [], 0
        for m, word in zip(matches, self.path([m[0].lower() for m in matches])):
            result.append(text[pos:m.start()])
            result.extend(b.upper() if a.isupper() else b for a, b in zip(m[0], word))
            pos = m.end()
        return "".join(result) + text[pos:]


if __name__ == "__main__":
    try:
        normalizer = Normalizer()
        if sys.argv[1:]:
            print(normalizer.normalize(" ".join(sys.argv[1:])))
        else:
            sys.stdout.write(normalizer.normalize(sys.stdin.read()))
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SystemExit(f"Ошибка чтения модели или текста: {error}")
