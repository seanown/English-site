#!/usr/bin/env python3
"""Clone English core pages into /pt/ and /es/ with rewritten paths and SEO tags.

The cloned files keep English copy so a later translation pass can replace text.
Usage: python3 scripts/clone_i18n_shells.py
"""
from __future__ import annotations

import json
import posixpath
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
from i18n_config import CORE_PAGES, CORE_SET, SITE, canonical, english_url_path, lang_url_path, repo_root

ROOT = repo_root()
ASSET_PREFIXES = (
    "css/",
    "js/",
    "img/",
    "favicon",
    "apple-touch-icon",
    "avatar.jpg",
)

ATTR_RE = re.compile(
    r"""(?P<attr>\b(?:href|src|poster|action|srcset)\s*=\s*)(?P<q>['"])(?P<val>.*?)(?P=q)""",
    re.I | re.S,
)
LD_RE = re.compile(
    r'<script type="application/ld\+json">(.*?)</script>',
    re.I | re.S,
)


def url_dir(rel: str) -> str:
    path = english_url_path(rel)
    if path.endswith("/"):
        return path
    return path.rsplit("/", 1)[0] + "/"


def resolve_site_path(page_rel: str, raw: str) -> str | None:
    if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    if raw.startswith(("http://", "https://", "//")):
        parsed = urlparse(raw)
        host = parsed.netloc.lower()
        if host not in {"www.meetmacao.com", "meetmacao.com"}:
            return None
        path = parsed.path or "/"
        return path
    path = raw.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return None
    if path.startswith("/"):
        resolved = path
    else:
        resolved = posixpath.normpath(url_dir(page_rel) + path)
        if not resolved.startswith("/"):
            resolved = "/" + resolved
    if resolved != "/" and resolved.endswith("/."):
        resolved = resolved[:-1]
    return resolved


def file_for_site_path(site_path: str) -> str:
    p = site_path.split("?", 1)[0]
    if p in {"/", ""}:
        return "index.html"
    if p.endswith("/"):
        return p.lstrip("/") + "index.html"
    return p.lstrip("/")


def is_asset(file_rel: str) -> bool:
    return file_rel.startswith(ASSET_PREFIXES) or file_rel in {
        "favicon.svg",
        "favicon-16.png",
        "favicon-32.png",
        "apple-touch-icon.png",
        "avatar.jpg",
    }


def rel_from(page_rel_lang: str, target_file: str) -> str:
    start = posixpath.dirname("/" + page_rel_lang)
    dest = "/" + target_file
    rel = posixpath.relpath(dest, start if start != "/" else "/")
    return rel


def rewrite_srcset(page_rel: str, lang: str, value: str) -> str:
    parts = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        bits = chunk.split()
        url = bits[0]
        rest = " ".join(bits[1:])
        new = rewrite_url(page_rel, lang, url)
        parts.append((new + (" " + rest if rest else "")).strip())
    return ", ".join(parts)


def rewrite_url(page_rel: str, lang: str, raw: str) -> str:
    site_path = resolve_site_path(page_rel, raw)
    if site_path is None:
        return raw
    frag = ""
    query = ""
    if "#" in raw and not raw.startswith(("http://", "https://")):
        frag = "#" + raw.split("#", 1)[1]
        raw_nof = raw.split("#", 1)[0]
    else:
        raw_nof = raw
    if "?" in raw_nof and not raw_nof.startswith(("http://", "https://")):
        query = "?" + raw_nof.split("?", 1)[1]
    file_rel = file_for_site_path(site_path)
    dest_page = f"{lang}/{page_rel}"
    if is_asset(file_rel) or file_rel.endswith((".css", ".js", ".png", ".jpg", ".jpeg", ".webp", ".svg", ".webm", ".mp4", ".json")):
        return rel_from(dest_page, file_rel) + query + frag
    if file_rel in CORE_SET:
        target = f"{lang}/{file_rel}"
        out = rel_from(dest_page, target)
        if file_rel.endswith("/index.html") or file_rel == "index.html":
            # keep folder form when the original used a trailing slash or index
            if raw.endswith("/") or raw.endswith("index.html") or site_path.endswith("/"):
                folder = rel_from(dest_page, f"{lang}/" + ("" if file_rel == "index.html" else file_rel[: -len("index.html")]))
                if not folder.endswith("/"):
                    folder += "/"
                if folder == "./":
                    folder = "./"
                return folder + query + frag
        return out + query + frag
    # English-only page or other file
    return rel_from(dest_page, file_rel) + query + frag


