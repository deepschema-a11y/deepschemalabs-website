# SEO agent

A weekly GitHub Actions job (`.github/workflows/seo-agent.yml`) that improves the site's search performance with no one watching:

1. **Pull data:** `gsc_report.py` fetches the last 28 days from Google Search Console (clicks, impressions, CTR and position per page and query, plus index status of every sitemap page) into `seo-agent/.data/gsc.md`.
2. **Improve:** Claude, running in Claude Code, follows `PROMPT.md`. It reviews the results of earlier changes, rewrites titles and descriptions that get seen but not clicked, works missing search phrases into pages where they are true, adds internal links and FAQ answers, and fixes technical basics. It can only read and edit files and run the two site scripts. It has no web access and cannot commit.
3. **Check:** `guard.py` enforces the limits below, then `scripts/check_site.py` runs the usual site checks.
4. **Publish:** the job opens a pull request with the agent's summary. If every check passed, it merges the pull request at once and GitHub Pages publishes it. If anything failed, the pull request stays open for you to review.

`log.md` is the agent's memory: every change with its before-numbers, and the result about four weeks later. A change that clearly made things worse is reverted.

## Hard limits (`guard.py`)

- Only existing pages, `sitemap.xml` and `log.md` may change. No new, deleted or renamed files, and no changes to `robots.txt`, `CNAME`, scripts, CSS, images, workflows or forwarding pages.
- At most 5 pages and 400 changed lines per run, and no page changed again within 21 days.
- Canonical URL, `og:url`, language, robots meta and scripts must stay the same. No `noindex`, iframes, forms or links to new outside websites.
- Changed titles must be 10–70 characters and changed descriptions 50–170.
- Sitemap dates are updated automatically for changed pages.

## One-time setup

1. **Anthropic API key.** Create a key at https://platform.claude.com (API keys). In GitHub, open the repository's Settings → Secrets and variables → Actions → New repository secret, and save it as `ANTHROPIC_API_KEY`.
2. **Google service account for Search Console:**
   1. At https://console.cloud.google.com create a project (or pick one), open APIs & Services → Library and enable the **Google Search Console API**.
   2. Open IAM & Admin → Service accounts → Create service account (no roles needed). On the account, open Keys → Add key → JSON and download the file.
   3. In Search Console, open Settings → Users and permissions → Add user, enter the service account's email (it ends in `iam.gserviceaccount.com`) and choose **Restricted** permission.
   4. Save the whole contents of the JSON file as a repository secret named `GSC_SERVICE_ACCOUNT_JSON`, then delete the downloaded file.
3. **Let the workflow open and merge pull requests.** Open Settings → Actions → General → Workflow permissions, choose **Read and write permissions** and tick **Allow GitHub Actions to create and approve pull requests**.
4. **First run.** Open Actions → SEO agent → Run workflow and tick **Open the pull request but do not merge it**. Read the pull request it opens. If you are happy with it, merge it yourself. From then on the job runs every Monday and merges on its own.

## Options (Settings → Secrets and variables → Actions → Variables)

- `SEO_AGENT_MODEL`: the Claude model. The default is `claude-opus-5-6`. Set `claude-sonnet-5-6` for about half the cost per token.
- `GSC_SITE_URL`: the Search Console property, for example `sc-domain:deepschemalabs.com`. It is normally found automatically.

## Stopping it

Open Actions → SEO agent → ⋯ → Disable workflow. To undo one week's changes, revert that week's "SEO agent:" commit on `main`.
