import argparse
from pathlib import Path

from normalizer import Normalizer, fold, words
from podgotovka import build, sentences, split


def chat(path):
    with path.open(encoding="utf-8") as source:
        for i, row in enumerate(source, 1):
            fields = row.rstrip("\r\n").split("\t")
            if len(fields) != 2 or not all(fields) or len(fields[0]) != len(fields[1]):
                raise ValueError(f"Строка {i}: нужны две версии одной фразы через табуляцию")
            for a, b in zip(fields[0].lower(), fields[1].lower()):
                if a not in (b, fold(b), fold(b, True)):
                    raise ValueError(f"Строка {i}: различаются не только казахские буквы")
            yield tuple(fields)


def distance(a, b):
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        curr = [i]
        for j, y in enumerate(b, 1):
            curr.append(min(curr[-1] + 1, prev[j] + 1, prev[j-1] + (x != y)))
        prev = curr
    return prev[-1]


def predict(line, norm, mode):
    if mode == "частота":
        return [max(norm.known(w) or [w], key=lambda v: norm.counts.get(v, 0)) for w in line]
    return line if mode == "ввод" else norm.path(line)


def measure(pairs, norm, mode):
    fixed = damaged = spoiled = clean = exact = total = unseen = hit = edits = size = 0
    examples, new, correct = [], 0, 0
    for raw, target in pairs:
        line = [m[0] for m in words(raw)]
        out = predict(line, norm, mode)
        gold = [m[0] for m in words(target)]
        exact += out == gold
        total += 1
        for x, y, z in zip(line, gold, out, strict=True):
            if y not in norm.counts:
                new += 1
                correct += z == y
            if x != y:
                damaged += 1
                fixed += z == y
                if y not in norm.counts:
                    unseen += 1
                    hit += z == y
            else:
                clean += 1
                spoiled += z != y
            edits += distance(z, y)
            size += len(y)
            if z != y and len(examples) < 12:
                examples.append(f"{x} → {z}, нужно {y}")
    return [(fixed, damaged), (spoiled, clean), (exact, total),
            (hit, unseen), (correct, new), (edits, size)], examples


def report(pairs, norm, modes):
    if not pairs:
        raise ValueError("Нет примеров для проверки")
    print("Метод | восстановлено | испорчено | фразы | новые с потерями | все новые | CER")
    for mode in modes:
        stats, errors = measure(pairs, norm, mode)
        print(mode, *(f"{a}/{b} ({a/b:.2%})" if b else "—" for a, b in stats), sep=" | ")
    print(*errors, sep="\n")


def evaluate(args):
    if args.tune:
        train, valid = split()
        norm = Normalizer(build(train))
    else:
        train = sentences("train")
        norm = Normalizer()
        valid = [] if args.chat else sentences("test")
    seen = {fold(row.lower()) for row in train}
    rows = chat(args.chat) if args.chat else ((fold(t.lower()), t) for t in valid)
    pairs = [(x.lower(), y.lower()) for x, y in rows if fold(y.lower()) not in seen]
    if args.tune:
        alternate = [(fold(y, True), y) for _, y in pairs]
        for use in (False, True):
            norm = Normalizer(dict(norm.data, use_y=use))
            print("Вариант ы:", use)
            report(pairs, norm, ["обычный"])
            report(alternate, norm, ["і → ы"])
    else:
        report(pairs, norm, ["ввод", "частота", "модель"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--tune", action="store_true")
    group.add_argument("--chat", type=Path)
    try:
        evaluate(parser.parse_args())
    except (ValueError, OSError, KeyError, TypeError) as error:
        raise SystemExit(f"Ошибка оценки: {error}")
