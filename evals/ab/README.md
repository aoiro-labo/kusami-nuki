# A/B 読み比べツール

A/B 画面の着想は [nanaism/yomiyasu](https://github.com/nanaism/yomiyasu) の A/B 比較ツール（MIT）から得ています。文言・レイアウト・実装は独自です（[CREDITS.md](../../CREDITS.md)）。

2つの文を左右ランダムに並べ、どちらがよいかを理由つきで記録するためのローカルツールです。どちらが元の A/B かは、記録するまで表示しません。点数や合否は出しません。どの型を許容するか、どの基準を重視するかは、使う人が決めます。

## 1コマンドで回す

生成 → 適用 → ペア作成 → A/B → 集計をまとめて回せます。

```bash
python3 evals/ab/pipeline.py run --config evals/ab/pipeline.example.json
```

Windows では `evals\ab\run.bat` をダブルクリックしても同じです。A/B 画面で「終了して集計」を押すと、集計とモデル別の傾向が表示され、`evals/ab/reports/` に Markdown で残ります。

`pipeline.example.json` の `models`、`cases`、`generate_command`、`apply_command` を自分の環境に合わせて変えてください。生成コマンドでは `{model}` `{prompt}` `{genre}` `{length}` `{id}` を使えます。適用コマンドは `{input}` を書くと本文を引数に埋め込み、書かなければ本文を標準入力で渡します。本文だけを返すプロンプトにしてください。

生成・適用を自分で済ませている場合は `--no-generate --no-apply`、A/B を開かず集計だけする場合は `--no-test` を付けます。

## 使い方

```bash
python3 evals/ab/ab_test.py --pairs evals/ab/pairs.example.json
```

表示された `http://127.0.0.1:8765/` を開きます。`--open` を付けるとブラウザも開きます。`--port` でポートを変えられます。

- 左を選ぶ: `1`、右を選ぶ: `2`、引き分け: `3`
- 理由を書いて「記録して次へ」
- 「スキップ」は記録せずに次へ
- 記録すると、左右が元の A/B のどちらだったか表示されます
- A と B で違う文字は色付きで表示されます。「差分を色付け」で切り替えられます
- 左の `問01`… は回答状況です。押すとそのペアに戻れます
- 理由は「選んだ側がよい理由」と「選ばなかった側がダメな理由」の2つを書けます
- タグは固定の候補に加えて、自由入力で追加できます

## ペアの作り方

`pairs.example.json` と同じ形で JSON を書きます。`a` / `b` に本文を直接書くか、`a_file` / `b_file` に JSON からの相対パスを書きます。

```json
{
  "pairs": [
    {"id": "my-01", "genre": "ブログ", "a_file": "before.md", "b_file": "after.md"},
    {"id": "my-02", "genre": "小説", "a": "本文A", "b": "本文B"}
  ]
}
```

## 生成した文章からペアを作る

OpenCode などでモデル・ジャンル・長さを変えた文章を作り、生の出力と kusami-nuki を適用した出力を次の形で置きます。

```text
evals/corpus/generated/<model>/<genre>/<case>/before.md
evals/corpus/generated/<model>/<genre>/<case>/after.md
```

`a.md` / `b.md` でもかまいません。`meta.json` に `{"genre": "ブログ"}` を置くと、ジャンルを明示できます。ペアの一覧は次のコマンドで作ります。

```bash
python3 evals/ab/make_pairs.py --root evals/corpus/generated --out evals/ab/pairs.generated.json
python3 evals/ab/ab_test.py --pairs evals/ab/pairs.generated.json
```

## モデル別の傾向

`model_stats.py` は、生成フォルダの生の出力（`before.md` / `a.md`）に `kusami_detect.py` をかけ、モデル別・ジャンル別の平均と候補の回数を集計します。モデル名は `meta.json` の `model` を使い、なければパスの先頭のフォルダ名を使います。`--results` を渡すと、A/B の勝ち数もモデル別に並べます。

```bash
python3 evals/ab/model_stats.py --root evals/corpus/generated --results evals/ab/results
```

数値は候補の平均で、点数や合否ではありません。モデルごとの日本語や構成の傾向を読むための材料です。

## 結果

`evals/ab/results/<session>.jsonl` に1票1行で残ります。`session` はブラウザの localStorage に保存される ID です。主な項目は次のとおりです。

- `pair_id`、`genre`: ペアの識別子とジャンル
- `position`: 選んだ位置（`left` / `right` / `tie`）
- `label`: 選んだ位置が元の A/B のどちらか（`a` / `b` / `tie`）
- `reason`: 理由の自由記述
- `tags`: 付けたタグ
- `elapsed_ms`: 判断にかかった時間

集計は次のコマンドで行います。

```bash
python3 evals/ab/summarize.py evals/ab/results/
python3 evals/ab/summarize.py evals/ab/results/xxxx.jsonl --json
```

集計は A/B の勝ち数、左右の選ばれ方（位置の偏り）、ジャンル別、タグの回数を出すだけです。点数や合否は出しません。結果を読んで、どの型を許容するか、どの基準を重視するかを決めてください。

## 設計の意図

- 左右はセッションごとにランダムに入れ替えます。同じペアでも別のセッションでは左右が逆になります。
- 判断が終わるまで、どちらが A/B かを見せません。記録後に開示します。
- 理由とタグを残せるようにして、勝ち負けの理由を後から読めるようにしています。
- 位置の偏りを集計に出すのは、左右の見た目や長さの差が判断に影響していないかを見るためです。
- 勝率は件数と一緒に見ます。件数が少ないときは、信頼区間と追試を検討してください。評価者を複数にする場合は、一致度も見ます。
- 点数を出さないのは、点数を上げること自体が目的になると、別の不自然さを生むためです。

## 集計の読み方

- `summarize.py` は A/B と左右の勝率に Wilson の95%信頼区間を付けます。件数が少ないと区間が広くなります。
- 例として、4件で3勝なら勝率は75%ですが、95%信頼区間は約30〜95%です。点推定だけで優劣を決めないでください。
- 位置の偏りが大きいときは、左右の見た目や長さ、順序の影響を疑います。
- ペアが多いときは、一部のペアだけを選んで結論を出さないでください。多重比較になります。
- 評価者が複数いる場合は、Cohen's kappa や Krippendorff's alpha で一致度を見ます。
- 理論的な背景は [docs/research.md](../../docs/research.md) にあります。

`evals/corpus/` の境界コーパスと組み合わせると、日常語やセリフを誤って候補にしないかを、人の読み比べでも確かめられます。
