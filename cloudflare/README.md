# Independent automatic market refresh timer

This Worker is an independent scheduler. Every 10 minutes Cloudflare calls the
existing GitHub Actions watchdog workflow. The watchdog checks the deployed
`scanner-data.json` timestamp and starts the existing market collection
workflow only when the published data is stale. The three Python data-engine
programs remain unchanged.

## One-time Cloudflare setup

1. Open the Cloudflare dashboard and go to **Workers & Pages**.
2. Create a Worker named `crypto-scanner-market-refresh`.
3. Paste the contents of `market-refresh-worker.js` into its editor and deploy.
4. Open the Worker's **Settings → Variables and Secrets**.
5. Add a secret named `GITHUB_TOKEN`. Use a GitHub fine-grained personal access
   token restricted to this repository, with **Actions: Read and write**.
   Repository metadata read access is also required by GitHub.
6. Add a plain-text variable named `GITHUB_REPOSITORY` with value
   `aleksej1r1-stack/crypto-market-scanner`.
7. Open **Settings → Triggers → Cron Triggers** and add:
   `*/10 * * * *` (every 10 minutes).

The Worker has no public action endpoint; HTTP requests return 404. The GitHub
token is stored only as a Cloudflare secret and is never placed in the website
or repository source code.

## Validation

After enabling the Cron Trigger, inspect **Workers & Pages → crypto-scanner-market-refresh → Logs**.
GitHub Actions should show `Market refresh watchdog` runs with event
`workflow_dispatch` at roughly 10-minute intervals. When the deployed snapshot
is older than 20 minutes, the watchdog should dispatch
`Market overview and Pages deploy`. Confirm that the deployed
`scanner-data.json` `generatedAt` timestamp advances.

Cloudflare Cron Triggers are approximate, not second-precise. This is a
fallback scheduler, not a guarantee against outages at Cloudflare, GitHub,
or upstream market-data providers.
