# 開発の進め方

このリポジトリの開発は yomiyasu（nanaism/yomiyasu）の進め方を参考にしている。意味を変えないことを最優先にし、決まった形はスクリプトで検査する。点数は合格点にせず、境界値のコーパスで誤検出を測る。指示文（SKILL.md）とドキュメント自身も同じ検査にかける。

## 変更の順

1. 誤検出・漏れを、`evals/corpus/` に1本文足して再現する
2. `evals/test_regressions.py` に失敗するテストを書く
3. `skills/kusami-nuki/scripts/` を直す
4. `python evals/test_regressions.py` と `python evals/run_evals.py` を通す
5. 変更したドキュメントを `python evals/check_docs.py` で点検する
6. 候補が増えた分を読み、言及か使用かを見分ける。使用なら直し、言及として残すなら `--update-baseline` で基準を更新する
7. kusami-nuki と yomiyasu の両方で本文を読み直し、余計な裏事情と蛇足を落とす
8. コミットする

## コミット前の校閲

コミットの前に、必ず次の3つを行う。

- kusami-nuki の lint と detect を、変更したドキュメントにかける
- yomiyasu の lint を同じドキュメントにかけ、指摘を読む
- 両方の指摘を照らし合わせ、yomiyasu だけが拾った箇所は kusami-nuki 側の検出漏れか、引用内の言及かを切り分ける

`evals/check_docs.py` は、yomiyasu が見つかれば自動でクロスチェックする。yomiyasu の規則に対応する kusami-nuki の検出がない場合と、同じ行の指摘が kusami-nuki 側で候補になっていない場合は、`--strict` で失敗する。yomiyasu の場所は `--yomiyasu` か環境変数 `YOMIYASU_LINT` で指定できる。pre-commit は `--require-yomiyasu` 付きで走るため、yomiyasu が見つからない場合はコミット前に止まる。

検出漏れなら、`kusami_lint.py` か `kusami_detect.py` に検出を足し、回帰テストを書く。引用内の言及なら、候補にしない理由を残す。どちらの場合も本文を直す前に判断を記録する。

## 検査の層

- `kusami_lint.py`: 行番号つきの候補
- `kusami_detect.py`: 全文の数値と候補カテゴリ
- `kusami_diff.py`: 校閲前後の差分
- `kusami_check.py`: 数値・固有名詞・禁止語の照合
- `evals/run_evals.py`: 仕込みケースの Before/After
- `evals/test_regressions.py`: 誤検出・環境依存の回帰テスト
- `evals/corpus/`: 境界値コーパス
- `evals/ab/`: 人の A/B 読み比べ
- `evals/check_docs.py`: ドキュメント自身の自己校閲と yomiyasu との照合

## 多モデル・多ジャンルの生成と A/B

OpenCode などで、モデル・ジャンル・長さを変えた文章を作る。生の出力と、kusami-nuki を適用した出力を同じフォルダに置く。

```text
evals/corpus/generated/<model>/<genre>/<case>/before.md
evals/corpus/generated/<model>/<genre>/<case>/after.md
```

`evals/corpus/generated/` はコミットしない。ペアの一覧は次のコマンドで作る。

```bash
python3 evals/ab/make_pairs.py --root evals/corpus/generated --out evals/ab/pairs.generated.json
python3 evals/ab/ab_test.py --pairs evals/ab/pairs.generated.json
```

A/B は左右ランダムとブラインドで行い、理由とタグを残す。集計は `summarize.py`。点数は出さない。どの型を許容するかは結果と本文を読んで決める。

生成から集計までをまとめて回す場合は `pipeline.py` を使う。判断だけを人が行う。

```bash
python3 evals/ab/pipeline.py run --config evals/ab/pipeline.example.json
```

モデル別の日本語や構成の傾向は `model_stats.py` で生の出力の候補を集計する。

```bash
python3 evals/ab/model_stats.py --root evals/corpus/generated --results evals/ab/results
```

## 点数を目的にしない

候補数は合否ではない。点数を下げること自体を目的にすると、かえって不自然な短文や別の型が増える。候補は本文を読み直すための入口として扱う。

## 参考

- yomiyasu: https://github.com/nanaism/yomiyasu
- 開発の背景: https://zenn.dev/algoartis/articles/0b1c731881b25c
