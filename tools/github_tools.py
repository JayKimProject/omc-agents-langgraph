"""GitHub REST API tools — defined as LangChain @tool functions."""

from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

import requests
from langchain_core.tools import tool

GITHUB_API = "https://api.github.com"
TIMEOUT = 15


@tool
def search_github_repos(
    query: str,
    days_ago: int = 7,
    max_results: int = 10,
    sort_by: str = "stars",
) -> str:
    """
    Search GitHub for repositories matching `query`.

    Args:
        query:       GitHub search terms (e.g. "ai agent llm framework").
        days_ago:    Find repos created in the last N days (default 7).
        max_results: Number of results to return (default 10, max 30).
        sort_by:     Sort order — "stars", "updated", or "created" (default "stars").

    Returns:
        JSON string with keys: query, total_count, repos (list of repo dicts).
        Each repo has: name, description, stars, url, language, topics, created_at.
    """
    since = (datetime.utcnow() - timedelta(days=int(days_ago))).strftime("%Y-%m-%d")
    full_query = f"{query} created:>{since}"

    headers: dict[str, str] = {"Accept": "application/vnd.github.v3+json"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"

    valid_sort = sort_by if sort_by in ("stars", "updated", "created") else "stars"
    params = {
        "q": full_query,
        "sort": valid_sort,
        "order": "desc",
        "per_page": min(int(max_results), 30),
    }

    try:
        resp = requests.get(
            f"{GITHUB_API}/search/repositories",
            params=params,
            headers=headers,
            timeout=TIMEOUT,
        )
        if resp.status_code == 403:
            return json.dumps({
                "error": (
                    "GitHub API rate limit reached. "
                    "Set GITHUB_TOKEN env var for higher limits."
                ),
                "repos": [],
            })
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as exc:
        return json.dumps({"error": str(exc), "repos": []})

    repos = [
        {
            "name": item["full_name"],
            "description": item.get("description") or "",
            "stars": item["stargazers_count"],
            "url": item["html_url"],
            "language": item.get("language") or "Unknown",
            "topics": item.get("topics", []),
            "created_at": item["created_at"],
        }
        for item in data.get("items", [])
    ]

    return json.dumps(
        {"query": full_query, "total_count": data.get("total_count", 0), "repos": repos},
        indent=2,
    )
