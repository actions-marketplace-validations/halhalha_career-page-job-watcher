"""Career page job watcher for GitHub Actions, powered by the Apify Actor halhalha/career-jobs-tracker.

Each run reads the given company job boards (Greenhouse, Lever, Ashby). With a watch name, the Actor remembers
the last run on your Apify account and returns only new, changed and closed jobs. Writes a Markdown report.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from apify_run import cell, fail, flag, lines, run_actor, set_output, summary, token_or_exit  # noqa: E402

ACTOR = os.environ.get("JOBS_ACTOR", "halhalha~career-jobs-tracker")


def watch_name() -> str:
    raw = (os.environ.get("INPUT_WATCH") or "").strip()
    if not raw:
        repo = os.environ.get("GITHUB_REPOSITORY", "local/run")
        raw = "gh-" + repo.replace("/", "-")
    name = re.sub(r"[^A-Za-z0-9._-]+", "-", raw).strip("-.")[:60]
    return name or "gh-job-watch"


def job_line(j: dict) -> str:
    where = ", ".join(x for x in (j.get("location"), "remote" if j.get("remote") else None) if x)
    extra = []
    if j.get("salary"):
        extra.append(j["salary"])
    if j.get("changeType") == "closed" and j.get("daysOpen") is not None:
        extra.append(f"open {j['daysOpen']} days")
    tail = f" ({'; '.join(extra)})" if extra else ""
    title = f"[{cell(j.get('title'))}]({j['url']})" if j.get("url") else cell(j.get("title"))
    return f"- {title} · {cell(j.get('companyName') or j.get('board'))}" + (f" · {where}" if where else "") + tail


def main() -> int:
    token = token_or_exit()
    companies = lines("INPUT_COMPANIES")
    if not companies:
        fail("companies is empty. Give job board names or links, one per line (e.g. gitlab, lever:leverdemo, https://jobs.ashbyhq.com/ashby).")
    actor_input = {
        "companies": companies,
        "watchName": watch_name(),
        "includeBaseline": flag("INPUT_BASELINE", True),
        "titleKeywords": lines("INPUT_TITLES"),
        "locationKeywords": lines("INPUT_LOCATIONS"),
        "remoteOnly": flag("INPUT_REMOTE", False),
    }
    items, _ = run_actor(ACTOR, token, actor_input)
    groups = {k: [j for j in items if j.get("changeType") == k] for k in ("new", "changed", "closed", "baseline", "error")}
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    md = [f"## Job board changes ({today})", "",
          f"Watched {len(companies)} job board(s) as `{actor_input['watchName']}`: "
          f"**{len(groups['new'])} new**, {len(groups['changed'])} changed, {len(groups['closed'])} closed"
          + (f", {len(groups['baseline'])} open jobs saved as the starting point" if groups["baseline"] else "")
          + (f", {len(groups['error'])} board(s) not read" if groups["error"] else "") + ".", ""]
    for key, head in (("new", "New jobs"), ("changed", "Changed"), ("closed", "Closed")):
        if groups[key]:
            md += [f"### {head}", ""] + [job_line(j) for j in groups[key][:200]] + [""]
    if groups["baseline"] and not (groups["new"] or groups["changed"] or groups["closed"]):
        md += ["First run: the open jobs were saved. The next run lists only what changed.", ""]
    for j in groups["error"]:
        md.append(f"- Not read: {cell(j.get('company'))} ({cell(j.get('error'))})")
    md += ["", "_Tracked with [halhalha/career-jobs-tracker](https://apify.com/halhalha/career-jobs-tracker) on Apify._", ""]
    text = "\n".join(md)
    summary(text)
    out_md = os.environ.get("INPUT_MARKDOWN") or "job-changes.md"
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write(text)
    out_json = os.environ.get("INPUT_REPORT") or "job-changes.json"
    with open(out_json, "w", encoding="utf-8") as fh:
        json.dump(items, fh, ensure_ascii=False, indent=1)
    for k in ("new", "changed", "closed"):
        set_output(k, len(groups[k]))
    set_output("has-changes", "true" if (groups["new"] or groups["changed"] or groups["closed"]) else "false")
    set_output("markdown", out_md)
    set_output("report", out_json)
    if groups["error"] and len(groups["error"]) == len(companies):
        print("::error::None of the job boards could be read.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
