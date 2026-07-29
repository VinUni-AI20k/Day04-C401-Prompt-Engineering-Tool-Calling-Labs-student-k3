from __future__ import annotations

import os
import re
import xml.etree.ElementTree as ET
from typing import Any

import requests

from tools._shared import TIMEOUT, err


ARXIV_API_URL = "https://export.arxiv.org/api/query"


def _arxiv_id(value: str) -> str:
    match = re.search(r"(\d{4}\.\d{4,5}(?:v\d+)?)", value or "")
    if not match:
        raise ValueError("paper_id must be a valid arXiv ID or arXiv URL")
    return match.group(1)


def _text(node: ET.Element | None) -> str:
    return (node.text or "").strip() if node is not None and node.text else ""


def get_paper_details(paper_id: str = "") -> dict[str, Any]:
    """Look up one arXiv record without downloading its PDF."""
    try:
        arxiv_id = _arxiv_id(paper_id)
        response = requests.get(
            ARXIV_API_URL,
            params={"id_list": arxiv_id},
            headers={"User-Agent": os.getenv("ARXIV_USER_AGENT", "Research-Paper-Scout/1.0")},
            timeout=TIMEOUT,
        )
        response.raise_for_status()

        namespaces = {
            "atom": "http://www.w3.org/2005/Atom",
            "arxiv": "http://arxiv.org/schemas/atom",
        }
        root = ET.fromstring(response.text)
        entry = root.find(".//atom:entry", namespaces)
        if entry is None:
            raise LookupError(f"No arXiv paper found for {arxiv_id}")

        abs_url = _text(entry.find("./atom:id", namespaces))
        links = [
            {"rel": link.get("rel"), "href": link.get("href"), "title": link.get("title")}
            for link in entry.findall("./atom:link", namespaces)
        ]
        pdf_url = next(
            (link["href"] for link in links if link.get("title") == "pdf"),
            f"https://arxiv.org/pdf/{arxiv_id}.pdf",
        )
        abstract = " ".join(_text(entry.find("./atom:summary", namespaces)).split())
        primary = entry.find("./arxiv:primary_category", namespaces)
        paper = {
            "arxiv_id": arxiv_id,
            "title": " ".join(_text(entry.find("./atom:title", namespaces)).split()),
            "authors": [_text(author.find("./atom:name", namespaces)) for author in entry.findall("./atom:author", namespaces)],
            "abstract": abstract,
            "summary": abstract,
            "published": _text(entry.find("./atom:published", namespaces)),
            "updated": _text(entry.find("./atom:updated", namespaces)),
            "url": abs_url or f"https://arxiv.org/abs/{arxiv_id}",
            "pdf_url": pdf_url,
            "source": "arxiv.org",
            "primary_category": primary.get("term") if primary is not None else None,
            "categories": [category.get("term") for category in entry.findall("./atom:category", namespaces)],
            "peer_review_status": "unknown; arXiv is a preprint repository",
        }
        return {"tool": "get_paper_details", "paper_id": arxiv_id, "paper": paper, "items": [paper]}
    except Exception as exc:
        return err("get_paper_details", exc)
