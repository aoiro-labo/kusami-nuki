import { bindings, defineConfig, triggers } from "cf/config";
import * as entrypoint from "./src/index.ts" with { type: "cf-worker" };

export default defineConfig({
	worker: {
		name: "kusami-ab",
		compatibilityDate: "2026-12-07",
		entrypoint,
		env: {
			DB: bindings.d1({ name: "kusami-ab", dev: { remote: false } }),
			AI: bindings.ai({ dev: { remote: false } }),
			TURNSTILE_SITE_KEY: bindings.text("0x4AAAAAAGo1-5FoQzgvnAax"),
			TURNSTILE_SECRET: bindings.secret(),
			SESSION_SECRET: bindings.secret(),
			ADMIN_TOKEN: bindings.secret(),
			ALLOWED_ORIGIN: bindings.text(""),
			GITHUB_REPO: bindings.text("aoiro-labo/kusami-nuki"),
			GITHUB_WORKFLOW: bindings.text("generate-pairs.yml"),
			GITHUB_TOKEN: bindings.secret(),
		},
		triggers: [
			triggers.fetch({ pattern: "aoiro-labo.com/kusami-ab*", zone: "aoiro-labo.com" }),
		],
	},
});
