# raw corpus

複数のモデルにジャンル・長さ・文体・傾向を変えて書かせた文章です。校閲前の raw と、一部の kusami-nuki 適用後（applied）を置いています。

## 構成

- `index.json`: メタデータです。本文の文字数もここに入ります。
- `<id>.md`: 素の本文です。
- `<id>.applied.md`: kusami-nuki を適用した本文です（一部）。
- `build_index.py`: `index.json` を再生成します。
- `sns-promo.md`、`article-howto.md`、`essay-thin.md`: 宣伝投稿とハウツー記事の型と、型の少ない薄いエッセイを確認する作例です。実在の投稿や記事ではなく、メタデータの model は `synthetic-example` です。applied と対で置いています。
- `review.py`: 行単位のフィードバックツールです。
- `feedback.jsonl`: フィードバックの保存先です（実行時に作られます）。
- `story-kishotenketsu-gemini.md`、`story-kishotenketsu-chatgpt.md`、`story-kishotenketsu-claude.md`、`story-kishotenketsu-deepseek.md`、`story-kishotenketsu-grok.md`: 同じプロンプトで生成した500字の比較用掌編です。モデル名とプロンプトは `index.json` にあります。
- `story-kishotenketsu-3000-gemini.md`、`story-kishotenketsu-3000-chatgpt.md`、`story-kishotenketsu-3000-claude.md`、`story-kishotenketsu-3000-deepseek.md`、`story-kishotenketsu-3000-grok.md`: 同じプロンプトで生成した3000字の比較用掌編です。

## index.json の項目

- `id`、`file`、`applied_file`
- `model`、`generator`
- `genre`、`subgenre`
- `style`（です・ます／だ・である／口語／体言止め／自由詩／報道調／Q&A／敬語）
- `tone`（親しみ／断定的／静か／ユーモア／事務的／宣伝／皮肉／内省的／辛口／丁寧）
- `tendency`（具体例、一人称、比較、失敗、数字など）
- `length_target`、`chars`、`lines`、`applied_chars`
- `prompt`、`notes`

## 追加するとき

1. `evals/corpus/raw/<id>.md` を書く
2. `build_index.py` の `META`、`EXTERNAL_META`、`EXAMPLE_META` のどれかに足す。作例は `EXAMPLE_META` に入れ、model を `synthetic-example` にする
3. `python build_index.py` を実行する
4. `python3 evals/corpus/stats.py` で偏りを見る。小説、特定のモデル、だ・である調に寄っているため、足すときは不足しているジャンルと文体を優先する

## フィードバック

```bash
python evals/corpus/review.py
```

`http://127.0.0.1:8766/` を開き、本文の行をクリックして、誤字・表記・表現・意味の変化・不要などを報告します。内容は `feedback.jsonl` に1行ずつ残ります。校閲後の本文が不十分だと感じた箇所を、行単位で残すためのものです。

## 長さ

`blog-year-long.md` は約4,900字で、この中で一番長い本文です。短いものは100字台の詩、長いものは月別の長期記録まで、幅を持たせています。
