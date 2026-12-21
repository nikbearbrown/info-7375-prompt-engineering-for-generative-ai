# Public, mock-only demo on Render

**Status (2026-12-20, final):**
- **Live:** https://productlens-ai-demo.onrender.com/, deployed by Aditya from his own Render account and redeployed by him at **647b9b2**. The live page files match that commit byte for byte.
- **Checked:** Claude Code checked the site before and after the redeploy ([results](evidence/web-interface-2026-12-20.md#deployed-site-checks-2026-12-20)).
- **Frozen:** development of the web interface stopped at this point, at Aditya's instruction ("No more feature additions tonight").
- **Auto-deploy is off,** so no later commit reaches the site unless Aditya clicks **Manual Deploy**.

## What is public
- **The landing page and workspace**, in `--public` mode:
  - mock model only: live execution cannot be turned on, and `--public --allow-live` is refused;
  - visitors' runs are not listed;
  - at most 300 stored runs, and 10 new runs per visitor address per 10 minutes.
- **Nothing secret:** no API key, no Claude Code login, no `runs/` or `out/` from this machine (both are git-ignored), and no evaluation runs. The server copies only what is in the GitHub repository.
- **What visitors type:** the names and reasons they enter at the gates are visible to anyone with that run's link. The page tells them not to enter personal information.

## Host: Render, free web service
Configured in [`render.yaml`](render.yaml), a Render Blueprint:
- `runtime: python` and `plan: free`;
- no build step (standard library only); start command `python3 -m productlens_web --public`, which binds 0.0.0.0 on `$PORT` (default 10000);
- health check `/api/config`;
- `autoDeployTrigger: 'off'`, so pushes do not redeploy it;
- Python 3.13.5.

From Render's documentation (read by a Claude subagent on 2026-12-20):
- A free web service **spins down after 15 minutes without traffic**. The next visit takes **about a minute** to wake it.
- The filesystem is ephemeral, so every run is lost on restart, redeploy or spin-down. That suits a demo.
- 750 free instance hours per month.

**Visitor address for the rate limit.** Render's documentation does not describe `X-Forwarded-For`.
- **On 27ebb28,** a client could set its last entry freely, so the per-visitor limit did not hold.
- **On 647b9b2,** the server reads Cloudflare's `CF-Connecting-IP` first. Checked through the public endpoint:
  - Cloudflare rejects any request in which the client sends its own `CF-Connecting-IP` (HTTP 403, "error code: 1000");
  - requests that fake `True-Client-IP` and `X-Forwarded-For` with a different value each time were still limited at the 11th run from one address (HTTP 429).

## Steps (Aditya)
1. Sign in at https://render.com with your GitHub account. You type your own credentials and approve access to the `ProductLensAI` repository.
2. In the Render Dashboard, choose **New → Blueprint**.
3. Click **Connect** next to `AdityaHasija37/ProductLensAI`.
4. Name the Blueprint, keep branch `main`, review the one service it lists (`productlens-ai-demo`, free), and click **Deploy Blueprint**.
5. Wait for the deploy to show **Live**. Then copy the URL (`https://productlens-ai-demo….onrender.com`) and send it to Claude Code.

## After it went live (Claude Code)
- Check the page and API: a mock run through both gates; live refused; no runs listed.
- Add the URL to the README with "mock only, may take a minute to wake".

## Hosting limitations that remain (not fixed; development is frozen)
- **Cold start:** after 15 idle minutes the free service spins down, and the next visit takes about a minute.
- **Ephemeral storage:** every run is lost on restart, redeploy or spin-down, and Render may restart a free service at any time.
- **Shared addresses share the limit:** visitors behind one address (for example a university or office network) share 10 new runs per 10 minutes.
- **The 300-run cap:** many visitors on different addresses could still fill it, and the demo would answer "full" until Render restarts it. There is no clean-up of old runs (ROADMAP W3).
- **Run links are not secret:** a run id is a timestamp plus 4 hex characters. Someone who guesses one can view that run and record a gate decision on it. Only mock data and typed names are at stake. The page tells visitors not to enter personal information.
- **No authentication:** the typed operator name is not authentication (ROADMAP W2).
- **Not checked:**
  - the test suites have not run on Render's Python 3.13.5 (they ran on 3.13.3 and 3.9.6 locally; the site was checked by use);
  - no load test;
  - the browser pass on the hosted site covered the landing page; the interactive pass ran locally in the same `--public` mode on identical files.

## To take it down
In the Render Dashboard, open the service, go to **Settings**, and choose **Delete Web Service**.
