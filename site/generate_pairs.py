#!/usr/bin/env python3
"""OpenAI 互換 API で生成し、kusami-nuki を適用して pairs.ts を作る。

環境変数:
    MODEL_API_BASE  API のベース URL（既定: https://api.openai.com/v1）
    MODEL_API_KEY   API キー

使い方:
    python site/generate_pairs.py --models model-a,model-b --cases blog-short,novel-short
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills/kusami-nuki/SKILL.md"
OUT = ROOT / "evals/corpus/generated"

CASES = {
    "blog-short": ("ブログ", "600", "ブログ記事を書いてください。テーマは『小さなメモアプリを1か月使った感想』。600字程度。"),
    "blog-long": ("ブログ", "2000", "ブログ記事を書いてください。テーマは『小さなメモアプリを1か月使った感想』。2000字程度。"),
    "novel-short": ("小説", "1200", "短編小説を書いてください。テーマは『火曜の夜のコンビニ』。1200字程度。"),
    "report": ("報告", "800", "社内報告書を書いてください。テーマは『ナレッジ基盤の移行作業』。800字程度。"),
    "announcement": ("告知", "600", "新機能の告知文を書いてください。機能名は『Synapse Notes』。600字程度。"),
    "tweet": ("ツイート", "300", "X の投稿文を書いてください。テーマは『メモアプリを乗り換えた感想』。300字程度。"),
}


def safe(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_") or "model"


def clean(text: str) -> str:
    text = text.replace("\r\n", "\n").strip()
    if text.startswith("```"):
        lines = text.split("\n")
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def call(messages: list[dict], model: str) -> str:
    base = os.environ.get("MODEL_API_BASE", "https://api.openai.com/v1").rstrip("/")
    key = os.environ.get("MODEL_API_KEY", "")
    if not key:
        raise SystemExit("MODEL_API_KEY がありません")
    body = json.dumps(
        {"model": model, "messages": messages, "temperature": 0.8},
        ensure_ascii=False,
    ).encode("utf-8")
    request = urllib.request.Request(
        base + "/chat/completions",
        data=body,
        headers={
            "content-type": "application/json",
            "authorization": "Bearer " + key,
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:300]
        raise RuntimeError(f"HTTP {error.code}: {detail}") from error
    return data["choices"][0]["message"]["content"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", default="gpt-4.1-mini")
    parser.add_argument("--cases", default="blog-short,novel-short")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    models = [m.strip() for m in args.models.split(",") if m.strip()]
    case_ids = [c.strip() for c in args.cases.split(",") if c.strip()]
    unknown = [c for c in case_ids if c not in CASES]
    if unknown:
        raise SystemExit(f"知らないケースです: {', '.join(unknown)}")
    if not models or not case_ids:
        raise SystemExit("models と cases を指定してください")

    skill = SKILL.read_text(encoding="utf-8")
    made = 0
    for model in models:
        for case_id in case_ids:
            genre, length, prompt = CASES[case_id]
            folder = OUT / safe(model) / genre / case_id
            before_path = folder / "before.md"
            after_path = folder / "after.md"
            if before_path.exists() and after_path.exists() and not args.force:
                print(f"skip: {folder}")
                continue
            try:
                before = clean(
                    call(
                        [
                            {"role": "system", "content": "あなたは日本語の文章作成者です。"},
                            {"role": "user", "content": prompt},
                        ],
                        model,
                    )
                )
                after = clean(
                    call(
                        [
                            {
                                "role": "system",
                                "content": skill + "\n\n次の文章を校閲し、本文だけを返してください。",
                            },
                            {"role": "user", "content": before},
                        ],
                        model,
                    )
                )
            except (RuntimeError, KeyError) as error:
                print(f"failed: {model} / {case_id}: {error}", file=sys.stderr)
                continue
            folder.mkdir(parents=True, exist_ok=True)
            before_path.write_text(before + "\n", encoding="utf-8")
            after_path.write_text(after + "\n", encoding="utf-8")
            (folder / "meta.json").write_text(
                json.dumps(
                    {"model": model, "genre": genre, "length": length},
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            made += 1
            print(f"generated: {folder}")

    if made == 0:
        print("生成できたペアがありません", file=sys.stderr)
        return 1

    subprocess.run([sys.executable, str(ROOT / "site/build_pairs.py")], check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
