#!/usr/bin/env python3
"""Verify Plan A PT/ES pages: files, hreflang reciprocity, JSON-LD, CJK, internal links."""
from __future__ import annotations

import json
import posixpath
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_config import CORE_PAGES, SITE, canonical, english_url_path, repo_root

ROOT = repo_root()
CJK = re.compile(r"[\u4e00-\u9fff【】｜]")
LD = re.compile(r'<script type="application/ld\+json">(.*?)</script>', re.I | re.S)
HREF = re.compile(r"""(?:href|src|poster|action)=["']([^"']+)["']""", re.I)
HREFLANG = re.compile(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)">')


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if not self._skip:
            self.parts.append(data)


def visible_text(html: str) -> str:
    p = TextExtractor()
    p.feed(html)
    return "".join(p.parts)


def page_file(lang: str, rel: str) -> Path:
    return ROOT / rel if lang == "en" else ROOT / lang / rel


def resolve_local(page_path: Path, raw: str) -> Path | None:
    if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    if raw.startswith(("http://", "https://", "//")):
        host = urlparse(raw).netloc.lower()
        if host not in {"www.meetmacao.com", "meetmacao.com", ""}:
            return None
        path = urlparse(raw).path or "/"
        if path.endswith("/"):
            return ROOT / path.lstrip("/") / "index.html"
        return ROOT / path.lstrip("/")
    path = raw.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return None
    if path.startswith("/"):
        target = ROOT / path.lstrip("/")
    else:
        target = (page_path.parent / path).resolve()
    if str(target).endswith("/") or (target.exists() and target.is_dir()):
        target = target / "index.html"
    # folder URL without trailing slash
    if not target.suffix and (Path(str(target) + ".html").exists() or (target / "index.html").exists()):
        if (target / "index.html").exists():
            return target / "index.html"
    return target


def main() -> int:
    errors = []
    # 1. files exist
    for rel in CORE_PAGES:
        for lang in ("en", "pt", "es"):
            p = page_file(lang, rel)
            if not p.exists():
                errors.append(f"missing {p.relative_to(ROOT)}")

    # 2. hreflang reciprocity
    expected = {
        "en": lambda rel: canonical(rel, "en"),
        "pt-PT": lambda rel: canonical(rel, "pt"),
        "es": lambda rel: canonical(rel, "es"),
        "x-default": lambda rel: canonical(rel, "en"),
    }
    for rel in CORE_PAGES:
        maps = {}
        for lang in ("en", "pt", "es"):
            html = page_file(lang, rel).read_text(encoding="utf-8")
            found = dict(HREFLANG.findall(html))
            maps[lang] = found
            for key, fn in expected.items():
                if found.get(key) != fn(rel):
                    errors.append(f"hreflang {lang} {rel}: {key}={found.get(key)!r} expected {fn(rel)}")
            if lang == "pt" and 'lang="pt-PT"' not in html[:80]:
                errors.append(f"html lang missing pt-PT on {rel}")
            if lang == "es" and 'lang="es"' not in html[:80]:
                errors.append(f"html lang missing es on {rel}")
            can = re.search(r'<link rel="canonical" href="([^"]+)">', html)
            want = canonical(rel, lang)
            if not can or can.group(1) != want:
                errors.append(f"canonical {lang} {rel}: {None if not can else can.group(1)} != {want}")
        if maps["en"] != maps["pt"] or maps["en"] != maps["es"]:
            errors.append(f"hreflang maps differ across languages for {rel}")

    # 3. JSON-LD parse on touched pages
    for rel in CORE_PAGES:
        for lang in ("en", "pt", "es"):
            html = page_file(lang, rel).read_text(encoding="utf-8")
            blocks = LD.findall(html)
            if not blocks and rel != "where-to-stay.html" and lang == "en":
                # where-to-stay has JSON-LD in body; still check all
                pass
            for i, raw in enumerate(blocks):
                if "<!--" in raw:
                    errors.append(f"HTML comment inside JSON-LD {lang} {rel} #{i}")
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError as e:
                    errors.append(f"JSON-LD parse fail {lang} {rel} #{i}: {e}")
                    continue
                blob = json.dumps(data)
                if lang == "pt" and '"inLanguage": "pt-PT"' not in blob and '"inLanguage":"pt-PT"' not in blob:
                    errors.append(f"JSON-LD inLanguage pt-PT missing {rel}")
                if lang == "es" and '"inLanguage": "es"' not in blob and '"inLanguage":"es"' not in blob:
                    errors.append(f"JSON-LD inLanguage es missing {rel}")

    # 4. CJK on PT/ES
    for rel in CORE_PAGES:
        for lang in ("pt", "es"):
            html = page_file(lang, rel).read_text(encoding="utf-8")
            text = visible_text(html)
            m = CJK.search(text)
            if m:
                errors.append(f"CJK/fullwidth in {lang}/{rel} near {text[max(0,m.start()-20):m.end()+20]!r}")

    # 5. internal links on PT/ES
    for rel in CORE_PAGES:
        for lang in ("pt", "es"):
            page = page_file(lang, rel)
            html = page.read_text(encoding="utf-8")
            for raw in HREF.findall(html):
                target = resolve_local(page, raw)
                if target is None:
                    continue
                try:
                    target.relative_to(ROOT)
                except ValueError:
                    errors.append(f"link escapes repo {lang}/{rel} -> {raw}")
                    continue
                if not target.exists():
                    errors.append(f"broken link {lang}/{rel} -> {raw} ({target})")

    if errors:
        print(f"FAIL {len(errors)}")
        for e in errors[:80]:
            print(" -", e)
        if len(errors) > 80:
            print(f" ... {len(errors)-80} more")
        return 1
    print(f"OK {len(CORE_PAGES)} triplets, hreflang, JSON-LD, CJK, internal links")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
