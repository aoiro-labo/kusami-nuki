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
- サンプルサイズ：評価の前に、何件集めれば判断できるかを決める。件数が少ないと信頼区間が広くなる
- 不確実性：勝率には信頼区間を付ける。件数が少ないときは、点推定だけで決めない
- 効果量：勝率の差だけでなく、ペアごとの差の大きさも見る
- 多重比較：ペアや指標を増やすと、偶然の勝ちが出やすい。主要な比較は事前に決める
- 事前登録：測る前に条件と指標を決める。結果を見てから都合のよい指標を選ばない
- 信頼性：複数の評価者で、一致度（Cohen's kappa、Krippendorff's alpha）を見る
- 判定役の検証：LLM を判定役にする場合は、人間の評価の一部と照合して妥当性を見る
- 構成概念妥当性：測っているものが「読みやすさ」なのか「好み」なのか「AIらしさ」なのかを分ける
- 生態学的妥当性：実験用の短文と、実際の記事・報告書では条件が違う
- Goodhart の法則：候補数を下げること自体を目的にすると、別の不自然さが増える
- 失敗の記録：誤検出と見逃しを残す。成功例だけを集めると、検出器の弱点が見えなくなる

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

## 参考資料

引用した研究や記事が、このスキルの効果を保証するものではありません。指標の背景を読むための材料です。実務記事と先行スキルの一部は [CREDITS.md](../CREDITS.md) にもまとめています。

### 語用論・談話

- Grice, H. P. (1975). Logic and conversation. In P. Cole & J. L. Morgan (Eds.), Syntax and Semantics 3: Speech Acts (pp. 41–58). Academic Press.
- Sperber, D., & Wilson, D. (1995). Relevance: Communication and Cognition (2nd ed.). Blackwell.
- Clark, H. H., & Brennan, S. E. (1991). Grounding in communication. In L. B. Resnick et al. (Eds.), Perspectives on Socially Shared Cognition (pp. 127–149). APA.

### 処理流暢性・心理言語学

- Reber, R., Schwarz, N., & Winkielman, P. (2004). Processing fluency and aesthetic pleasure. Personality and Social Psychology Review, 8(4), 364–382.
- Hale, J. (2001). A probabilistic Earley parser as a psycholinguistic model. NAACL.
- Levy, R. (2008). Expectation-based syntactic comprehension. Cognition, 106(3), 1126–1177.

### ジャンル・レジスター

- Biber, D. (1988). Variation across Speech and Writing. Cambridge University Press.
- Swales, J. M. (1990). Genre Analysis. Cambridge University Press.

### 日本語処理・テキスト平易化

- Yamashita et al., Evaluation of Document-Level Text Simplification in Japanese, LREC 2026. https://aclanthology.org/2026.lrec-1.85/
- Jeong, Park & Yu, Right at My Level: A Unified Multilingual Framework for Proficiency-Aware Text Simplification, ACL 2026. https://aclanthology.org/2026.acl-long.1086/
- Ide et al., Towards Automated Lexicography: Generating and Evaluating Definitions for Learner's Dictionaries, 2026. https://arxiv.org/abs/2601.01842
- Nohejl et al., A Japanese Dataset and Efficient Multilingual LLM-Based Methods for Lexical Simplification and Lexical Complexity Prediction, 自然言語処理 32巻4号. https://www.jstage.jst.go.jp/article/jnlp/32/4/32_1129/_article
- 八木ほか, 多文化共生を目指した『やさしい日本語』における大規模言語モデルのプロンプトデザインの検証, 人間中心設計 22巻1号. https://www.jstage.jst.go.jp/article/hcd/22/1/22_9/_article/-char/ja
- Chen, Yue & Davidge, Comparing generative AI with native speakers in terms of request expressions in Japanese, Discover Education 2025. https://link.springer.com/article/10.1007/s44217-025-00920-w
- Zaitsu et al., Stylometry can reveal artificial intelligence authorship, but humans struggle, PLOS One 2025. https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0335369
- 三浦・久保山, 生成AIは文体を均質化するのか？, 人工知能学会 2026. https://www.jstage.jst.go.jp/article/pjsai/JSAI2026/0/JSAI2026_5YinA18/_article/-char/ja/
- 林・相澤, LLMによる日本語生成におけるモデル固有表現パターンの分析, 言語処理学会 2026. https://www.anlp.jp/proceedings/annual_meeting/2026/pdf_dir/B9-17.pdf
- 李・長谷部, ChatGPTによる日本語ニュースの平易化 生成AIと『やさしい日本語』, 計量国語学 34巻8号. https://www.jstage.jst.go.jp/article/mathling/34/8/34_563/_article/-char/ja
- ACL 2025 書式バイアス研究. https://aclanthology.org/2025.acl-long.1308/
- COLING 2025 語彙偏り研究. https://arxiv.org/abs/2412.11385
- Miklian et al. 2026. https://arxiv.org/abs/2606.12073
- 蔡盛植, 日本語動詞連用形への構文論的アプローチ, 日本研究 第21集, 2014.

