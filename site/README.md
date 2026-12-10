# オンライン A/B

保存済みの AI 生成文を、Cloudflare Workers 上で左右ランダム・ブラインドに読み比べるためのページです。生成はしません。ペアは `../evals/ab/pairs.example.json` から `build_pairs.py` で `src/pairs.ts` に埋め込みます。

デモ: <https://aoiro-labo.com/kusami-ab/>

## 構成

- `src/index.ts`: ページ、`/api/pairs`、`/api/vote`、`/api/summary`
- `src/pairs.ts`: 埋め込んだペアと差分の範囲（`build_pairs.py` の生成物）
- `schema.sql`: D1 のテーブル
- `cloudflare.config.ts`: Worker、D1、Turnstile、秘密値の設定
- `build_pairs.py`: ペアの再生成

## デプロイ

```bash
cd site
npm install
python build_pairs.py

# D1 を作る（cf deploy の自動 provision に任せる場合は飛ばせる）
cf d1 create kusami-ab

# schema.sql を流す。DATABASE_ID は cf d1 create の出力
cf d1 raw "$DATABASE_ID" --sql "$(cat schema.sql)"
```

Turnstile を使う場合は、ウィジェットを作って site key と secret を控えます。

```bash
cf turnstile widgets create --name kusami-ab --domains <公開するホスト> --widget-mode managed
```

`cloudflare.config.ts` の `TURNSTILE_SITE_KEY` に site key を入れます。secret は `.dev.vars` に置きます。

```dotenv
SESSION_SECRET=長いランダム文字列
ADMIN_TOKEN=集計用の長いランダム文字列
TURNSTILE_SECRET=Turnstile の secret
```

```bash
cf deploy --secrets-file .dev.vars
```

`cf deploy` は `bindings.d1({ name: "kusami-ab" })` から D1 を自動で用意できます。既存の D1 を使う場合は `cloudflare.config.ts` の `bindings.d1` に `id` を足してください。

### 既存ドメインの下に出す

`cloudflare.config.ts` の `worker.triggers` に route を置くと、既存ドメインの下で動きます。このリポジトリでは `aoiro-labo.com/kusami-ab/` に置いています。

```ts
triggers: [
  triggers.fetch({ pattern: "aoiro-labo.com/kusami-ab*", zone: "aoiro-labo.com" }),
],
```

Worker は `/kusami-ab` を `/kusami-ab/` にリダイレクトし、`/kusami-ab/` 配下を `/` として扱います。Turnstile の `--domains` には `aoiro-labo.com` を入れてください。

`workers.dev` も使う場合は `worker` に `workersDev: true` を足します。既定では route だけのデプロイになり、`workers.dev` は無効です。

サブドメインに出す場合は `worker.domains` を使います。

```ts
domains: ["ab.example.com"],
```

## スパム対策

- Turnstile: `TURNSTILE_SECRET` が設定されていれば、`/api/vote` で必ず検証します。未設定のプレビューでは検証を飛ばします。
- レート制限: IP のハッシュごとに 1 分 30 票まで。超えたら 429。
- 1 セッション 1 ペア 1 票: `session_hash` と `pair_id` の一意索引で重複を防ぎます。
- Origin 確認: `ALLOWED_ORIGIN` か同じオリジン以外からの POST を拒否します。
- IP は生のまま保存せず、`SESSION_SECRET` をつけて SHA-256 にしたハッシュだけを保存します。
- 本文は 8 KB、理由は 500 文字、タグは 8 個まで。

## 集計

`ADMIN_TOKEN` を持つ人だけが集計できます。

```bash
curl -H "Authorization: Bearer $ADMIN_TOKEN" https://<ホスト>/api/summary
```

返るのは、全体の A/B/引き分け、位置の偏り、ペア別、タグの回数です。点数や合否は出しません。

## ローカル

```bash
cf dev
```

D1 のローカル状態は `.cloudflare/state` に置かれます。schema をローカルへ流すときは `cf d1 raw <id> --local --sql "..."` を使います。

## ペアの更新

`../evals/ab/pairs.example.json` を変えたら、次を実行して `src/pairs.ts` を作り直します。

```bash
python build_pairs.py
```

生成済みの文章からペアを作る場合は、リポジトリ直下で `python evals/ab/make_pairs.py` を使い、その JSON を `build_pairs.py` の `MANIFEST` に向けます。
