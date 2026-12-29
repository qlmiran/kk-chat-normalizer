import json
import os
import subprocess
import unittest

from normalizer import MODEL, Normalizer


class Parity(unittest.TestCase):
    def test_200_phrases(self):
        norm = Normalizer()
        self.assertLessEqual(MODEL.stat().st_size, 3_000_000)
        first = ["Салем", "он жак", "терен кол", "завтра запись", "кайдасын?",
                 "озымнын", "жолдын он", "БҮГИН", "кол жагасында", "@салем 👋"]
        last = ["правага", "сабак кашан басталады?", "озимнин колигим бар", "уйге келесин",
                "калайсын", "касыңда", "жатсын", "казакша", "https://abc.kz/салем", "кол",
                "я завтра", "бугын", "барасын", "сенин", "123 \n !", "касым",
                "абвгд", "маркетингтик", "қазақ", "а@сайт.қаз"]
        texts = [a + ",  " + b for a in first for b in last]
        script = """
          const Normalizer = require('./normalizer.js')
          const norm = new Normalizer(require('./model.json'))
          const lines = JSON.parse(require('fs').readFileSync(0,'utf8'))
          process.stdout.write(JSON.stringify(lines.map(t => norm.normalize(t))))
        """
        run = subprocess.run([os.getenv("NODE", "node"), "-e", script], cwd=MODEL.parent,
                             input=json.dumps(texts), encoding="utf-8", capture_output=True)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(len(set(texts)), 200)
        self.assertEqual(json.loads(run.stdout), [norm.normalize(t) for t in texts])
