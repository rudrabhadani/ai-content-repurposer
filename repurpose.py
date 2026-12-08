"""Turns one article into ready-to-post content for several channels."""
import re
from collections import Counter

import requests
from bs4 import BeautifulSoup

import llm

SYSTEM = """You are a senior content marketer. Repurpose the article into channel-native content.
Keep every claim faithful to the article - never invent statistics, quotes or results.
Write in the requested tone for the requested audience. No hashtags inside the LinkedIn post body;
put them in `hashtags`. Thread posts must each be under 270 characters.
SEO title under 60 characters, meta description under 155 characters."""

SCHEMA = {
    "type": "object",
    "properties": {
        "linkedin_post": {"type": "string"},
        "x_thread": {"type": "array", "items": {"type": "string"}},
        "newsletter_blurb": {"type": "string"},
        "instagram_caption": {"type": "string"},
        "seo_title": {"type": "string"},
        "meta_description": {"type": "string"},
        "key_takeaways": {"type": "array", "items": {"type": "string"}},
        "hashtags": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["linkedin_post", "x_thread", "newsletter_blurb", "instagram_caption", "seo_title",
                 "meta_description", "key_takeaways", "hashtags"],
    "additionalProperties": False,
}

STOP = set("""a an the and or but if of to in on for with at by from as is are was were be been it its
this that these those you your we our they their i he she them can will would should could not no so
than then there here what which who how when why all any each more most other some such only own same
too very just also into about over after before up down out do does did has have had""".split())


def fetch(url: str) -> tuple[str, str]:
    """Download a page and return (title, main text)."""
    html = requests.get(url, timeout=20, headers={"User-Agent": "Mozilla/5.0 content-repurposer"}).text
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    body = soup.find("article") or soup.find("main") or soup.body or soup
    text = "\n\n".join(p.get_text(" ", strip=True) for p in body.find_all(["h1", "h2", "h3", "p", "li"]))
    title = soup.title.get_text(strip=True) if soup.title else ""
    return title, text


def ai(text: str, tone: str, audience: str, threads: int) -> dict:
    prompt = (f"Tone: {tone}\nAudience: {audience}\nThread length: {threads} posts\n\n"
              f"Article:\n{text[:60000]}")
    out = llm.ask_json(SYSTEM, prompt, SCHEMA, effort="medium", max_tokens=8000)
    out["mode"] = "ai"
    return out


def _sentences(text: str) -> list[str]:
    """Body sentences only - headings and list numbering are dropped."""
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        line = re.sub(r"^(\d+[.)]|[-*•])\s+", "", line)
        out += [s.strip() for s in re.split(r"(?<=[.!?])\s+", line) if 40 <= len(s.strip()) <= 260]
    return out


def _hashtags(words: list[str], n: int = 5) -> list[str]:
    """Prefer repeated two-word phrases (#SmallBusiness), then frequent single words."""
    pairs = Counter(zip(words, words[1:]))
    tags = ["#" + a.capitalize() + b.capitalize() for (a, b), c in pairs.most_common(n) if c >= 2]
    tags += ["#" + w.capitalize() for w, _ in Counter(w for w in words if len(w) > 4).most_common(n)]
    seen, out = set(), []
    for t in tags:
        if not any(t[1:].lower() in x.lower() or x[1:].lower() in t.lower() for x in seen):
            seen.add(t)
            out.append(t)
    return out[:n]


def demo(text: str, threads: int) -> dict:
    """Rule-based fallback: picks the most representative sentences (word-frequency scoring)."""
    sents = _sentences(text)
    words = [w for w in re.findall(r"[a-z']+", text.lower()) if w not in STOP and len(w) > 2]
    freq = Counter(words)
    score = lambda s: sum(freq[w] for w in re.findall(r"[a-z']+", s.lower()) if w in freq) / (len(s) ** 0.5)
    ranked = sorted(sents, key=score, reverse=True)
    top = [s for s in sents if s in ranked[:max(threads, 5)]]          # keep article order
    title_line = next((l.strip("# ").strip() for l in text.splitlines() if l.strip()), "New article")
    top = [s for s in top if s != title_line]
    tags = _hashtags(words)
    return {
        "linkedin_post": f"{title_line}\n\n" + "\n\n".join(f"→ {s}" for s in top[:4])
                         + "\n\nWhat would you add? 👇",
        "x_thread": [f"{i}/ {s}" for i, s in enumerate([title_line] + top[:threads - 1], 1)],
        "newsletter_blurb": " ".join(top[:2]),
        "instagram_caption": f"{title_line} ✨\n\n{top[0] if top else ''}\n\n" + " ".join(tags),
        "seo_title": title_line[:60],
        "meta_description": (sents[0] if sents else title_line)[:155],
        "key_takeaways": top[:5],
        "hashtags": tags,
        "mode": "demo",
    }


def repurpose(text: str, tone: str = "Professional", audience: str = "Small business owners",
              threads: int = 5) -> dict:
    return ai(text, tone, audience, threads) if llm.available() else demo(text, threads)