### 評価方法・LLM評価

- Bradley, R. A., & Terry, M. E. (1952). Rank analysis of incomplete block designs. Biometrika, 39(3/4), 324–345.
- Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37–46.
- Krippendorff, K. (2004). Content Analysis (2nd ed.). Sage.
- Zheng, L., et al. (2023). Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS.
- Wang, P., et al. (2023). Large Language Models are not Fair Evaluators. arXiv:2305.17926.
- Saito, K., et al. (2023). Verbosity Bias in Preference Labeling by Large Language Models. arXiv:2310.10076.
- Panickssery, A., Bowman, S. R., & Feng, S. (2024). LLM Evaluators Recognize and Favor Their Own Generations. arXiv:2404.13076.
- Strathern, M. (1997). "Improving ratings": audit in the British University system. European Review, 5(3), 305–321.
- Measuring AI "Slop" in Text (2025). arXiv:2509.19163.

### AI文章の観察・実務記事

- nasuvitz, AI臭い文章とは何なのか. https://speakerdeck.com/nasuvitz/ai-kusai-bunshou-toha-nanina-no-ka
- 逆瀬川, 生成AI以前と以後でエンジニアの文章はどう変わったのか. https://nyosegawa.com/posts/qiita-writing-before-after-ai/
- まつにぃ, Gemini 3.8 Flashこそ日本語執筆の救世主だった. https://x.com/yugen_matuni/status/2095293937686900995
- ktrmnm, AI語に親しむ / AI語を受容する. https://ktrmnm.jp/blog/2026-08-29-what-is-ai-ism-jp/ / https://ktrmnm.jp/blog/2026-08-29-accept-ai-ism/
- laiso, AIの作文はなぜつまらないのか？ / なぜAI臭さを消したいのか？. https://sizu.me/laiso/posts/c1h12v4v0zr5 / https://sizu.me/laiso/posts/mcerekex7091

### 先行スキル・ツール

- nanaism/yomiyasu. https://github.com/nanaism/yomiyasu
- AnIT012/nihongo. https://github.com/AnIT012/nihongo
- coji/natural-japanese. https://github.com/coji/natural-japanese
- iKora128/stop-ai-slop-jp. https://github.com/iKora128/stop-ai-slop-jp
- japanese-tech-writing. https://gist.github.com/k16shikano/fd287c3133457c4fd8f5601d34aa817d
- cognitive-rhythm-writing. https://gist.github.com/k16shikano/eb2929f13ed19c97188393d297be8432
- blader/humanizer. https://github.com/blader/humanizer

### 書籍

- 千早耿一郎『悪文の構造 機能的な文章とは』筑摩書房. https://www.chikumashobo.co.jp/product/9784480512635/

### 検証・解説

- 「AIっぽい文章を直すスキル」に、うちの日記を通したら、ほとんど直されなかった. https://note.com/discovery_lab/n/nff4ed74de854
- 流行りの「AI日本語推敲スキル」を使う前にやっておきたいこと. https://note.com/nice_loris4267/n/n71e1f0de1474

