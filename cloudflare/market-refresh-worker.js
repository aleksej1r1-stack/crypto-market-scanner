/**
 * Independent timer for Crypto Scanner Pro.
 * Cloudflare Cron triggers the existing GitHub watchdog workflow.
 * The watchdog checks the deployed generatedAt timestamp and dispatches
 * ai_market.yml only when the published snapshot is stale.
 */
const API = "https://api.github.com";

export default {
  async scheduled(_controller, env, ctx) {
    ctx.waitUntil(triggerWatchdog(env));
  },

  async fetch() {
    return new Response("Not found", { status: 404 });
  },
};

async function triggerWatchdog(env) {
  const repository = env.GITHUB_REPOSITORY || "aleksej1r1-stack/crypto-market-scanner";
  const token = env.GITHUB_TOKEN;

  if (!token) {
    throw new Error("Missing GITHUB_TOKEN Worker secret");
  }

  const url = `${API}/repos/${repository}/actions/workflows/market_refresh_watchdog.yml/dispatches`;
  const response = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "Content-Type": "application/json",
      "User-Agent": "CryptoScanner-ExternalWatchdog/1.0",
    },
    body: JSON.stringify({ ref: "main" }),
  });

  if (response.status !== 204) {
    const details = await response.text();
    throw new Error(`GitHub watchdog dispatch failed (${response.status}): ${details.slice(0, 500)}`);
  }

  console.log(`Triggered market watchdog for ${repository}`);
}
