#!/usr/bin/env python3
"""Write sitemap-pt.xml and sitemap-es.xml for the Plan A language trees.

Does not rewrite sitemap.xml. English sitemap generation stays in build_sitemap.py.
Usage: python3 scripts/build_lang_sitemaps.py [repo]
"""
import datetime
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from i18n_config import CORE_PAGES, SITE, lang_url_path

R = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
TODAY = datetime.date.today().isoformat()


def write_sitemap(lang: str) -> int:
    urls = []
    for rel in CORE_PAGES:
        p = R / lang / rel
        if not p.exists():
            continue
        loc = SITE + lang_url_path(rel, lang)
        prio = "1.0" if rel == "index.html" else "0.7"
        urls.append((loc, prio))
    body = "\n".join(
        f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>"
        for u, pr in urls
    )
    out = R / f"sitemap-{lang}.xml"
    out.write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + body
        + "\n</urlset>\n",
        encoding="utf-8",
    )
    return len(urls)


if __name__ == "__main__":
    n_pt = write_sitemap("pt")
    n_es = write_sitemap("es")
    print(f"sitemap-pt.xml: {n_pt} urls; sitemap-es.xml: {n_es} urls")
