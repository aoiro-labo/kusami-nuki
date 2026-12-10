import { exports } from "cloudflare:workers";
import { expect, it } from "vite-plus/test";

it("returns health", async () => {
	const response = await exports.default.fetch("https://example.com/health");
	expect(response.status).toBe(200);
	const data = (await response.json()) as { ok: boolean };
	expect(data.ok).toBe(true);
});

it("serves the A/B page", async () => {
	const response = await exports.default.fetch("https://example.com/");
	expect(response.status).toBe(200);
	expect(await response.text()).toContain("文章の A/B 比較");
});
