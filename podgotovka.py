import json
import math
import random
from collections import Counter
from pathlib import Path

from normalizer import MODEL, fold, words

DATA = Path(__file__).parent / "data"


def sentences(part):
    with (DATA / "raw" / f"IOB2_{part}.txt").open(encoding="utf-8") as source:
        tokens = []
        for number, line in enumerate(source, 1):
            if line.strip():
                fields = line.split()
                if len(fields) != 2:
                    raise ValueError(f"{part}, строка {number}: нужны слово и метка")
                tokens.append(fields[0])
            elif tokens:
                yield " ".join(tokens)
                tokens = []
        if tokens:
            yield " ".join(tokens)


def split():
    rows = list(sentences("train"))
    random.Random(42).shuffle(rows)
    n = len(rows) // 10
    return rows[n:], rows[:n]


def language(counts):
    pairs = Counter()
    triples = Counter()
    for word, count in counts.items():
        text = "^^" + word + "$"
        for i in range(len(word) + 1):
            pairs[text[i:i+2]] += count
            triples[text[i:i+3]] += count
    return pairs, triples


def build(rows):
    counts, links = Counter(), Counter()
    for row in rows:
        line = [m[0].lower() for m in words(row)]
        counts.update(line)
        links.update(zip(line, line[1:]))
    if not counts:
        raise ValueError("Нет слов для обучения")
    keys = Counter(map(fold, counts))
    ambiguous = {w for w in counts if keys[fold(w)] > 1}
    # Только рядом с неоднозначным словом пара может изменить выбор.
    pairs = {a + " " + b: n for (a, b), n in links.items()
             if (a in ambiguous or b in ambiguous) and (n > 1 or min(counts[a], counts[b]) < 30)}
    russian = sorted(set((DATA / "russian.txt").read_text(encoding="utf-8").split()))
    ru, _ = language(dict.fromkeys(russian, 1))
    kk, grams = language(counts)
    scale = kk.total() / ru.total()
    odds = {p: round(math.log((ru[p] * scale + 200) / (kk[p] + 200)), 2)
            for p in ru.keys() | kk.keys()}
    return dict(counts=counts, pairs=pairs, ru=russian, odds=dict(sorted(odds.items())),
                grams=grams, prefix=kk, use_y=True)


if __name__ == "__main__":
    try:
        model = build(sentences("train"))
        data = json.dumps(model, ensure_ascii=False, separators=(",", ":"))
        print(f"{len(model['counts'])} слов, {len(data.encode())} байт")
        if len(data.encode()) > 3_000_000:
            raise ValueError("Модель больше 3 МБ")
        MODEL.write_text(data, encoding="utf-8")
    except (OSError, ValueError) as error:
        raise SystemExit(f"Ошибка подготовки: {error}")
