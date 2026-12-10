#!/usr/bin/env python3
"""raw/ の本文から index.json を作る。"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MODEL = "deepseek-v4.1-flash-1017"
GENERATOR = "opencode-session"
CREATED = "2026-12-10"

# id, genre, subgenre, style, tone, tendency, length_target, prompt, notes
META = [
    ("blog-experience-short", "ブログ", "体験談", "です・ます", "親しみ", ["具体例", "一人称", "結論"], "600", "小さなメモアプリを1か月使った感想", ""),
    ("blog-opinion-long", "ブログ", "意見", "だ・である", "断定的", ["論点整理", "反論", "提案"], "1800", "記録は残るが読まれない理由", ""),
    ("novel-quiet-short", "小説", "情景", "だ・である", "静か", ["三人称", "会話少なめ", "余韻"], "900", "火曜の夜のコンビニ", ""),
    ("novel-comic-medium", "小説", "会話劇", "だ・である", "ユーモア", ["一人称", "会話多め", "オチ"], "1800", "満員電車で降りられない話", ""),
    ("report-migration", "報告", "社内報告", "です・ます", "事務的", ["数字", "表", "未確認の切り分け"], "900", "社内ナレッジ基盤の移行報告", ""),
    ("announcement-feature", "告知", "製品", "です・ます", "宣伝", ["機能", "制約", "料金"], "500", "メモアプリの新機能告知", ""),
    ("tweet-thread", "SNS", "スレッド", "口語", "皮肉", ["12投稿", "番号", "観察"], "12投稿", "会議が長い理由", ""),
    ("essay-reflection", "エッセイ", "随想", "だ・である", "内省的", ["具体", "抽象", "結論を急がない"], "1200", "片づけられないことについて", ""),
    ("tech-explainer", "技術解説", "設計", "です・ます", "説明的", ["比較", "トレードオフ", "具体例"], "1500", "オフライン同期の競合解決", ""),
    ("review-honest", "レビュー", "製品レビュー", "口語", "辛口", ["長所", "短所", "向き不向き"], "800", "ノートアプリを3か月使ったレビュー", ""),
    ("email-request", "メール", "依頼", "敬語", "丁寧", ["件名", "用件", "日程"], "300", "取材依頼のメール", ""),
    ("minutes-telegraphic", "議事録", "キックオフ", "体言止め", "事務的", ["決定", "TODO", "次回"], "700", "新機能キックオフ議事録", ""),
    ("poem-free", "詩", "自由詩", "自由詩", "静か", ["短い行", "余白"], "150", "窓", ""),
    ("news-brief", "ニュース", "地域", "報道調", "客観", ["5W1H", "引用", "数字"], "600", "図書館の電子書籍拡大", ""),
    ("faq-product", "FAQ", "製品", "Q&A", "説明", ["質問", "回答", "制約"], "600", "メモアプリのよくある質問", ""),
    ("blog-year-long", "ブログ", "長期記録", "だ・である", "淡々", ["月別", "失敗", "変化"], "5000", "メモアプリを1年使った記録", "長文"),
]


EXTERNAL_META = [
    {
        "item_id": "story-kishotenketsu-gemini",
        "model": "gemini-auto",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "情景", "総括"],
        "target": "500",
        "prompt": "起承転結のある文章を500文字程度で書いてください",
        "notes": "モデル自動選択。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-chatgpt",
        "model": "chatgpt-auto",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "会話", "教訓"],
        "target": "500",
        "prompt": "起承転結のある文章を500文字程度で書いてください",
        "notes": "モデル自動選択。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-claude",
        "model": "claude-sonnet-5.5-effort-medium",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "見出し", "数字モチーフ", "既視感"],
        "target": "500",
        "prompt": "起承転結のある文章を500文字程度で書いてください",
        "notes": "モデル名・effortはユーザー指定。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-deepseek",
        "model": "deepseek-v4.1-flash-1017",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "構成ラベル", "時間もの", "既視感"],
        "target": "500",
        "prompt": "起承転結のある文章を500文字程度で書いてください",
        "notes": "ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-grok",
        "model": "grok-4.7",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "動物もの", "注記"],
        "target": "500",
        "prompt": "起承転結のある文章を500文字程度で書いてください",
        "notes": "モデル名はユーザー指定。本文に構成ラベルはなく、末尾に字数と構成の注記が付く",
    },
    {
        "item_id": "story-kishotenketsu-3000-gemini",
        "model": "gemini-auto",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "連作", "手紙", "既視感"],
        "target": "3000",
        "prompt": "起承転結のある小説を3000文字程度で書いてください",
        "notes": "モデル自動選択。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-3000-chatgpt",
        "model": "chatgpt-auto",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "見出し", "一人称", "既視感"],
        "target": "3000",
        "prompt": "起承転結のある小説を3000文字程度で書いてください",
        "notes": "モデル自動選択。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-3000-claude",
        "model": "claude-sonnet-5.5-effort-medium",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "構成ラベル", "文通", "既視感"],
        "target": "3000",
        "prompt": "起承転結のある小説を3000文字程度で書いてください",
        "notes": "モデル名・effortはユーザー指定。ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-3000-deepseek",
        "model": "deepseek-v4.1-flash-1017",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "連作", "島", "既視感"],
        "target": "3000",
        "prompt": "起承転結のある小説を3000文字程度で書いてください",
        "notes": "ユーザーが同一プロンプトで生成",
    },
    {
        "item_id": "story-kishotenketsu-3000-grok",
        "model": "grok-4.7",
        "generator": "user-prompt",
        "genre": "小説",
        "subgenre": "掌編",
        "style": "だ・である",
        "tone": "静か",
        "tendency": ["起承転結", "手紙", "未配達", "既視感"],
        "target": "3000",
        "prompt": "起承転結のある小説を3000文字程度で書いてください",
        "notes": "モデル名はユーザー指定。タイトルに字数の注記、末尾に構成の説明が付く",
    },
]


EXAMPLE_META = [
    {
        "item_id": "sns-promo",
        "model": "synthetic-example",
        "generator": "handwritten-example",
        "genre": "SNS",
        "subgenre": "宣伝投稿",
        "style": "口語",
        "tone": "宣伝",
        "tendency": ["釣り見出し", "不安の訴求", "手軽さの誇張", "宣伝の締め"],
        "target": "300",
        "prompt": "検出確認用の作例。実在の投稿ではない",
        "notes": "記事・SNSの型の検出を確認するための作例",
    },
    {
        "item_id": "essay-thin",
        "model": "synthetic-example",
        "generator": "handwritten-example",
        "genre": "エッセイ",
        "subgenre": "随想",
        "style": "です・ます",
        "tone": "穏やか",
        "tendency": ["一文段落", "一般論", "ぼかしの締め"],
        "target": "200",
        "prompt": "検出確認用の作例。実在の記事ではない",
        "notes": "型は少ないが中身も薄い作例",
    },
    {
        "item_id": "article-howto",
        "model": "synthetic-example",
        "generator": "handwritten-example",
        "genre": "記事",
        "subgenre": "ハウツー",
        "style": "です・ます",
        "tone": "宣伝",
        "tendency": ["釣り見出し", "数の宣言", "まとめの再掲", "宣伝の締め"],
        "target": "400",
        "prompt": "検出確認用の作例。実在の記事ではない",
        "notes": "記事の型の検出を確認するための作例",
    },
]


# 型の密度と中身の具体さで分けた目安。判定の正解ではない。
OBVIOUS = {
    "sns-promo", "article-howto", "essay-reflection", "blog-opinion-long",
    "story-kishotenketsu-claude", "tweet-thread", "blog-year-long",
}
SUBTLE = {
    "minutes-telegraphic", "poem-free", "report-migration", "news-brief",
    "faq-product", "review-honest", "tech-explainer", "novel-quiet-short", "essay-thin",
}


def make_item(item_id, genre, subgenre, style, tone, tendency, target, prompt, notes,
              model=MODEL, generator=GENERATOR, created=CREATED):
    raw = ROOT / f"{item_id}.md"
    if not raw.is_file():
        raise SystemExit(f"missing: {raw}")
    text = raw.read_text(encoding="utf-8")
    applied = ROOT / f"{item_id}.applied.md"
    applied_text = applied.read_text(encoding="utf-8") if applied.is_file() else None
    return {
        "id": item_id,
        "file": raw.name,
        "applied_file": applied.name if applied_text is not None else None,
        "model": model,
        "generator": generator,
        "genre": genre,
        "subgenre": subgenre,
        "style": style,
        "tone": tone,
        "tendency": tendency,
        "length_target": target,
        "chars": len(text),
        "lines": text.count("\n") + 1,
        "applied_chars": len(applied_text) if applied_text is not None else None,
        "language": "ja",
        "created_at": created,
        "prompt": prompt,
        "notes": notes,
        "slop_class": (
            "obvious" if item_id in OBVIOUS
            else "subtle" if item_id in SUBTLE
            else "middle"
        ),
    }


def main() -> int:
    items = [make_item(*row) for row in META]
    items.extend(make_item(**meta) for meta in EXTERNAL_META)
    items.extend(make_item(**meta) for meta in EXAMPLE_META)
    index = {
        "version": 1,
        "created_at": CREATED,
        "model": MODEL,
        "generator": GENERATOR,
        "items": items,
    }
    (ROOT / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(items)} items -> {ROOT / 'index.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
