"""Shared Plan A page list and URL helpers for Meet Macao i18n."""
from pathlib import Path

SITE = "https://www.meetmacao.com"

CORE_PAGES = [
    "index.html",
    "sean/index.html",
    "where-to-stay.html",
    "itineraries/index.html",
    "itineraries/macao-in-1-day.html",
    "itineraries/macao-in-2-days.html",
    "itineraries/macao-in-3-days.html",
    "itineraries/world-heritage-walk.html",
    "itineraries/egg-tart-and-street-food-crawl.html",
    "when-to-go/macao-in-january-2027.html",
    "when-to-go/macao-in-february-2027.html",
    "macau-qa/hong-kong-macau-ferry-time.html",
    "macau-qa/hong-kong-airport-to-macau.html",
    "macau-qa/macau-visa-free-countries.html",
    "macau-qa/macau-currency.html",
    "macau-qa/macau-esim-local-sim.html",
    "macau-qa/macau-egg-tart.html",
    "macau-qa/macau-pork-chop-bun.html",
    "macau-qa/macau-chinese-new-year.html",
    "macau-qa/macau-grand-prix-tickets.html",
    "macau-qa/macau-unesco-heritage.html",
    "macau-qa/best-casinos-macau.html",
    "macau-qa/house-dancing-water.html",
    "macau-qa/macau-or-macao.html",
    "macau-qa/cost-of-living-macau.html",
]

CORE_SET = set(CORE_PAGES)


def english_url_path(rel: str) -> str:
    if rel == "index.html":
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[: -len("index.html")]
    return "/" + rel


def lang_url_path(rel: str, lang: str) -> str:
    if lang == "en":
        return english_url_path(rel)
    prefix = "/pt" if lang == "pt" else "/es"
    path = english_url_path(rel)
    if path == "/":
        return prefix + "/"
    return prefix + path


def canonical(rel: str, lang: str) -> str:
    return SITE + lang_url_path(rel, lang)


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent
