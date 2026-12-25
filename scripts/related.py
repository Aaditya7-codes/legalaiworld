#!/usr/bin/env python3
"""Add a "Related reading" block to every article listed below.

Run by build_index_pages.py, so it is restored after an article is
regenerated. Keys and values are the start of each article's slug.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RELATED = {
    "5-chatgpt-settings": ["using-chatgpt-or-claude", "law-firm-ai-policy", "chatgpt-vs-claude"],
    "using-chatgpt-or-claude": ["5-chatgpt-settings", "state-bar-ai-ethics", "law-firm-ai-policy"],
    "law-firm-ai-policy": ["5-chatgpt-settings", "state-bar-ai-ethics", "using-chatgpt-or-claude"],
    "state-bar-ai-ethics": ["law-firm-ai-policy", "ai-hallucinations-in-court", "the-eu-ai-act"],
    "the-eu-ai-act": ["what-is-agentic-ai", "state-bar-ai-ethics", "law-firm-ai-policy"],
    "what-is-agentic-ai": ["cocounsel-deep-research", "the-eu-ai-act", "law-firm-ai-policy"],
    "ai-hallucinations-in-court": ["westlaw-ai-and-lexis-ai", "using-chatgpt-or-claude", "state-bar-ai-ethics"],
    "westlaw-ai-and-lexis-ai": ["ai-hallucinations-in-court", "westlaw-precision", "10-best-ai-tools"],
    "westlaw-precision": ["westlaw-ai-and-lexis-ai", "cocounsel-deep-research", "10-best-ai-tools"],
    "cocounsel-deep-research": ["westlaw-precision", "westlaw-ai-and-lexis-ai", "10-best-ai-tools"],
    "10-best-ai-tools": ["cocounsel-deep-research", "westlaw-ai-and-lexis-ai", "doctrine-vs-predictice"],
    "doctrine-vs-predictice": ["10-best-ai-tools", "cocounsel-deep-research", "the-eu-ai-act"],
    "chatgpt-vs-claude": ["5-chatgpt-settings", "10-genai-prompts", "best-legal-ai-chatbots"],
    "10-genai-prompts": ["chatgpt-vs-claude", "best-ai-contract-review", "5-chatgpt-settings"],
    "best-legal-ai-chatbots": ["ai-client-intake", "chatgpt-vs-claude", "clio-duo-review"],
    "ai-client-intake": ["best-legal-ai-chatbots", "clio-duo-review", "best-ai-billing"],
    "clio-duo-review": ["best-ai-billing", "ai-client-intake", "best-legal-ai-chatbots"],
    "best-ai-billing": ["clio-duo-review", "ai-client-intake", "in-house-counsel-stack"],
    "best-ai-contract-review": ["10-genai-prompts", "best-legal-ai-chatbots", "in-house-counsel-stack"],
    "in-house-counsel-stack": ["best-ai-contract-review", "best-ai-billing", "law-firm-ai-policy"],
    "hebbias-matrix": ["big-laws-ai-overhaul", "cocounsel-deep-research", "what-is-agentic-ai"],
    "big-laws-ai-overhaul": ["hebbias-matrix", "why-85-of-lawyers", "meet-the-law-firm"],
    "why-85-of-lawyers": ["top-legal-ai-features", "law-firm-ai-policy", "best-legal-ai-chatbots"],
    "top-legal-ai-features": ["why-85-of-lawyers", "10-best-ai-tools", "chatgpt-vs-claude"],
    "meet-the-law-firm": ["legal-tech-startups", "big-laws-ai-overhaul", "what-is-agentic-ai"],
    "legal-tech-startups": ["meet-the-law-firm", "hebbias-matrix", "big-laws-ai-overhaul"],
}

BLOCK = re.compile(r'\n<aside class="related">.*?</aside>', re.S)


def find(prefix: str) -> Path:
    matches = [p for p in ROOT.glob(prefix + "*/index.html")]
    if len(matches) != 1:
        raise SystemExit(f"related.py: '{prefix}' matches {len(matches)} articles")
    return matches[0]


def main() -> None:
    for source, targets in RELATED.items():
        path = find(source)
        items = []
        for target in targets:
            page = find(target)
            title = re.search(r"<h1>(.*?)</h1>", page.read_text(encoding="utf-8"), re.S).group(1).strip()
            items.append(f'<li><a href="/{page.parent.name}/">{title}</a></li>')
        block = '\n<aside class="related">\n<h2>Related reading</h2>\n<ul>\n' + "\n".join(items) + "\n</ul>\n</aside>"
        html = BLOCK.sub("", path.read_text(encoding="utf-8"))
        html, count = re.subn(r"(\n</div>\s*</main>)", lambda m: block + m.group(1), html, count=1)
        if count != 1:
            raise SystemExit(f"related.py: no insertion point in {path}")
        path.write_text(html, encoding="utf-8")
    print(f"Added related reading to {len(RELATED)} articles")


if __name__ == "__main__":
    main()
