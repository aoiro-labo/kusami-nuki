#!/usr/bin/env python3
"""kusami-nuki の照合スクリプト。

校閲前後の2ファイル（または標準入力）を比べ、数値・固有名詞らしき語・
指定した禁止語の増減を出す。差分は「直してよいか」の判定ではなく、
照合の候補として使う。

使い方:
  python3 kusami_check.py --source 原文.md --final 最終稿.md [--words 記録,裏事情]
  python3 kusami_check.py --source 原文.md --final 最終稿.md --words-file words.txt
  python3 kusami_check.py --source 原文.md --final 最終稿.md --record-dir .kusami/runs

--record-dir を付けると、照合の控え（run ID、両ファイルの sha256、結果の
要約）をそのフォルダへ残す。後から「いつ、どの版同士を照合したか」を
辿れるようにするためのもので、判定には使わない。
"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

NUM_RE = re.compile(r"[0-9０-９]+(?:[.,，、][0-9０-９]+)?")
KATA_RE = re.compile(r"[ァ-ヶー]{2,}")
LATIN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_+.\-]{1,}")


def norm_num(s):
    return unicodedata.normalize("NFKC", s)


def extract(text):
    nums = Counter(norm_num(m) for m in NUM_RE.findall(text))
    kata = Counter(KATA_RE.findall(text))
    latin = Counter(LATIN_RE.findall(text))
    return nums, kata, latin


def diff_report(label, before, after):
    lines = []
    gone = before - after
    added = after - before
    for k, v in sorted(gone.items()):
        lines.append(f"  消えた: {k}（{v}件）")
    for k, v in sorted(added.items()):
        lines.append(f"  増えた: {k}（{v}件）")
    if lines:
        print(f"{label}:")
        print("\n".join(lines))
    else:
        print(f"{label}: 増減なし")
    return bool(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True)
    ap.add_argument("--final", required=True)
    ap.add_argument("--words", default="")
    ap.add_argument("--words-file", default="")
    ap.add_argument("--record-dir", default="")
    args = ap.parse_args()

    with open(args.source, encoding="utf-8") as f:
        src = f.read()
    with open(args.final, encoding="utf-8") as f:
        fin = f.read()

    words = [w.strip() for w in args.words.split(",") if w.strip()]
    if args.words_file:
        with open(args.words_file, encoding="utf-8") as f:
            words += [ln.strip() for ln in f if ln.strip()]

    s_nums, s_kata, s_latin = extract(src)
    f_nums, f_kata, f_latin = extract(fin)

    changed = False
    changed |= diff_report("数値", s_nums, f_nums)
    changed |= diff_report("カタカナ語", s_kata, f_kata)
    changed |= diff_report("英字の語", s_latin, f_latin)

    if words:
        print("禁止語（最終稿）:")
        hit = False
        for w in words:
            c = fin.count(w)
            if c:
                print(f"  {w}: {c}件")
                hit = True
        if not hit:
            print("  なし")

    print("照合: " + ("差分あり（候補として1つずつ確かめること）" if changed else "数値・固有名詞に増減なし"))

    if args.record_dir:
        now = datetime.now(timezone.utc)
        run_id = now.strftime("%Y%m%dT%H%M%SZ") + "-" + hashlib.sha256(fin.encode()).hexdigest()[:8]
        record = {
            "run_id": run_id,
            "checked_at": now.isoformat(),
            "source": args.source,
            "final": args.final,
            "source_sha256": hashlib.sha256(src.encode()).hexdigest(),
            "final_sha256": hashlib.sha256(fin.encode()).hexdigest(),
            "numbers_changed": bool((s_nums - f_nums) or (f_nums - s_nums)),
            "terms_changed": bool((s_kata - f_kata) or (f_kata - s_kata) or (s_latin - f_latin) or (f_latin - s_latin)),
            "banned_words_checked": words,
            "banned_words_remaining": {w: fin.count(w) for w in words if fin.count(w)},
        }
        out_dir = Path(args.record_dir) / run_id
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "record.json").write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"照合の控え: {out_dir}/record.json（run {run_id}）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