def hreflang_block(rel: str) -> str:
    en = canonical(rel, "en")
    pt = canonical(rel, "pt")
    es = canonical(rel, "es")
    return (
        f'<link rel="alternate" hreflang="en" href="{en}">\n'
        f'<link rel="alternate" hreflang="pt-PT" href="{pt}">\n'
        f'<link rel="alternate" hreflang="es" href="{es}">\n'
        f'<link rel="alternate" hreflang="x-default" href="{en}">'
    )


def replace_hreflang(html: str, rel: str) -> str:
    html = re.sub(r'\n?<link rel="alternate" hreflang="[^"]+" href="[^"]+">', "", html)
    block = hreflang_block(rel)
    if 'rel="canonical"' in html:
        html = re.sub(
            r'(<link rel="canonical" href="[^"]+">)',
            r"\1\n" + block,
            html,
            count=1,
        )
    else:
        html = html.replace("</head>", block + "\n</head>", 1)
    return html


def localize_json(obj, rel: str, lang: str):
    en_url = canonical(rel, "en")
    lang_url = canonical(rel, lang)
    in_lang = "pt-PT" if lang == "pt" else "es"

    def map_str(s: str) -> str:
        if s == en_url or s.startswith(en_url + "#"):
            return lang_url + s[len(en_url) :]
        if rel == "index.html":
            if s in {SITE, SITE + "/"}:
                return lang_url
            if s.startswith(SITE + "/#"):
                return lang_url + s[len(SITE + "/") :]
        return s

    def walk(x):
        if isinstance(x, dict):
            out = {}
            for k, v in x.items():
                if k == "inLanguage":
                    out[k] = in_lang
                else:
                    out[k] = walk(v)
            return out
        if isinstance(x, list):
            return [walk(i) for i in x]
        if isinstance(x, str):
            return map_str(x)
        return x

    return walk(obj)


def rewrite_ld(html: str, rel: str, lang: str) -> str:
    def repl(m):
        raw = m.group(1)
        raw = re.sub(r"<!--.*?-->", "", raw, flags=re.S).strip()
        try:
            data = json.loads(raw)
        except json.JSONDecodeError:
            return m.group(0)
        data = localize_json(data, rel, lang)
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "</script>"

    return LD_RE.sub(repl, html)


def rewrite_attrs(html: str, rel: str, lang: str) -> str:
    def repl(m):
        attr, q, val = m.group("attr"), m.group("q"), m.group("val")
        if attr.lower().startswith("srcset"):
            new = rewrite_srcset(rel, lang, val)
        else:
            new = rewrite_url(rel, lang, val)
        return f"{attr}{q}{new}{q}"

    return ATTR_RE.sub(repl, html)


def apply_head(html: str, rel: str, lang: str) -> str:
    html_lang = "pt-PT" if lang == "pt" else "es"
    html = re.sub(r"<html\b[^>]*>", f'<html lang="{html_lang}">', html, count=1)
    can = canonical(rel, lang)
    html = re.sub(r'<link rel="canonical" href="[^"]+">', f'<link rel="canonical" href="{can}">', html, count=1)
    html = re.sub(r'<meta property="og:url" content="[^"]+">', f'<meta property="og:url" content="{can}">', html, count=1)
    html = replace_hreflang(html, rel)
    return html


def clone_one(rel: str, lang: str) -> None:
    src = ROOT / rel
    html = src.read_text(encoding="utf-8")
    html = rewrite_attrs(html, rel, lang)
    html = re.sub(
        r"url\((['\"]?)(img/[^)'\"]+)\1\)",
        lambda m: "url(" + m.group(1) + rewrite_url(rel, lang, m.group(2)) + m.group(1) + ")",
        html,
    )
    html = apply_head(html, rel, lang)
    html = rewrite_ld(html, rel, lang)
    dest = ROOT / lang / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(html, encoding="utf-8")


def patch_english(rel: str) -> None:
    path = ROOT / rel
    html = path.read_text(encoding="utf-8")
    html = html.replace('<script type="application/ld+json"><!-- ld:seo-2027-01-02 -->', '<script type="application/ld+json">')
    html = replace_hreflang(html, rel)
    path.write_text(html, encoding="utf-8")


def main() -> None:
    missing = [rel for rel in CORE_PAGES if not (ROOT / rel).exists()]
    if missing:
        raise SystemExit("Missing English sources: " + ", ".join(missing))
    for rel in CORE_PAGES:
        patch_english(rel)
        clone_one(rel, "pt")
        clone_one(rel, "es")
    print(f"cloned {len(CORE_PAGES)} pages into /pt and /es")


if __name__ == "__main__":
    main()
