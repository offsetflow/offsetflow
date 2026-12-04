"""Refresh only the public pull request section of the profile README."""

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

README = Path(__file__).resolve().parents[1] / "README.md"
QUERY = "is:pr is:public author:offsetflow created:>=2026-12-01"
LIMIT = 5
START, END = "<!-- prs:start -->", "<!-- prs:end -->"


def status(pr):
    if pr["pull_request"]["merged_at"]:
        return "Merged"
    if pr["state"] == "closed":
        return "Closed"
    return "Draft" if pr.get("draft") else "Open"


def row(pr):
    url = pr["html_url"]
    match = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)", url)
    if not match or pr["user"]["login"].lower() != "offsetflow":
        raise ValueError("Unexpected pull request, keeping the current README")
    repo, number = match.groups()
    state = status(pr)
    title = escape(" ".join(pr["title"].split()))
    return (
        f'<p><img src="./assets/pr-{state.lower()}.svg" alt="{state}" '
        f'width="80" height="22" align="middle"> &nbsp;'
        f'<code>{repo}</code> &nbsp;'
        f'<a href="{url}">#{number} · {title}</a></p>'
    )


def make_readme(original, result):
    if result["incomplete_results"] or not result["items"]:
        raise ValueError("Incomplete or empty search, keeping the current README")
    if original.count(START) != 1 or original.count(END) != 1 or original.index(END) < original.index(START):
        raise ValueError("Expected one pair of PR markers in README.md")
    latest = sorted(result["items"], key=lambda item: item["created_at"], reverse=True)[:LIMIT]
    rows = "\n\n".join(row(pr) for pr in latest)
    return original.split(START)[0] + START + "\n\n" + rows + "\n\n" + END + original.split(END)[1]


def main():
    params = urlencode({"q": QUERY, "sort": "created", "order": "desc", "per_page": LIMIT})
    request = Request(
        "https://api.github.com/search/issues?" + params,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "offsetflow-profile"},
    )
    with urlopen(request, timeout=25) as response:
        result = json.load(response)
    old = README.read_text(encoding="utf-8")
    new = make_readme(old, result)
    if old != new:
        README.write_text(new, encoding="utf-8")
        print("Updated public pull requests.")
    else:
        print("Public pull requests are up to date.")


if __name__ == "__main__":
    main()
