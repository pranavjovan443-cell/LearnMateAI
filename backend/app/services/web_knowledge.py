"""Live factual reference lookup (Wikipedia MediaWiki API) used ONLY when no LLM API key
is configured and a question falls outside the local CS/STEM knowledge base & uploaded docs.
Returns real, verified summaries with source URLs — never fabricated information.
"""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional
import httpx

logger = logging.getLogger("web_knowledge")

_WIKI_HEADERS = {"User-Agent": "LearnMateAI/2.0 (student-learning-app; contact: admin@learnmate.local)"}

_STRIP_PREFIX = re.compile(
    r"^(?:what is (?:a |an |the )?|what are |who is |who was |explain |define |tell me about |how does |how do |give me (?:info|notes) on |describe |meaning of )\s*",
    re.IGNORECASE,
)
_STRIP_SUFFIX = re.compile(
    r"\s*(?:in (?:detail|simple terms|short|brief|python|java|c\+\+|dsa|dbms|os)|please|with example[s]?|\?)+$",
    re.IGNORECASE,
)


_BAD_WIKI_QUERY = re.compile(
    r"^(?:can you (?:give|show|write|send|provide)|give (?:me )?(?:the )?(?:program|code|answer|example)|show (?:me )?(?:the )?(?:program|code)|write (?:the )?(?:program|code)|yes|no|ok|okay|thanks|thank you|more|continue|again|same|why|how)$",
    re.IGNORECASE,
)


def _extract_topic_query(prompt: str) -> str:
    q = prompt.strip()
    if _BAD_WIKI_QUERY.match(q.rstrip("?!. ")):
        return ""
    q = _STRIP_PREFIX.sub("", q)
    q = _STRIP_SUFFIX.sub("", q)
    # Strip trailing generic request words like "program" / "code" / "check whether"
    q = re.sub(r"\b(?:program|code|snippet|check whether|write a program to|how to check)\b", "", q, flags=re.IGNORECASE)
    q = re.sub(r"[?!.]+$", "", q).strip()
    if len(q.split()) > 6 or len(q) < 2:
        return ""
    # Skip conversational phrases that return random movies/songs on Wikipedia
    if re.match(r"^(?:can you|could you|please|give me|show me|i want|do you)\b", q, re.IGNORECASE):
        return ""
    return q[:120]


def fetch_wikipedia_answer(prompt: str, mode: str = "beginner") -> Optional[Dict[str, Any]]:
    """Queries Wikipedia Search + Extracts API for real factual grounding."""
    topic = _extract_topic_query(prompt)
    if len(topic) < 2:
        return None

    try:
        with httpx.Client(timeout=10.0, headers=_WIKI_HEADERS, follow_redirects=True) as client:
            resp = client.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "query",
                    "generator": "search",
                    "gsrsearch": topic,
                    "gsrlimit": 3,
                    "prop": "extracts|info",
                    "exintro": 1,
                    "explaintext": 1,
                    "exsentences": 6,
                    "inprop": "url",
                    "format": "json",
                },
            )
            if resp.status_code != 200:
                logger.warning("Wikipedia API returned %s", resp.status_code)
                return None

            pages_dict = ((resp.json().get("query") or {}).get("pages")) or {}
            if not pages_dict:
                return None

            pages = sorted(pages_dict.values(), key=lambda p: p.get("index", 99))
            chosen = next(
                (p for p in pages if (p.get("extract") or "").strip() and "may refer to:" not in p.get("extract", "")[:120].lower()),
                None,
            )
            if not chosen:
                return None

            title = chosen.get("title", topic)
            # Clean empty parenthetical artifacts like "A palindrome () is..."
            extract = re.sub(r"\s*\(\s*\)", "", chosen["extract"]).strip()
            extract = re.sub(r"[ \t]{2,}", " ", extract)
            page_url = chosen.get("fullurl") or f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}"
            related = [p.get("title") for p in pages if p.get("title") and p.get("title") != title][:2]

            sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", extract) if s.strip()]
            if mode == "revision":
                body = f"### {title} — Quick Revision\n\n" + "\n".join(f"- {s}" for s in sentences[:5])
            else:
                body = f"### {title}\n\n{extract}"

            body += f"\n\n> Source: [{title} — Wikipedia]({page_url})"
            follow_ups: List[str] = [f"Explain {title} in simple terms"]
            for rt in related:
                follow_ups.append(f"What is {rt}?")
            if len(follow_ups) < 3:
                follow_ups.append(f"Give me a revision summary of {title}")

            return {
                "content": body,
                "code_snippet": None,
                "follow_ups": follow_ups[:3],
                "practice_question": f"In your own words, what is {title} and where is it applied?",
                "confidence_level": "verified_from_context",
                "source_url": page_url,
                "source_title": f"Wikipedia: {title}",
            }
    except Exception as exc:
        logger.warning("Wikipedia lookup error: %s", exc)
        return None
