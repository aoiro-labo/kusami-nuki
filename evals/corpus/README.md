# 境界コーパス

自然な日本語で書いた短い文書を置いています。検出スクリプトが、日常語・慣用句・セリフ・引用を誤って候補にしないかを確かめるための基準です。yomiyasu の境界値テストの考え方を参考にしています。

- `natural_dialogue.md`: 地の文に埋め込んだセリフ。「」を「地の文の鉤括弧」として拾わないこと。
- `natural_parentheses.md`: 括弧の内側の読点。「短い主題の読点」として拾わないこと。
- `natural_idioms.md`: 日常語と慣用句。語彙の一致だけで候補にしないこと。
- `natural_quotes.md`: 用語の引用。こちらは「地の文の鉤括弧」の候補になるのが正しい。

`python3 evals/test_regressions.py` の `BoundaryCorpusTest` が、この4本を検査します。
