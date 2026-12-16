# 開発の進め方

変更は再現ケースと回帰テストから始める。候補数は合否に使わない。SKILL.mdとドキュメントも同じ検査にかける。

## 変更の順

1. 誤検出・漏れを、`evals/corpus/` に1本文足して再現する
2. `evals/test_regressions.py` に失敗するテストを書く
3. `skills/kusami-nuki/scripts/` を直す
4. `python evals/test_regressions.py` と `python evals/run_evals.py` を通す
5. 変更したドキュメントを `python evals/check_docs.py` で点検する。yomiyasuが見つかれば自動でクロスチェックし、yomiyasuだけが拾った箇所は検出漏れか引用内の言及かを切り分ける。`--strict` は対応する検出がない場合と、同じ行の指摘が候補になっていない場合に失敗する。yomiyasuの場所は `--yomiyasu` か環境変数 `YOMIYASU_LINT` で指定でき、pre-commitは `--require-yomiyasu` 付きで走る
6. 候補が増えた分を読み、言及か使用かを見分ける。使用なら直し、言及として残すなら `--update-baseline` で基準を更新する。検出漏れなら検出を足して回帰テストを書く
7. kusami-nuki と yomiyasu の両方で本文を読み直し、余計な裏事情と蛇足を落とす
8. コミットする

## 検査スクリプトとコーパス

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

A/Bは左右ランダムとブラインドで行い、理由とタグを残して `summarize.py` で集計する。どの型を許容するかは結果と本文を読んで決める。

生成から集計までは `pipeline.py` でまとめて回せる。

```bash
python3 evals/ab/pipeline.py run --config evals/ab/pipeline.example.json
```

モデル別の候補の集計は `model_stats.py` で行う。

```bash
python3 evals/ab/model_stats.py --root evals/corpus/generated --results evals/ab/results
```

## 参考

- yomiyasu: https://github.com/nanaism/yomiyasu
- 開発の背景: https://zenn.dev/algoartis/articles/0b1c731881b25c
