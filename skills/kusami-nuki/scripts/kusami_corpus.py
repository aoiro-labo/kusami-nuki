#!/usr/bin/env python3
"""kusami_corpus.py — 対象の文章とコーパス（同種の文章の集まり）を比べ、
言い回しの既視感を数える。

使い方:
    python3 kusami_corpus.py <対象.txt> --corpus <コーパスのフォルダ>
    python3 kusami_corpus.py <対象.md> --corpus <コーパスのフォルダ> --genre 小説

コーパス側は .txt と .md を読みます。README.md と *.applied.md は除きます。
--genre は、コーパスのフォルダに index.json があるときに genre で絞ります。
対象がコーパスの中にある場合は、その1本を除いて比べます。

やっていること:
- 文字4-gramで、対象の言い回しのうちコーパスにも現れるものの割合を出す。
- 文ごとに同じ割合を出し、「ありふれた文」の候補を並べる。
- コーパス側も1作ずつ抜いて同じ計算をし（leave-one-out）、通常の文章が
  どのあたりの値になるかを基準として出す。対象の値はその基準と比べて読む。

注意:
- コーパスは手元で用意する。本文の再配布はしない。
- 値が高いことは、そのままキモさの判定にはならない。場面の定番描写や
  ジャンルの定型でも上がる。候補として文脈で読むための数値。
"""

import argparse
import json
import re
import sys
from pathlib import Path

N = 4


def grams(text):
    t = re.sub(r"\s+", "", text)
    return [t[i : i + N] for i in range(len(t) - N + 1)]


def sentences(text):
    out = []
    for line in text.split("\n"):
        line = line.strip()
        if not line or line.startswith("「"):
            continue
        for s in re.split(r"(?<=[。！？])", line):
            s = s.strip()
            if len(s) >= 12:
                out.append(s)
    return out


def share(target_text, corpus_gram_set):
    g = grams(target_text)
    if not g:
        return 0.0
    return sum(1 for x in g if x in corpus_gram_set) / len(g)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("target")
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--top", type=int, default=8)
    ap.add_argument("--genre", default=None, help="index.json の genre で絞る")
    args = ap.parse_args()

    corpus_dir = Path(args.corpus)
    corpus_files = sorted(
        f for f in list(corpus_dir.glob("*.txt")) + list(corpus_dir.glob("*.md"))
        if f.name != "README.md" and not f.name.endswith(".applied.md")
    )
    if args.genre:
        index_path = corpus_dir / "index.json"
        if not index_path.is_file():
            print("--genre にはコーパスのフォルダの index.json が必要です", file=sys.stderr)
            return 2
        items = json.loads(index_path.read_text(encoding="utf-8")).get("items", [])
        keep = {it["file"] for it in items if it.get("genre") == args.genre}
        corpus_files = [f for f in corpus_files if f.name in keep]
    target_path = Path(args.target).resolve()
    corpus_files = [f for f in corpus_files if f.resolve() != target_path]
    if len(corpus_files) < 2:
        print("コーパスには2ファイル以上が必要です", file=sys.stderr)
        return 2
    corpus_texts = {f.name: f.read_text(encoding="utf-8") for f in corpus_files}
    corpus_sets = {name: set(grams(t)) for name, t in corpus_texts.items()}
    all_grams = set().union(*corpus_sets.values())

    # 基準: コーパスの各作を、残り全体と比べる
    baselines = []
    for name, t in corpus_texts.items():
        rest = set().union(*[s for n, s in corpus_sets.items() if n != name])
        baselines.append((name, share(t, rest)))
    base_vals = [v for _, v in baselines]

    target_text = Path(args.target).read_text(encoding="utf-8")
    tv = share(target_text, all_grams)
    print(f"対象の既視感率（文字{N}-gram）: {tv:.3f}")
    print(f"コーパス基準（leave-one-out）: 最小 {min(base_vals):.3f} / 平均 {sum(base_vals)/len(base_vals):.3f} / 最大 {max(base_vals):.3f}")
    for name, v in sorted(baselines, key=lambda x: -x[1]):
        print(f"  基準 {name}: {v:.3f}")

    scored = []
    for s in sentences(target_text):
        g = grams(s)
        if not g:
            continue
        scored.append((sum(1 for x in g if x in all_grams) / len(g), s))
    scored.sort(reverse=True)
    print(f"\nありふれた文の候補（上位{args.top}）:")
    for v, s in scored[: args.top]:
        print(f"  {v:.2f}  {s[:70]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
