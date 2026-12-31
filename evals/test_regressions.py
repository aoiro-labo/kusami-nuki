#!/usr/bin/env python3
"""検出スクリプトの誤検出・環境依存の回帰テスト。

使い方:
    python3 evals/test_regressions.py
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINT = ROOT / "skills/kusami-nuki/scripts/kusami_lint.py"
DETECT = ROOT / "skills/kusami-nuki/scripts/kusami_detect.py"
ENV = dict(os.environ, PYTHONIOENCODING="utf-8")


def run_json(script: Path, text: str, env=None):
    with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
        f.write(text)
        path = f.name
    try:
        r = subprocess.run(
            [sys.executable, str(script), path, "--json"],
            capture_output=True, text=True, encoding="utf-8", env=env or ENV,
        )
        if r.returncode != 0:
            raise AssertionError(r.stderr)
        return json.loads(r.stdout)
    finally:
        Path(path).unlink()


def lint(text: str):
    return run_json(LINT, text)


def detect(text: str):
    return run_json(DETECT, text)["metrics"]


class DialogueQuoteTest(unittest.TestCase):
    def test_embedded_dialogue_is_not_narrative_quote(self):
        findings = lint("彼女は「おはよう」と言った。\n")
        kinds = [f["kind"] for f in findings]
        self.assertNotIn("地の文の鉤括弧", kinds)

    def test_line_start_dialogue_is_not_narrative_quote(self):
        findings = lint("「おはよう」\n")
        kinds = [f["kind"] for f in findings]
        self.assertNotIn("地の文の鉤括弧", kinds)

    def test_dialogue_with_intervening_word_is_not_narrative_quote(self):
        findings = lint("宮下は「ああ」とだけ返した。\n")
        kinds = [f["kind"] for f in findings]
        self.assertNotIn("地の文の鉤括弧", kinds)

    def test_concept_quote_is_still_narrative_quote(self):
        findings = lint("これは「記録」という言葉の問題だ。\n")
        kinds = [f["kind"] for f in findings]
        self.assertIn("地の文の鉤括弧", kinds)

    def test_concept_quote_with_toiu_is_not_dialogue(self):
        findings = lint("これは「記録」という言葉の問題だ。\n")
        kinds = [f["kind"] for f in findings]
        self.assertIn("地の文の鉤括弧", kinds)


class QuotedCommaTest(unittest.TestCase):
    def test_comma_inside_dialogue_is_ignored(self):
        findings = lint("「お茶は、やめるわ」と彼女が言った。\n")
        kinds = [f["kind"] for f in findings]
        self.assertNotIn("短い主題の読点", kinds)

    def test_comma_inside_parentheses_is_ignored(self):
        findings = lint("補足（Aは、B）です。\n")
        kinds = [f["kind"] for f in findings]
        self.assertNotIn("短い主題の読点", kinds)


class NearRepeatTest(unittest.TestCase):
    def test_shifted_windows_are_counted_once(self):
        metrics = detect("問題はありませんでした。\n\n問題はありませんでした。\n")
        self.assertEqual(metrics["近接反復候補"], 1)
        self.assertTrue(metrics["反復フレーズ上位"][0].startswith("問題はありませんでした"))


CORPUS = ROOT / "evals/corpus"


class YomiyasuLayerTest(unittest.TestCase):
    def test_metaphor_verb_is_flagged(self):
        kinds = [f["kind"] for f in lint("仕様が静かに壊れる。\n")]
        self.assertIn("比喩動詞", kinds)

    def test_physical_break_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("時計が壊れた。\n")]
        self.assertNotIn("比喩動詞", kinds)

    def test_translationese_is_flagged(self):
        kinds = [f["kind"] for f in lint("検討することが可能です。\n")]
        self.assertIn("直訳調", kinds)

    def test_bold_label_is_flagged(self):
        kinds = [f["kind"] for f in lint("- **速度**: 速い\n")]
        self.assertIn("太字ラベル", kinds)

    def test_ordered_bold_label_is_flagged(self):
        kinds = [f["kind"] for f in lint("1. **速度**：速い\n")]
        self.assertIn("太字ラベル", kinds)

    def test_long_topic_comma_is_flagged(self):
        kinds = [f["kind"] for f in lint("このリポジトリの開発は、yomiyasu を参考にする。\n")]
        self.assertIn("短い主題の読点", kinds)

    def test_quoted_negative_parallelism_is_flagged(self):
        kinds = [f["kind"] for f in lint("「AではなくB」という型。\n")]
        self.assertIn("引用内の否定対比", kinds)

    def test_negation_affirmation_is_flagged(self):
        kinds = [f["kind"] for f in lint("これは速さではない。むしろ軽さだ。\n")]
        self.assertIn("否定と肯定の対比", kinds)

    def test_quoted_denial_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("「AではなくB」という型。\n")]
        self.assertNotIn("否定対比", kinds)


class YomiyasuParityTest(unittest.TestCase):
    def test_sentence_end_repetition_is_flagged(self):
        kinds = [f["kind"] for f in lint("これはAです。これはBです。これはCです。\n")]
        self.assertIn("文末の同型反復", kinds)

    def test_say_hedge_is_flagged(self):
        kinds = [f["kind"] for f in lint("大切なのは記録だと言えるでしょう。\n")]
        self.assertIn("言い切りを避ける", kinds)

    def test_trailing_colon_is_flagged(self):
        kinds = [f["kind"] for f in lint("手順：\n")]
        self.assertIn("行末のコロン", kinds)

    def test_metaphor_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("### 記録の土台\n")]
        self.assertIn("比喩の見出し", kinds)

    def test_slop_vocabulary_is_flagged(self):
        kinds = [f["kind"] for f in lint("土台そのものが古い。\n")]
        self.assertIn("スロップ語彙", kinds)

    def test_dash_decoration_is_flagged(self):
        for text in ("前—後\n", "前―後\n", "前─後\n", "前－後\n", "前–後\n", "前ーー後\n", "日本語-英語\n"):
            kinds = [f["kind"] for f in lint(text)]
            self.assertIn("ダッシュの演出", kinds, text)

    def test_katakana_long_vowel_and_numeric_range_are_not_flagged(self):
        for text in (
            "コーヒーを飲む。\n",
            "1-2の範囲。\n",
            "--strict を付ける。\n",
            "---|---\n",
            "---\n",
            "## 2.37.0 - 2026-12-10\n",
            "- 項目\n",
            "長音（ー）、ダッシュ（―）、罫線（─）など。\n",
        ):
            kinds = [f["kind"] for f in lint(text)]
            self.assertNotIn("ダッシュの演出", kinds, text)

    def test_list_ratio_is_flagged(self):
        flags = detect("- 一\n- 二\n- 三\n- 四\n本文。\n")["候補カテゴリ数"]
        self.assertGreaterEqual(flags, 1)

    def test_emoji_is_flagged(self):
        flags = detect("完了🚨\n")["候補カテゴリ数"]
        self.assertGreaterEqual(flags, 1)

    def test_connective_bias_is_flagged(self):
        metrics = detect("しかし、Aだ。また、Bだ。しかし、Cだ。また、Dだ。一方、Eだ。\n")
        self.assertLessEqual(metrics["接続詞の種類数"], 3)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_uniform_paragraph_length_is_flagged(self):
        metrics = detect("あ" * 40 + "。\n\n" + "い" * 40 + "。\n\n" + "う" * 40 + "。\n\n" + "え" * 40 + "。\n")
        self.assertLess(metrics["段落長CV"], 0.35)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_flat_sentence_rhythm_is_flagged(self):
        text = "".join("あ" * 30 + "。" for _ in range(8))
        metrics = detect(text)
        self.assertLess(metrics["文長バースト性"], -0.24)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_negation_contrast_ratio_is_flagged(self):
        metrics = detect("AではなくBだ。CではなくDだ。Eだ。Fだ。Gだ。Hだ。Iだ。Jだ。\n")
        self.assertGreaterEqual(metrics["否定対比率%"], 3.0)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)


class WebNovelConventionTest(unittest.TestCase):
    def test_single_ellipsis_is_flagged(self):
        kinds = [f["kind"] for f in lint("そうか…。\n")]
        self.assertIn("三点リーダー（単独）", kinds)

    def test_double_ellipsis_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("そうか……。\n")]
        self.assertNotIn("三点リーダー（単独）", kinds)
        self.assertNotIn("三点リーダー（過剰）", kinds)

    def test_triple_ellipsis_is_flagged(self):
        kinds = [f["kind"] for f in lint("そうか………。\n")]
        self.assertIn("三点リーダー（過剰）", kinds)

    def test_dialogue_final_period_is_flagged(self):
        kinds = [f["kind"] for f in lint("「そうだ。」と言った。\n")]
        self.assertIn("会話の末尾の句点", kinds)

    def test_question_mark_without_space_is_flagged(self):
        kinds = [f["kind"] for f in lint("本当？そうだ。\n")]
        self.assertIn("疑問符・感嘆符の後の空白", kinds)

    def test_question_mark_with_space_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("本当？ そうだ。\n")]
        self.assertNotIn("疑問符・感嘆符の後の空白", kinds)

    def test_emotion_explanation_is_flagged(self):
        kinds = [f["kind"] for f in lint("彼は怒りと悲しみが入り混じった感情を抱いていた。\n")]
        self.assertIn("心理の説明", kinds)

    def test_pronoun_density_is_flagged(self):
        metrics = detect("彼は歩いた。" * 20)
        self.assertGreaterEqual(metrics["主語の明示/1000字"], 8)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_summary_cliche_is_flagged(self):
        kinds = [f["kind"] for f in lint("こうして新たな一歩を踏み出すことになった。\n")]
        self.assertIn("まとめの定型", kinds)

    def test_summary_cliche_with_new_story_is_flagged(self):
        kinds = [f["kind"] for f in lint("新しい物語を刻み始めた。\n")]
        self.assertIn("まとめの定型", kinds)

    def test_explanatory_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("突然、招待状に変わったのである。\n")]
        self.assertIn("文末の説明調", kinds)

    def test_simile_cliche_is_flagged(self):
        kinds = [f["kind"] for f in lint("本棚が迷路のように並んでいる。\n")]
        self.assertIn("比喩の定型", kinds)

    def test_metaphor_verb_in_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("日常に新しい物語を刻み始めた。\n")]
        self.assertIn("比喩動詞", kinds)

    def test_moral_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("明日が必ず来るとは限らない。だからこそ、今日のうちに伝えておこうと思った。\n")]
        self.assertIn("教訓の定型", kinds)

    def test_bold_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("### **午後七時の忘れ物**\n")]
        self.assertIn("見出し内の太字", kinds)

    def test_halfwidth_dialogue_quote_is_not_narrative(self):
        kinds = [f["kind"] for f in lint("｢おはよう｣\n")]
        self.assertNotIn("地の文の鉤括弧", kinds)

    def test_halfwidth_concept_quote_is_narrative(self):
        kinds = [f["kind"] for f in lint("これは｢記録｣という語だ。\n")]
        self.assertIn("地の文の鉤括弧", kinds)

    def test_halfwidth_dialogue_final_period_is_flagged(self):
        kinds = [f["kind"] for f in lint("｢そうだ。｣と言った。\n")]
        self.assertIn("会話の末尾の句点", kinds)

    def test_sentence_initial_connective_is_flagged(self):
        kinds = [f["kind"] for f in lint("そして、歩いた。そうして、帰った。\n")]
        self.assertIn("文頭の接続詞", kinds)

    def test_hedge_is_flagged(self):
        kinds = [f["kind"] for f in lint("そうなのかもしれない。\n")]
        self.assertIn("言い切りを避ける", kinds)

    def test_consequence_cliche_is_flagged(self):
        kinds = [f["kind"] for f in lint("遠回りをすることになった。\n")]
        self.assertIn("帰結の定型", kinds)

    def test_body_language_cliche_is_flagged(self):
        kinds = [f["kind"] for f in lint("彼はため息をついた。\n")]
        self.assertIn("動作の定型", kinds)

    def test_symbol_separator_is_flagged(self):
        kinds = [f["kind"] for f in lint("◇◇\n")]
        self.assertIn("区切り記号", kinds)

    def test_structure_label_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("### **起**\n")]
        self.assertIn("構成ラベル", kinds)

    def test_bold_structure_label_is_flagged(self):
        kinds = [f["kind"] for f in lint("**起**\n")]
        self.assertIn("構成ラベル", kinds)

    def test_familiar_props_are_flagged(self):
        metrics = detect("駅の忘れ物センターで、懐中時計と手紙と写真の入ったトランクを見つけた。\n")
        self.assertGreaterEqual(metrics["定番の小道具"], 5)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_short_line_blank_format_is_flagged(self):
        metrics = detect("一文。\n\n二文。\n\n三文。\n\n四文。\n\n五文。\n")
        self.assertGreaterEqual(metrics["一文段落の比率%"], 70)
        self.assertGreaterEqual(metrics["候補カテゴリ数"], 1)

    def test_reflective_summary_is_flagged(self):
        kinds = [f["kind"] for f in lint("立ち止まることを教えてくれたのは、彼だった。そう思えた朝だった。\n")]
        self.assertIn("まとめの定型", kinds)

    def test_reversal_assertion_is_flagged(self):
        kinds = [f["kind"] for f in lint("時間に追われていたのは、私のほうだった。\n")]
        self.assertIn("反転の断定", kinds)

    def test_quiet_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("それでいい、と思う。ただ、戸は開けておこう。誰かが来るかもしれないから。\n")]
        self.assertIn("静かな結び", kinds)

    def test_output_note_is_flagged(self):
        kinds = [f["kind"] for f in lint("（約500字。段落は起・承・転・結の順です。）\n")]
        self.assertIn("本文外の注記", kinds)
        kinds = [f["kind"] for f in lint("構成の意図：起で日常を描き、転で価値観を反転させる。\n")]
        self.assertIn("本文外の注記", kinds)
        kinds = [f["kind"] for f in lint("**空の鞄**（本文3003字）\n")]
        self.assertIn("本文外の注記", kinds)
        kinds = [f["kind"] for f in lint("（505字）\n")]
        self.assertIn("本文外の注記", kinds)
        kinds = [f["kind"] for f in lint("起は、空の鞄で順路を歩く青木。承は、母の手紙。転は、未配達。結は、余白。\n")]
        self.assertIn("本文外の注記", kinds)

    def test_narrative_explanation_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("そうして今日も冬の一日が始まったのだった。\n")]
        self.assertIn("文末の説明調", kinds)

    def test_action_beat_variants_are_flagged(self):
        kinds = [f["kind"] for f in lint("彼は深々と頭を下げ、小さく息を吐いた。\n")]
        self.assertIn("動作の定型", kinds)

    def test_lesson_ending_is_flagged(self):
        kinds = [f["kind"] for f in lint("今度は、忘れ物をしないように。\n")]
        self.assertIn("教訓の定型", kinds)

    def test_article_slop_phrases_are_flagged(self):
        text = (
            "この記事では、まず基本を説明し、最後に応用を扱います。\n"
            "これは不可欠な核心的機能だ。\n"
            "本質を掘り下げる。\n"
            "この観点から見ると、導入は簡単だ。\n"
            "同じ前置きを書いていませんか。\n"
            "こんな経験はありませんか？\n"
        )
        kinds = {f["kind"] for f in lint(text)}
        for kind in ("構成の予告", "スロップ語彙", "中身のない動詞", "ぼかしの接続", "読者への問いかけ"):
            self.assertIn(kind, kinds)

    def test_promo_and_reveal_are_flagged(self):
        text = "登録者6,000人以上！ニュースレターは無料で読めます。\n最後に種明かしをします。\n"
        kinds = {f["kind"] for f in lint(text)}
        self.assertIn("宣伝の締め", kinds)
        self.assertIn("種明かし", kinds)

    def test_bait_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("## 【完全保存版】AI術10選\n")]
        self.assertIn("釣り見出し", kinds)
        kinds = [f["kind"] for f in lint("今日は63個の部品と95個の工具を確認した。\n")]
        self.assertNotIn("釣り見出し", kinds)
        kinds = [f["kind"] for f in lint("テスト\n\n【制度の名前】に申し込めるかを確かめたいので、下調べをしてください。\n")]
        self.assertNotIn("釣り見出し", kinds)

    def test_sns_promo_variants_are_flagged(self):
        text = (
            "【36時間限定】配ります。いいね・リポストで受け取れます。\n"
            "いつでも見返せるように【保存】してください。保存推奨です。\n"
            "コメント欄で教えてください。フォローもよろしくお願いします。\n"
        )
        kinds = [f["kind"] for f in lint(text)]
        self.assertGreaterEqual(kinds.count("宣伝の締め"), 3)

    def test_fear_and_ease_appeals_are_flagged(self):
        text = (
            "これ気づいてない人多いですが、書かせてる人の9割が同じところでバレてます。\n"
            "知らないまま使うと性能の半分も引き出せません。日給495万円稼げる件です。\n"
            "コピペ5秒で、絵心は1ミリも要りません。AIに丸投げしてください。\n"
        )
        kinds = {f["kind"] for f in lint(text)}
        self.assertIn("不安の訴求", kinds)
        self.assertIn("手軽さの誇張", kinds)

    def test_decorated_separators_are_flagged(self):
        kinds = [f["kind"] for f in lint("════════════\n見出し\n━━ 最初に知っておく3大用語 ━━\n")]
        self.assertGreaterEqual(kinds.count("区切り記号"), 2)

    def test_double_bracket_limited_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("【【完全保存版】無料特典を配布します】\n")]
        self.assertIn("釣り見出し", kinds)


class NonCommercialSlopTest(unittest.TestCase):
    def test_article_points_preview_is_flagged(self):
        kinds = [f["kind"] for f in lint("この記事のポイント\n\n- 要点です。\n")]
        self.assertIn("構成の予告", kinds)

    def test_fiction_case_is_flagged(self):
        kinds = [f["kind"] for f in lint("【事例（フィクション）】30代のAさんは悩んでいました。\n")]
        self.assertIn("フィクション事例", kinds)

    def test_emoji_heading_is_flagged(self):
        kinds = [f["kind"] for f in lint("## ✅まとめ\n\n本文です。\n")]
        self.assertIn("絵文字見出し", kinds)

    def test_plain_heading_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("## まとめ\n\n本文です。\n")]
        self.assertNotIn("絵文字見出し", kinds)


class AbstractNounTest(unittest.TestCase):
    def test_abstract_noun_phrasing_is_flagged(self):
        text = "購入者かどうかを確認する作りにはなっていない。扱われる余地がある。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("抽象名詞の言い回し", kinds)

    def test_plain_verb_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("購入者かどうかを確認しない。\n")]
        self.assertNotIn("抽象名詞の言い回し", kinds)


class HowtoSlopTest(unittest.TestCase):
    def test_stacked_disclaimers_are_flagged(self):
        text = (
            "本ガイドは公式の仕様書ではなく、実際の利用経験に基づいてまとめた対策です。"
            "利用環境によって動作が異なる場合があります。\n"
        )
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("留保・免責", kinds)
        self.assertGreaterEqual(detect(text)["留保・免責"], 2)

    def test_disclaimer_in_note_is_not_flagged_by_lint(self):
        kinds = [f["kind"] for f in lint("※公式の仕様書ではありません。\n")]
        self.assertNotIn("留保・免責", kinds)

    def test_negative_and_preparatory_howto_is_flagged(self):
        text = "設定はしない。先に控えを取っておく。確認はしない。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("ハウツーの否定・準備形", kinds)
        self.assertGreaterEqual(detect(text)["ハウツーの否定・準備形"], 3)

    def test_effect_and_difference_without_content_are_flagged(self):
        kinds = [f["kind"] for f in lint("この対策が効く。従来とは別物だ。\n")]
        self.assertIn("比喩動詞", kinds)
        self.assertIn("スロップ語彙", kinds)

    def test_literal_effect_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("この薬が効く。\n")]
        self.assertNotIn("比喩動詞", kinds)

    def test_mixed_list_endings_are_flagged(self):
        text = "- 設定の確認\n- 控えを取ること\n- 再起動してください\n- 結果を見る\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("箇条書きの文体混在", kinds)
        self.assertEqual(1, detect(text)["箇条書きの文体混在"])

    def test_uniform_list_endings_are_not_flagged(self):
        text = "- 設定を確認する\n- 控えを取る\n- 結果を見る\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertNotIn("箇条書きの文体混在", kinds)

    def test_prose_fragment_is_flagged_but_heading_is_not(self):
        kinds = [f["kind"] for f in lint("設定を変更する前に確認する項目\n")]
        self.assertIn("体言止めの断片", kinds)
        kinds = [f["kind"] for f in lint("## 設定を変更する前に確認する項目\n")]
        self.assertNotIn("体言止めの断片", kinds)


class SectionLandingTest(unittest.TestCase):
    def test_repeated_section_landings_are_flagged(self):
        text = (
            "前置きを候補にするのはこの層を見るためです。"
            "文長を見るのは予測のリズムを測るためです。"
            "この研究は接続詞を見る根拠になります。"
            "ただし、すべての文章に一般化できるものではありません。\n"
        )
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("節末の接続定型", kinds)
        self.assertIn("留保・免責", kinds)
        self.assertGreaterEqual(detect(text)["節末の接続定型"], 3)

    def test_plain_statement_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("文長CVと接続詞を数えます。\n")]
        self.assertNotIn("節末の接続定型", kinds)


class DefensiveLandingTest(unittest.TestCase):
    def test_defensive_landings_are_flagged(self):
        text = "つまり相手側が動いていることと矛盾しません。この結果は先行研究を否定するものではない。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("弁護の着地", kinds)
        self.assertGreaterEqual(detect(text)["弁護の着地"], 2)

    def test_plain_statement_is_not_flagged(self):
        kinds = [f["kind"] for f in lint("相手側は動いていて、落ちているのはこちらの経路です。\n")]
        self.assertNotIn("弁護の着地", kinds)


class ScriptNarrationTest(unittest.TestCase):
    def test_stage_directions_are_flagged(self):
        text = "説明はここまで。それでは見比べてみましょう。ご覧いただきありがとうございました。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("段取り宣言", kinds)
        self.assertGreaterEqual(detect(text)["段取り宣言"], 2)

    def test_structure_preview_is_flagged(self):
        text = "今回は現場を辿ります。後半では車を並べます。そして最後に呼びかけをお伝えします。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("構成の予告", kinds)
        self.assertGreaterEqual(detect(text)["構成の予告"], 2)

    def test_next_episode_preview_closing_is_flagged(self):
        text = "次回第3話では数字で検証します。あなたはこの説をどう考えますか。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("次回予告と問いかけの締め", kinds)
        self.assertGreaterEqual(detect(text)["次回予告と問いかけの締め"], 2)

    def test_fact_speculation_boundary_declaration_is_flagged(self):
        text = "一部に制作者の推察を含みます。ここからは制作者の独自検証です。あくまで制作者の推察です。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("事実と考察の境界の宣言", kinds)
        self.assertGreaterEqual(detect(text)["事実と考察の境界の宣言"], 2)

    def test_ambiguous_reading_word_is_flagged(self):
        kinds = [f["kind"] for f in lint("この文書を正本として扱います。\n")]
        self.assertIn("読みで意味が変わる語", kinds)


class PatternBatchTest(unittest.TestCase):
    def test_filler_and_stock_closing_are_flagged(self):
        text = "見落とされがちな点です。いかがでしたでしょうか。参考になれば幸いです。\n"
        self.assertIn("前置フィラーと定型の結び", [f["kind"] for f in lint(text)])
        self.assertGreaterEqual(detect(text)["前置フィラーと定型の結び"], 2)

    def test_chat_reply_remnant_is_flagged(self):
        text = "ご質問ありがとうございます。必要なら次に手順を書きます。\n"
        self.assertIn("チャット応答の名残", [f["kind"] for f in lint(text)])

    def test_subjectless_judgment_is_flagged(self):
        text = "用途は多岐にわたります。今や欠かせない存在です。対応が求められています。\n"
        self.assertIn("判断主体のない言い回し", [f["kind"] for f in lint(text)])
        self.assertGreaterEqual(detect(text)["判断主体のない言い回し"], 2)

    def test_placeholder_is_flagged(self):
        self.assertIn("仮置きの残り", [f["kind"] for f in lint("宛先は〇〇です。【要確認】\n")])


class OpencodeCorpusPatternTest(unittest.TestCase):
    def test_foreign_script_mixing_is_flagged(self):
        self.assertIn("他言語の混入", [f["kind"] for f in lint("データ结构を確認しました。주변の値です。\n")])
        self.assertGreaterEqual(detect("データ结构を確認しました。\n")["他言語の混入"], 1)

    def test_arrow_density_is_measured(self):
        text = "入力 → 変換 → 出力 → 保存 → 検証 → 完了。" * 3 + "\n"
        self.assertGreater(detect(text)["矢印/1000字"], 2)

    def test_choice_closing_and_self_evaluation_are_flagged(self):
        self.assertIn("選択肢提示の締め", [f["kind"] for f in lint("AとB、どれからやる？\n")])
        self.assertIn("自己評価の冒頭", [f["kind"] for f in lint("良い指摘です。その通りで、完全に甘かったです。\n")])


class SnsPostPatternTest(unittest.TestCase):
    def test_misrecognition_story_is_flagged(self):
        text = "犯人は動画生成だと思い込んでいた。調べたら全然違った。\n"
        self.assertIn("誤認と真犯人の物語", [f["kind"] for f in lint(text)])
        self.assertGreaterEqual(detect(text)["誤認と真犯人の物語"], 2)

    def test_doubled_punctuation_is_flagged(self):
        text = "さすがに焦った、、、\n"
        self.assertIn("句読点の重複", [f["kind"] for f in lint(text)])
        self.assertGreaterEqual(detect(text)["句読点の重複"], 1)

    def test_agreement_question_is_flagged(self):
        text = "最近、消費が激しくないですか？原因を調べました。\n"
        self.assertIn("読者への問いかけ", [f["kind"] for f in lint(text)])


class SnsHookPatternTest(unittest.TestCase):
    def test_contrast_catchphrase_and_halfwidth_quote_are_flagged(self):
        text = '同じ条件、同じ材料、同じ予算。違うのは"中身"だけ。\n'
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("対比の決めゼリフ", kinds)
        self.assertIn("半角引用符", kinds)
        self.assertGreaterEqual(detect(text)["対比の決めゼリフ"], 1)
        for variant in ("同じ条件でも、違うのは中身だけ。\n", "条件は同じ。違うのは使い方だけです。\n"):
            self.assertIn("対比の決めゼリフ", [f["kind"] for f in lint(variant)])
            self.assertGreaterEqual(detect(variant)["対比の決めゼリフ"], 1)
        self.assertGreaterEqual(detect(text)["半角引用符"], 1)

    def test_teaser_question_and_arrow_are_flagged(self):
        text = "AIは何を選ぶのか。\n↓続きはこちら\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("煽りの問い", kinds)
        self.assertIn("誘導の矢印", kinds)
        self.assertGreaterEqual(detect(text)["煽りの問い"], 1)
        self.assertGreaterEqual(detect(text)["誘導の矢印"], 1)


class HookFlowPatternTest(unittest.TestCase):
    def test_stacked_hook_kinds_are_counted(self):
        text = '同じ条件、同じ材料、同じ予算。違うのは"中身"だけ。AIは何を選ぶのか。\n↓続きはこちら\n'
        self.assertGreaterEqual(detect(text)["煽りの型の種類数"], 3)


class NarrationPatternTest(unittest.TestCase):
    def test_self_question_and_scope_declaration_are_flagged(self):
        text = "本当に当時の音源なんでしょうか？ここで問題にしているのは歌声ではありません。今回の話は作られた時期ではありません。\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("自問の反復", kinds)
        self.assertIn("論点の切り分け宣言", kinds)
        self.assertGreaterEqual(detect(text)["論点の切り分け宣言"], 2)

    def test_explanatory_endings_and_presentation_are_measured(self):
        text = "ノイズが入っているんです。音が入っていないわけです。素材が必要だということです。聴いてみましょう。\n" * 3
        self.assertGreater(detect(text)["説明調の文末/1000字"], 2.5)
        self.assertIn("段取り宣言", [f["kind"] for f in lint(text)])


class AiVocabularyTest(unittest.TestCase):
    def test_metaphor_nouns_are_flagged(self):
        text = "正本を台帳に登録し、粒度をそろえる。\n"
        self.assertIn("AI語彙の比喩名詞", [f["kind"] for f in lint(text)])
        self.assertGreaterEqual(detect(text)["AI語彙の比喩名詞"], 2)


class SnsIntroTest(unittest.TestCase):
    def test_hype_label_and_symbol_bullets_are_flagged(self):
        text = "【有益】新しい道具が出た。何が違うかって？\n◆ 検査する\n◆ 直す\n◆ 取り込む\n"
        kinds = [f["kind"] for f in lint(text)]
        self.assertIn("煽りラベル", kinds)
        self.assertIn("記号箇条書き", kinds)
        self.assertIn("自問の反復", kinds)
        self.assertGreaterEqual(detect(text)["記号箇条書き"], 3)


class QiitaSummaryTest(unittest.TestCase):
    def test_section_ref_copula_and_evasion_are_flagged(self):
        text = "詳細は§5を見よ。本書は入門書として位置づけられています。重要な役割を果たしています。結論はケースバイケースです。\n"
        kinds = [f["kind"] for f in lint(text)]
        for kind in ("節参照記号", "コピュラ回避", "結論回避の定型"):
            self.assertIn(kind, kinds)
        self.assertGreaterEqual(detect(text)["コピュラ回避"], 2)


class BoundaryCorpusTest(unittest.TestCase):
    def test_clean_corpus_has_no_lint_candidates(self):
        for name in ("natural_dialogue.md", "natural_parentheses.md", "natural_idioms.md", "natural_numbers.md"):
            with self.subTest(name=name):
                findings = lint((CORPUS / name).read_text(encoding="utf-8"))
                self.assertEqual([], findings, name)

    def test_quote_corpus_keeps_narrative_quote_candidates(self):
        findings = lint((CORPUS / "natural_quotes.md").read_text(encoding="utf-8"))
        self.assertTrue(findings)
        self.assertTrue(any(f["kind"] == "地の文の鉤括弧" for f in findings))
        self.assertTrue(
            all(f["kind"] in ("地の文の鉤括弧", "引用内の否定対比") for f in findings)
        )

    def test_dialogue_corpus_has_no_narrative_quote_metric(self):
        metrics = detect((CORPUS / "natural_dialogue.md").read_text(encoding="utf-8"))
        self.assertEqual(0.0, metrics["地の文の鉤括弧/1000字"])


class CorpusIndexTest(unittest.TestCase):
    def test_index_matches_files(self):
        raw = CORPUS / "raw"
        items = json.loads((raw / "index.json").read_text(encoding="utf-8"))["items"]
        listed = set()
        for it in items:
            with self.subTest(id=it["id"]):
                text = (raw / it["file"]).read_text(encoding="utf-8")
                self.assertEqual(it["chars"], len(text))
                self.assertTrue(it["prompt"])
                listed.add(it["file"])
                if it["applied_file"]:
                    applied = (raw / it["applied_file"]).read_text(encoding="utf-8")
                    self.assertEqual(it["applied_chars"], len(applied))
                    listed.add(it["applied_file"])
        on_disk = {f.name for f in raw.glob("*.md") if f.name != "README.md"}
        self.assertEqual(on_disk, listed)

    def test_synthetic_examples_are_labelled(self):
        raw = CORPUS / "raw"
        items = json.loads((raw / "index.json").read_text(encoding="utf-8"))["items"]
        for it in items:
            if it["id"] in ("sns-promo", "article-howto", "essay-thin"):
                self.assertEqual(it["model"], "synthetic-example")
                self.assertIsNotNone(it["applied_file"])

    def test_slop_class_is_present(self):
        raw = CORPUS / "raw"
        items = json.loads((raw / "index.json").read_text(encoding="utf-8"))["items"]
        classes = {it["slop_class"] for it in items}
        self.assertEqual(classes, {"obvious", "subtle", "middle"})

    def test_corpus_tool_reads_markdown_and_genre(self):
        raw = CORPUS / "raw"
        script = ROOT / "skills/kusami-nuki/scripts/kusami_corpus.py"
        r = subprocess.run(
            [sys.executable, str(script), str(raw / "story-kishotenketsu-gemini.md"),
             "--corpus", str(raw), "--genre", "小説"],
            capture_output=True, text=True, encoding="utf-8", env=ENV,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("既視感率", r.stdout)
        self.assertNotIn("sns-promo", r.stdout)
        self.assertNotIn("story-kishotenketsu-gemini.md:", r.stdout)


class EncodingTest(unittest.TestCase):
    def test_cp932_console_does_not_crash(self):
        env = dict(ENV, PYTHONIOENCODING="cp932")
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write("これは「記録」という言葉の問題だ。\n")
            path = f.name
        try:
            r = subprocess.run(
                [sys.executable, str(LINT), path],
                capture_output=True, text=True, encoding="utf-8", env=env,
            )
        finally:
            Path(path).unlink()
        self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
