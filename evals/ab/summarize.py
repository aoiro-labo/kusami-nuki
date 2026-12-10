#!/usr/bin/env python3
"""A/B の記録を集計する。点数や合否は出さない。

使い方:
    python3 evals/ab/summarize.py evals/ab/results/*.jsonl
    python3 evals/ab/summarize.py evals/ab/results/
    python3 evals/ab/summarize.py evals/ab/results/*.jsonl --json
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path


def load_rows(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def paths_from(args: list[str]) -> list[Path]:
    out: list[Path] = []
    for value in args:
        p = Path(value)
        if p.is_dir():
            found = sorted(p.glob("*.jsonl"))
            if not found:
                print(f"記録がありません: {p}")
            out.extend(found)
        elif p.exists():
            out.append(p)
        else:
            print(f"見つかりません: {p}")
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("paths", nargs="+")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    rows = load_rows(paths_from(args.paths))
    if not rows:
        print("記録がありません。")
        return 1

    labels = Counter(r.get("label", "?") for r in rows)
    positions = Counter(r.get("position", "?") for r in rows)
    genres: dict[str, Counter] = defaultdict(Counter)
    tags: Counter = Counter()
    for r in rows:
        genres[r.get("genre", "")][r.get("label", "?")] += 1
        for tag in r.get("tags", []):
            tags[tag] += 1

    total = len(rows)
    summary = {
        "total": total,
        "labels": dict(labels),
        "positions": dict(positions),
        "genres": {g: dict(c) for g, c in genres.items()},
        "tags": dict(tags.most_common()),
        "position_bias": {
            "left_rate": round(positions.get("left", 0) / total, 3),
            "right_rate": round(positions.get("right", 0) / total, 3),
            "tie_rate": round(positions.get("tie", 0) / total, 3),
        },
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    print(f"記録数: {total}")
    print(f"  A がよい: {labels.get('a', 0)} / B がよい: {labels.get('b', 0)} / 引き分け: {labels.get('tie', 0)}")
    print(f"  左を選択: {positions.get('left', 0)} / 右を選択: {positions.get('right', 0)} / 引き分け: {positions.get('tie', 0)}")
    left = positions.get("left", 0)
    right = positions.get("right", 0)
    decided = left + right
    if decided:
        print(f"  位置の偏り: 左 {left / decided:.0%} / 右 {right / decided:.0%}（引き分けを除く）")
    if genres:
        print("\nジャンル別")
        for genre, counts in sorted(genres.items()):
            print(f"  {genre or '(未設定)'}: A {counts.get('a', 0)} / B {counts.get('b', 0)} / 引き分け {counts.get('tie', 0)}")
    if tags:
        print("\nタグ（付いた回数）")
        for tag, count in tags.most_common():
            print(f"  {tag}: {count}")
    print("\n点数や合否は出していません。どの型を許容するかは、記録と本文を読んで決めてください。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
