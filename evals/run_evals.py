#!/usr/bin/env python3
"""run_evals.py — evals のケースをまとめて実行し、合格条件を照合する。

使い方:
    python3 evals/run_evals.py

各ケースについて次を行う。
- case-05〜08（仕込み検証）: before に検出スクリプトをかけ、候補カテゴリ数を
  数える。after には検出と照合（kusami_check.py）をかけ、数値・固有名詞の
  増減がないかを見る。
- 結果をケースごとに1行で出す。合否の最終判断は expected の表と
  突き合わせて人間（または校閲するエージェント）が行う。
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")
DETECT = ROOT / "skills/kusami-nuki/scripts/kusami_detect.py"
CHECK = ROOT / "skills/kusami-nuki/scripts/kusami_check.py"
EVALS = ROOT / "evals"

CASES = ["case-05", "case-06", "case-07", "case-08"]


def detect(path):
    r = subprocess.run(
        [sys.executable, str(DETECT), str(path), "--json"],
        capture_output=True, text=True, encoding="utf-8", env=ENV,
    )
    return json.loads(r.stdout)


def check(before, after):
    r = subprocess.run(
        [sys.executable, str(CHECK), "--source", str(before), "--final", str(after)],
        capture_output=True, text=True, encoding="utf-8", env=ENV,
    )
    return r.stdout.strip().split("\n")[-1]


def main() -> int:
    for case in CASES:
        before = EVALS / f"{case}-before.md"
        after = EVALS / f"{case}-after.md"
        if not before.exists() or not after.exists():
            print(f"{case}: before/after が揃っていない")
            continue
        b = detect(before)
        a = detect(after)
        verdict = check(before, after)
        print(
            f"{case}: 候補カテゴリ {b['metrics']['候補カテゴリ数']} → {a['metrics']['候補カテゴリ数']}"
            f" / {verdict}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
