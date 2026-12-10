# 境界コーパス

自然な日本語で書いた短い文書を置いています。検出スクリプトが日常語・慣用句・セリフ・引用を誤って候補にしないかを確かめるための基準です。yomiyasu の境界値テストの考え方を参考にしています。

- `natural_dialogue.md`: 地の文に埋め込んだセリフです。「」を「地の文の鉤括弧」として拾わないことを確かめます。
- `natural_parentheses.md`: 括弧の内側の読点です。「短い主題の読点」として拾わないことを確かめます。
- `natural_idioms.md`: 日常語と慣用句です。語彙の一致だけで候補にしないことを確かめます。
- `natural_quotes.md`: 用語の引用です。こちらは「地の文の鉤括弧」の候補になるのが正しいです。
- `natural_numbers.md`: 数値・期限・条件です。候補にならないことを確かめます。

`python3 evals/test_regressions.py` の `BoundaryCorpusTest` がこの5本を検査します。raw corpus の偏りと候補密度は `python3 evals/corpus/stats.py` で出します。
