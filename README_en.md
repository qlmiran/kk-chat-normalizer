# kk-chat-normalizer

Restore Kazakh letters in chat messages typed on a Russian keyboard before search, translation or bot input. This tool only restores letters. It does not fix typos, grammar or meaning.

Try it in the browser: [qlmiran.github.io/kk-chat-normalizer](https://qlmiran.github.io/kk-chat-normalizer/)

| Input | Output |
|---|---|
| салем, сабак кашан басталады | сәлем, сабақ қашан басталады |
| озимнин колигим бар | өзімнің көлігім бар |
| завтра запись бар ма | завтра запись бар ма |

## Run

Python 3.11, standard library only. The trained model is in `docs/model.json`.

```powershell
$env:PYTHONUTF8 = "1"
$OutputEncoding = [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
python normalizer.py "салем, сабак кашан басталады"
"озимнин колигим бар" | python normalizer.py
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open [the demo](http://127.0.0.1:8000/) or serve `/docs` on GitHub Pages. Click a word to see training counts. Processing stays in the browser.

## Method and checks

Fold nine Kazakh letters to Russian keyboard equivalents. Look up possible spellings and use Viterbi to score word frequencies and adjacent pairs. A Russian word list and letter pairs help protect Russian text. For unseen forms, try suffixes, then letter trigrams and vowel harmony. Keep the input when confidence is low.

Run `python -m unittest discover -s tests` with Node.js on PATH for offline tests including 200 Python and JavaScript comparisons. To reproduce the evaluation, put `IOB2_train.txt` and `IOB2_test.txt` from [KazNERD](https://github.com/IS2AI/KazNERD) in `data/raw/`.

```powershell
python otsenka.py --tune
python podgotovka.py
python otsenka.py
```

Tuning used a 10% training split with seed 42. A fallback key raised recovery from 58.93% to 94.58% when every і was typed as ы. With и it went from 98.04% to 98.03%. The final model used all training sentences. Evaluation excludes folded sentence matches with training data.

| Method | Recovery | Damage | Exact sentences | Unseen with loss | All unseen | CER |
|---|---:|---:|---:|---:|---:|---:|
| Input | 0.00% | 0.00% | 0.45% | 0.00% | 31.45% | 15.29% |
| Most frequent | 94.86% | 0.19% | 74.70% | 0.00% | 31.10% | 0.91% |
| Model | 97.31% | 0.37% | 85.16% | 55.78% | 67.42% | 0.48% |

Recovery covers words with lost letters. Damage covers words that needed no change. Unseen means the reference form was absent from training. CER sums word edit distances and divides by reference letters. This is news text with letters replaced by a script, and the model was trained on news, so the chat result below matters more.

| 200 chat-style messages | Restored words | Exact messages |
|---|---:|---:|
| Input | 0 of 416 | 20 (10%) |
| Most frequent | 339 of 416 (81.5%) | 134 (67%) |
| Model | 374 of 416 (89.9%) | 162 (81%) |

The messages were written by a language model that never saw the code. They are not real private chats, and nothing was tuned on them. Most errors are second person forms such as «өзің» and «көрдің», which are rare in news. Run `python otsenka.py --chat data/chat_test.tsv` to repeat the test.

Errors on the tuning split include protecting Russian «как» when Kazakh «қақ» was needed and turning «штатынан» into «штатынаң» after a wrong suffix split. More examples are in [README.md](README.md).

Code and the Russian word list use [MIT](LICENSE). ISSAI's KazNERD and the derived model use [CC BY 4.0](DATA_LICENSE.md).

Made with the help of AI assistants.
