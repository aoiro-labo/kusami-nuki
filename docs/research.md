# 学術的な背景

このスキルが「気持ち悪さ」と呼んでいるものを、どのような研究の枠組みで捉えているかをまとめます。判定を学術的に証明するものではなく、指標を読むときの足場です。

## 何を測ろうとしているか

「気持ち悪さ」は単一の構成概念ではありません。少なくとも、次の4つが混ざっています。

- 語用論的な違和感：言う必要の薄い前置き、自明なことの説明、相手が既に知っていることの繰り返し
- 処理の負荷：係り受けが遠い、読点の位置、文長の均質化、予測しやすすぎるリズム
- ジャンル期待からのずれ：ブログ、報告、告知、小説で、同じ型の意味が変わる
- 擬態の破綻：人間の口語や感情をまねた文章が、要所で人間ならしない選択をする

この4つは、同じ「気持ち悪さ」でも原因が違います。スキルは、これらを一つのスコアにせず、候補として分けて出します。

## 語用論

Grice の協調の原理は、会話が「必要な情報を、必要なだけ、適切な順序で」提供されるという前提に立ちます。文章でも、読み手が既に知っていることや、文脈から補えることを省く前提があります。この前提が崩れると、言う必然性の薄い文が残ります。

Sperber & Wilson の関連性理論は、読み手が「最小の処理で最大の効果」を期待するという考え方です。Clark & Brennan の grounding は、相手との共通基盤を確認しながら理解を進める過程を扱います。前置きや言い換えの着地が過剰に感じられるのは、共通基盤の更新に対して、支払う処理に見合う情報が増えていないときです。

## 処理流暢性

Reber, Schwarz, Winkielman は、処理の流暢さが「読みやすい」「美しい」「真実らしい」といった判断に影響することを整理しています。流暢さは、文の長さ、係り受けの距離、読点の位置、予測のしやすさで変わります。

Hale の surprisal と Levy の expectation-based の考え方は、読み手が次の語を予測しながら読むというモデルです。予測が当たりすぎると、処理は軽くなりますが、リズムが均質になり、機械的な印象が出ます。逆に予測から外れすぎると、処理の負荷が上がります。スキルが文長CVや隣接文長差、文末の連続を見るのは、この予測のリズムを粗く測るためです。

## ジャンルとレジスター

Biber のレジスター研究は、同じ言語でも、話し言葉と書き言葉、ジャンルによって語彙・統語・談話の型が異なることを示しています。Swales のジャンル分析は、コミュニティが共有する目的と構造に注目します。

「気持ち悪さ」の基準は、ジャンルで変わります。報告書では硬い言い回しが自然で、ブログでは不自然になることがあります。スキルが対象の種類と読み手を先に決めるのは、この期待の違いを扱うためです。

## 評価の設計

- ペア比較：絶対評価より、A/B のどちらが読みやすいかの方が、判断が安定しやすい
- 左右ランダム化：位置バイアスを避ける
- ブラインド：版名を伏せる
- 信頼性：複数の評価者で、一致度（Cohen's kappa、Krippendorff's alpha）を見る
- 不確実性：勝率には信頼区間を付ける。件数が少ないときは、点推定だけで決めない
- 構成概念妥当性：測っているものが「読みやすさ」なのか「好み」なのか「AIらしさ」なのかを分ける
- 生態学的妥当性：実験用の短文と、実際の記事・報告書では条件が違う
- Goodhart の法則：候補数を下げること自体を目的にすると、別の不自然さが増える

## LLM を評価者にするときの注意

LLM を判定役にする場合は、次のバイアスを前提にします。

- 位置バイアス（Wang et al.）
- 冗長性バイアス（Saito et al.）
- 自己選好（Panickssery et al.）
- 判定の不安定さ（Zheng et al.）

LLM の判定は、人間の評価の代わりではなく、補助として使います。判定役と生成役は分け、条件を伏せ、可能なら複数モデルで再現を見ます。

## 検出器の位置づけ

lint と detect は、決まった形を拾う特徴抽出器です。意味が保たれたか、読みやすいか、事実が正しいかは判定しません。候補は、人間の読み直しと A/B の材料にするためのものです。候補カテゴリ数は疑いの強さの目安で、合否ではありません。

## 限界

- 「気持ち悪さ」は単一の構成概念ではない
- 指標の閾値は、実測と作者の感覚から置いた目安で、事前登録されたものではない
- 日本語の文章を対象にしたもので、他言語にはそのまま当てはまらない
- コーパスの規模とジャンルの偏りで、既視感率は変わる
- 人間の評価はまだまとまった形で取れていない

## 参考文献

- Grice, H. P. (1975). Logic and conversation. In P. Cole & J. L. Morgan (Eds.), Syntax and Semantics 3: Speech Acts (pp. 41–58). Academic Press.
- Sperber, D., & Wilson, D. (1995). Relevance: Communication and Cognition (2nd ed.). Blackwell.
- Clark, H. H., & Brennan, S. E. (1991). Grounding in communication. In L. B. Resnick et al. (Eds.), Perspectives on Socially Shared Cognition (pp. 127–149). APA.
- Reber, R., Schwarz, N., & Winkielman, P. (2004). Processing fluency and aesthetic pleasure. Personality and Social Psychology Review, 8(4), 364–382.
- Hale, J. (2001). A probabilistic Earley parser as a psycholinguistic model. NAACL.
- Levy, R. (2008). Expectation-based syntactic comprehension. Cognition, 106(3), 1126–1177.
- Biber, D. (1988). Variation across Speech and Writing. Cambridge University Press.
- Swales, J. M. (1990). Genre Analysis. Cambridge University Press.
- Bradley, R. A., & Terry, M. E. (1952). Rank analysis of incomplete block designs. Biometrika, 39(3/4), 324–345.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37–46.
- Krippendorff, K. (2004). Content Analysis (2nd ed.). Sage.
- Zheng, L., et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS.
- Wang, P., et al. (2023). Large Language Models are not Fair Evaluators. arXiv:2305.17926.
- Saito, K., et al. (2023). Verbosity Bias in Preference Labeling by Large Language Models. arXiv:2310.10076.
- Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM Evaluators Recognize and Favor Their Own Generations. arXiv:2404.13076.
- Strathern, M. (1997). "Improving ratings": audit in the British University system. European Review, 5(3), 305–321.
- Measuring AI "Slop" in Text (2025). arXiv:2509.19163.
