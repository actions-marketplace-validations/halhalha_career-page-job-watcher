# Career Page Job Watcher (GitHub Action)

Watch the job boards of the companies you care about — **Greenhouse, Lever and Ashby** — on a schedule, and get only what changed: **new jobs, changed jobs and closed jobs** (with how many days they were open), as Markdown.

Good for:

- A personal "jobs I want" feed: new openings at 30 companies, every morning, as an issue or a commit
- Job lists and newsletters that track company career pages
- Hiring signals: which companies opened or closed roles this week

Runs on [Apify](https://apify.com) with the Actor [`halhalha/career-jobs-tracker`](https://apify.com/halhalha/career-jobs-tracker), which reads each company's public job board (no login, no scraping of job sites). Your last run is remembered on your Apify account, so each run returns only the changes.

## Usage: daily new jobs as an issue

```yaml
name: New jobs
on:
  schedule:
    - cron: "0 7 * * *"      # every day at 07:00 UTC
  workflow_dispatch:

permissions:
  issues: write

jobs:
  jobs:
    runs-on: ubuntu-latest
    steps:
      - id: watch
        uses: halhalha/career-page-job-watcher@v1
        with:
          apify-token: ${{ secrets.APIFY_TOKEN }}
          companies: |
            gitlab
            lever:leverdemo
            https://jobs.ashbyhq.com/ashby
          title-keywords: engineer, data
          location-keywords: remote, europe
      - if: steps.watch.outputs.has-changes == 'true'
        run: gh issue create --title "Job changes $(date -u +%F)" --body-file "${{ steps.watch.outputs.markdown }}"
        env:
          GH_TOKEN: ${{ github.token }}
          GH_REPO: ${{ github.repository }}
```

The first run saves the open jobs as the starting point. From the next run on, only new, changed and closed jobs are listed.

## Inputs

| Input | Required | Default | What it does |
|---|---|---|---|
| `apify-token` | yes | | Your Apify API token. Add it as a repository secret. |
| `companies` | yes | | One per line: board name (`gitlab`), `system:name` (`greenhouse:gitlab`, `lever:leverdemo`, `ashby:ashby`) or a board link |
| `watch-name` | no | `gh-<owner>-<repo>` | Name under which the last run is remembered. Use different names for different lists. |
| `title-keywords` | no | | Only jobs whose title contains one of these words |
| `location-keywords` | no | | Only jobs whose location contains one of these words |
| `remote-only` | no | `false` | Only remote jobs |
| `include-baseline` | no | `true` | First run lists every open job as the starting point; `false` starts quietly |
| `markdown-path` | no | `job-changes.md` | Markdown report |
| `report-path` | no | `job-changes.json` | Full JSON (title, location, department, salary when published, posted date, link, days open) |

## Outputs

`new`, `changed`, `closed` (counts), `has-changes` (`true`/`false`), `markdown`, `report` (paths).

## Cost

The check runs on your Apify account: **$0.02 per company board read** (boards that are not found are free). 30 companies once a day is about $18 a month; once a week about $2.60. Apify's free plan includes monthly credit. Create a token at [Apify Console → Settings → Integrations](https://console.apify.com/settings/integrations).

## Also usable without GitHub

The same tracker runs from the Apify API, Python, n8n, Make, Zapier or an AI agent (MCP: `https://mcp.apify.com?tools=halhalha/career-jobs-tracker`). See the [Actor page](https://apify.com/halhalha/career-jobs-tracker).

## License

MIT
