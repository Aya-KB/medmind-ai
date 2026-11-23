"""Importe des pages web fiables (liste dans data/sources_web.txt) comme articles sourcés, puis les indexe dans Chroma."""
import json
import re
import time
from html.parser import HTMLParser
from urllib.parse import urlparse

import httpx

from app import articles
from app.admin import index
from app.db import connect, now_iso

LIST = "data/sources_web.txt"
NAMES = {"who.int": "OMS", "medlineplus.gov": "MedlinePlus", "has-sante.fr": "HAS",
         "santepubliquefrance.fr": "Santé publique France", "sante.gov.ma": "Ministère de la Santé du Maroc"}


class Extract(HTMLParser):
    SKIP = {"script", "style", "nav", "footer", "header", "aside", "form", "noscript", "svg", "button"}
    BLOCK = {"p", "li", "h2", "h3", "h4"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.skip, self.cur, self.tag = 0, None, None
        self.items, self.title, self.h1 = [], "", ""
        self._t = self._h1 = False

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.skip += 1
        elif tag == "title":
            self._t = True
        elif tag == "h1" and not self.skip:
            self._h1 = True
        elif tag in self.BLOCK and not self.skip:
            self.cur, self.tag = [], tag

    def handle_endtag(self, tag):
        if tag in self.SKIP:
            self.skip = max(0, self.skip - 1)
        elif tag == "title":
            self._t = False
        elif tag == "h1":
            self._h1 = False
        elif tag in self.BLOCK and self.cur is not None:
            txt = " ".join("".join(self.cur).split())
            if txt:
                self.items.append((tag, txt))
            self.cur = None

    def handle_data(self, d):
        if self._t:
            self.title += d
        if self._h1:
            self.h1 += d
        if self.cur is not None and not self.skip:
            self.cur.append(d)


def source_name(url):
    host = urlparse(url).netloc.lower().removeprefix("www.")
    for k, v in NAMES.items():
        if host == k or host.endswith("." + k):
            return v
    return host


def fetch(url):
    r = httpx.get(url, headers={"User-Agent": "Mozilla/5.0 (MedMind IA, projet academique)"},
                  follow_redirects=True, timeout=30)
    if r.status_code != 200:
        raise ValueError(f"HTTP {r.status_code}")
    if "text/html" not in r.headers.get("content-type", ""):
        raise ValueError("ce n'est pas une page web")
    p = Extract()
    p.feed(r.text)
    title = " ".join((p.h1 or p.title).split())
    title = re.split(r"\s+[|\u2013\u2014-]\s+", title)[0].strip()[:150]
    paras, seen = [], set()
    for tag, txt in p.items:
        if tag == "p" and len(txt) >= 40:
            out = txt
        elif tag == "li" and len(txt) >= 20:
            out = "• " + txt
        elif tag in ("h2", "h3", "h4") and 3 <= len(txt) <= 120:
            out = "▸ " + txt
        else:
            continue
        if out not in seen:
            seen.add(out)
            paras.append(out)
    paras = paras[:80]
    if not title or sum(len(x) for x in paras) < 800:
        raise ValueError("page trop courte ou illisible")
    return title, paras


def main():
    articles.ensure_schema()
    with open(LIST, encoding="utf-8") as f:
        lines = [l.strip() for l in f if l.strip() and not l.lstrip().startswith("#")]
    ok = skip = fail = 0
    for line in lines:
        parts = [x.strip() for x in line.split("|")]
        url = parts[0]
        cat = parts[1] if len(parts) > 1 and parts[1] else "Santé"
        aud = parts[2] if len(parts) > 2 and parts[2] in ("public", "pro") else "public"
        if not url.startswith("https://"):
            print("IGNORÉ (https requis) :", url)
            continue
        with connect() as c:
            if c.execute("SELECT id FROM articles WHERE source_url = ?", (url,)).fetchone():
                print("déjà importé :", url)
                skip += 1
                continue
        try:
            title, paras = fetch(url)
        except Exception as e:
            print("ECHEC", url, "->", e)
            fail += 1
            continue
        words = sum(len(x.split()) for x in paras)
        summary = next((x for x in paras if x[0] not in "▸•" and len(x) >= 80), paras[0])[:280]
        with connect() as c:
            aid = c.execute(
                "INSERT INTO articles (title, category, summary, audience, read_min, body, created_at, source_name, source_url) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (title, cat[:40], summary, aud, max(1, round(words / 200)),
                 json.dumps(paras, ensure_ascii=False), now_iso(), source_name(url), url)).lastrowid
        print("OK", "indexé " if index(aid, title, aud, paras) else "NON indexé", title)
        ok += 1
        time.sleep(1)
    print(f"\n{ok} importé(s), {skip} déjà présent(s), {fail} échec(s).")


if __name__ == "__main__":
    main()