#!/usr/bin/env python3
"""生成した文章のモデル別・ジャンル別の傾向を集計する。点数や合否は出さない。

想定する置き方:
    evals/corpus/generated/<model>/<genre>/<case>/before.md  （生の出力）
    evals/corpus/generated/<model>/<genre>/<case>/after.md   （適用後）
    evals/corpus/generated/<model>/<genre>/<case>/meta.json  （任意）

meta.json の例:
    {"model": "model-name", "genre": "ブログ", "length": "short"}

使い方:
    python3 evals/ab/model_stats.py --root evals/corpus/generated
    python3 evals/ab/model_stats.py --root evals/corpus/generated --results evals/ab/results
    python3 evals/ab/model_stats.py --root evals/corpus/generated --json
"""

from __future__ import annotations

import argparse
import json
import os
import statistics
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DETECT = ROOT / "skills/kusami-nuki/scripts/kusami_detect.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")

METRICS = [
    ("候補カテゴリ数", "候補カテゴリ"),
    ("た終わり密度/1000字", "た終わり密度"),
    ("文長CV", "文長CV"),
    ("読点/100字", "読点/100字"),
    ("近接反復/1000字", "近接反復"),
    ("事務文書系の語彙/1000字", "事務語彙"),
    ("地の文の鉤括弧/1000字", "地の文の鉤括弧"),
    ("三点リーダー/1000字", "三点リーダー"),
    ("誇張語彙", "誇張語彙"),
]


def side_files(folder: Path) -> tuple[Path, Path] | None:
    if (folder / "before.md").is_file() and (folder / "after.md").is_file():
        return folder / "before.md", folder / "after.md"
    if (folder / "a.md").is_file() and (folder / "b.md").is_file():
        return folder / "a.md", folder / "b.md"
    return None


def metadata(folder: Path, root: Path) -> dict:
    parts = folder.relative_to(root).parts
    meta = {}
    path = folder / "meta.json"
    if path.is_file():
        try:
            meta = json.loads(path.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            meta = {}
    model = meta.get("model") or (parts[0] if parts else "unknown")
    if len(parts) >= 3:
        genre = parts[1]
    elif parts:
        genre = parts[0]
    else:
        genre = "unknown"
    return {
        "model": str(model),
        "genre": str(meta.get("genre") or genre),
        "length": str(meta.get("length", "")),
    }


def detect(path: Path) -> dict:
    r = subprocess.run(
        [sys.executable, str(DETECT), str(path), "--json"],
        capture_output=True, text=True, encoding="utf-8", env=ENV,
    )
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    return json.loads(r.stdout)


def flag_name(flag: str) -> str:
    return flag.split(":", 1)[0].strip()


def load_votes(results: Path | None) -> dict[str, Counter]:
    votes: dict[str, Counter] = defaultdict(Counter)
    if results is None or not results.exists():
        return votes
    for path in sorted(results.glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            votes[str(row.get("pair_id", ""))][str(row.get("label", "?"))] += 1
    return votes


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True)
    parser.add_argument("--results", default="")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    if not root.is_dir():
        raise SystemExit(f"フォルダがありません: {root}")
    results = Path(args.results).resolve() if args.results else None

    samples = []
    for folder in sorted(p for p in root.rglob("*") if p.is_dir()):
        files = side_files(folder)
        if files is None:
            continue
        raw, applied = files
        meta = metadata(folder, root)
        data = detect(raw)
        samples.append(
            {
                "id": str(folder.relative_to(root)).replace("\\", "/"),
                **meta,
                "raw": data["metrics"],
                "flags": [flag_name(f) for f in data.get("flags", [])],
            }
        )

    if not samples:
        print("対象がありません。before.md/after.md か a.md/b.md の組を置いてください。")
        return 1

    votes = load_votes(results)
    by_model: dict[str, list[dict]] = defaultdict(list)
    for sample in samples:
        by_model[sample["model"]].append(sample)

    summary = {}
    for model, rows in sorted(by_model.items()):
        entry = {"n": len(rows), "metrics": {}, "flags": Counter(), "ab": Counter()}
        for key, _ in METRICS:
            values = [r["raw"].get(key, 0) for r in rows]
            entry["metrics"][key] = round(statistics.mean(values), 2) if values else 0
        for r in rows:
            entry["flags"].update(r["flags"])
            for label, count in votes.get(r["id"], {}).items():
                entry["ab"][label] += count
        summary[model] = {
            "n": entry["n"],
            "metrics": entry["metrics"],
            "flags": dict(entry["flags"].most_common()),
            "ab": dict(entry["ab"]),
        }

    if args.json:
        print(json.dumps({"samples": len(samples), "models": summary}, ensure_ascii=False, indent=2))
        return 0

    print(f"対象: {len(samples)} 本\n")
    header = "| モデル | n | " + " | ".join(label for _, label in METRICS) + " |"
    print(header)
    print("|" + "---|" * (len(METRICS) + 2))
    for model, entry in summary.items():
        values = [f"{entry['metrics'][key]:g}" for key, _ in METRICS]
        print(f"| {model} | {entry['n']} | " + " | ".join(values) + " |")

    print("\nよく出る候補（生の出力）")
    for model, entry in summary.items():
        top = ", ".join(f"{name} ({count})" for name, count in list(entry["flags"].items())[:6])
        print(f"- {model}: {top or 'なし'}")

    if votes:
        print("\nA/B（生の出力 = A、適用後 = B）")
        print("| モデル | 生の勝ち | 適用後の勝ち | 引き分け |")
        print("|---|---|---|---|")
        for model, entry in summary.items():
            ab = entry["ab"]
            print(f"| {model} | {ab.get('a', 0)} | {ab.get('b', 0)} | {ab.get('tie', 0)} |")

    print("\n数値は候補の平均で、点数や合否ではありません。どの型を許容するかは、本文を読んで決めてください。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
