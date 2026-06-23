from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


@dataclass(frozen=True)
class AcceptedPaper:
    id: str
    title: str
    category: str
    authors: list[str]
    withdrawn: bool
    poster: dict[str, Any] | None


@dataclass(frozen=True)
class AcceptedPapers:
    categories: dict[str, list[AcceptedPaper]]


def load_accepted_json(data: dict[str, Any]) -> AcceptedPapers:
    categories: dict[str, list[AcceptedPaper]] = {}
    for category, papers in (data.get("categories") or {}).items():
        categories[category] = [_parse_paper(raw) for raw in papers]
    return AcceptedPapers(categories=categories)


def _parse_paper(raw: dict[str, Any]) -> AcceptedPaper:
    return AcceptedPaper(
        id=raw["id"],
        title=raw["title"],
        category=raw["category"],
        authors=list(raw.get("authors") or []),
        withdrawn=bool(raw.get("withdrawn")),
        poster=raw.get("poster"),
    )


def fetch_accepted(url: str, *, client: httpx.Client | None = None) -> AcceptedPapers:
    owns_client = client is None
    client = client or httpx.Client(timeout=10.0)
    try:
        response = client.get(url)
        response.raise_for_status()
        return load_accepted_json(response.json())
    finally:
        if owns_client:
            client.close()


def c3_papers_for_group(accepted: AcceptedPapers, group: str) -> list[AcceptedPaper]:
    papers = accepted.categories.get("C3", [])
    return [
        paper
        for paper in papers
        if not paper.withdrawn and paper.poster and paper.poster.get("group") == group
    ]
