"""Site checks (stdlib only). Run: python check.py  (exit 1 on any failure)

- No outside requests: every http(s):// in a src, href, url( or @import must be
  an allowed outbound <a> link (or the page's own canonical URL).
- Images only from this site's img/ folder: <img>/<source> src/srcset must be
  /img/... files that exist (each under 150 KB); <img> needs alt, width,
  height and loading="lazy". No other image sources.
- No forms, iframes, embeds, objects or external scripts. index.html may have
  exactly one inline <script> (the Copy email button); 404.html none.
- Each page has a <title>, a meta description and the CSP meta.
- The privacy line is present, so it stays paired with these checks.
- Favicons exist, including favicon.ico (browsers probe /favicon.ico).
- CNAME, robots.txt and sitemap.xml point at the site's domain.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SITE = "https://arcusconsultllc.com/"
OUTBOUND = {"https://wishootinghours.com", "https://apps.apple.com/app/id6839327754"}
PRIVACY = "This site uses no cookies and no tracking."
CSP = ("default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
       "img-src 'self' data:; base-uri 'none'; form-action 'none'")
SCRIPTS_ALLOWED = {"index.html": 1, "404.html": 0}

errors = []


def fail(msg):
    errors.append(msg)


def tags(html, name):
    return re.findall(r"<%s\b[^>]*>" % name, html, re.I)


def attr(tag, name):
    m = re.search(r"\b%s\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+)" % name, tag, re.I)
    if not m:
        return None
    v = m.group(1)
    return v[1:-1] if v[:1] in "\"'" else v


IMG_MAX = 150 * 1024


def local_img(name, url):
    # only /img/<file> on this site; no scheme, no //, no ..
    if not re.fullmatch(r"/img/[\w.-]+\.(png|webp|jpg|jpeg|avif|svg)", url or "") or ".." in url:
        fail(f"{name}: image not from /img/: {url!r}")
        return
    f = ROOT / url.lstrip("/")
    if not f.is_file():
        fail(f"{name}: image file missing: {url}")
    elif f.stat().st_size > IMG_MAX:
        fail(f"{name}: {url} is {f.stat().st_size // 1024} KB, keep it under {IMG_MAX // 1024} KB")


def check_images(name, html):
    for t in tags(html, "img"):
        local_img(name, attr(t, "src"))
        if attr(t, "srcset") is not None:
            for part in attr(t, "srcset").split(","):
                local_img(name, part.split()[0] if part.split() else "")
        if not (attr(t, "alt") or "").strip():
            fail(f"{name}: <img> needs alt text")
        for a in ("width", "height"):
            if not (attr(t, a) or "").isdigit():
                fail(f"{name}: <img> needs a numeric {a}")
        if attr(t, "loading") != "lazy":
            fail(f"{name}: <img> needs loading=\"lazy\"")
    for t in tags(html, "source"):
        if attr(t, "src") is not None:
            fail(f"{name}: <source src> (audio/video) not allowed")
        for part in (attr(t, "srcset") or "").split(","):
            local_img(name, part.split()[0] if part.split() else "")
    for m in re.finditer(r"(?:url\(|image-set\()\s*[\"']?([^\"')\s]+)", html, re.I):
        if not m.group(1).startswith("data:"):
            local_img(name, m.group(1))


def check_page(path):
    name = path.name
    html = path.read_text(encoding="utf-8")

    # external URLs in src / href / url( / @import
    for m in re.finditer(r"\bsrc\s*=\s*[\"']?\s*(https?:)?//", html, re.I):
        fail(f"{name}: external src: {html[m.start():m.start() + 80]!r}")
    for m in re.finditer(r"(url\(|@import)\s*[\"']?\s*(https?:)?//", html, re.I):
        fail(f"{name}: external url()/@import: {html[m.start():m.start() + 80]!r}")
    for m in re.finditer(r"<(\w+)\b[^>]*\bhref\s*=\s*[\"']?\s*((?:https?:)?//[^\"'\s>]*)", html, re.I):
        el, url = m.group(1).lower(), m.group(2).rstrip("/")
        tag = html[m.start():html.index(">", m.start()) + 1]
        if el == "a" and url in OUTBOUND:
            continue
        if el == "link" and (attr(tag, "rel") or "").lower() == "canonical" and url + "/" == SITE:
            continue
        fail(f"{name}: href not allowed: <{el}> {m.group(2)}")
    # srcset / poster / data / action / formaction / xlink:href pointing outside
    for m in re.finditer(r"\b(srcset|poster|data|action|formaction|xlink:href|ping)\s*=\s*[\"']?\s*(https?:)?//", html, re.I):
        fail(f"{name}: external {m.group(1)}")

    for el in ("form", "iframe", "embed", "object", "frame", "video", "audio", "input"):
        if tags(html, el):
            fail(f"{name}: <{el}> not allowed")
    if tags(html, "link") and any((attr(t, "rel") or "").lower() in ("stylesheet", "preconnect", "dns-prefetch", "preload", "prefetch", "modulepreload")
                                  for t in tags(html, "link")):
        fail(f"{name}: stylesheet/preconnect/preload <link> not allowed")

    check_images(name, html)

    scripts = tags(html, "script")
    for t in scripts:
        if attr(t, "src") is not None:
            fail(f"{name}: external <script src> not allowed")
    if len(scripts) > SCRIPTS_ALLOWED.get(name, 0):
        fail(f"{name}: {len(scripts)} <script> tags, allowed {SCRIPTS_ALLOWED.get(name, 0)}")
    if re.search(r"\son\w+\s*=", re.sub(r"<script\b.*?</script>", "", html, flags=re.I | re.S), re.I):
        fail(f"{name}: inline on* event handler attribute")

    title = re.search(r"<title>([^<]+)</title>", html, re.I)
    if not title or not title.group(1).strip():
        fail(f"{name}: missing <title>")
    elif len(title.group(1)) > 60:
        fail(f"{name}: <title> over 60 chars")
    desc = [t for t in tags(html, "meta") if (attr(t, "name") or "").lower() == "description"]
    if not desc or not (attr(desc[0], "content") or "").strip():
        fail(f"{name}: missing meta description")
    elif len(attr(desc[0], "content")) > 155:
        fail(f"{name}: meta description over 155 chars")
    csp = [t for t in tags(html, "meta") if (attr(t, "http-equiv") or "").lower() == "content-security-policy"]
    want = CSP if SCRIPTS_ALLOWED.get(name, 0) else CSP.replace(" script-src 'unsafe-inline';", "")
    if not csp or attr(csp[0], "content") != want:
        fail(f"{name}: CSP meta missing or different from: {want}")
    if 'name="color-scheme" content="light dark"' not in html:
        fail(f"{name}: color-scheme light dark meta missing")
    return html


def main():
    pages = sorted(ROOT.glob("*.html"))
    for p in pages:
        if p.name not in SCRIPTS_ALLOWED:
            fail(f"{p.name}: new page, add it to SCRIPTS_ALLOWED (and sitemap.xml if public)")
        check_page(p)

    index = (ROOT / "index.html").read_text(encoding="utf-8")
    if PRIVACY not in index:
        fail("index.html: footer privacy line missing")
    if len(re.findall(r"<h1\b", index, re.I)) != 1:
        fail("index.html: needs exactly one <h1>")
    if re.search(r"android|google play", index, re.I):
        fail("index.html: mentions Android / Google Play (not live yet)")
    if "mailto:" in index or re.search(r"\btel:", index):
        fail("index.html: mailto:/tel: link (contact is plain text until the owner says otherwise)")
    if 'id="copymsg" role="status"' not in index or "Couldn't copy" not in index:
        fail("index.html: Copy email needs the #copymsg role=status live region and a Couldn't copy message (QA A4)")

    svg = (ROOT / "favicon.svg").read_text(encoding="utf-8")
    if re.search(r"(href|src)\s*=\s*[\"']?(https?:)?//", svg, re.I):
        fail("favicon.svg: external reference")
    for f in ("favicon-32.png", "apple-touch-icon.png"):
        if not (ROOT / f).is_file():
            fail(f"{f} missing (python tools/make_icons.py)")
    ico = ROOT / "favicon.ico"
    if ico.is_file():
        head = ico.read_bytes()[:6]
        if head[:4] != bytes((0, 0, 1, 0)) or head[4:6] == bytes(2):
            fail("favicon.ico is not a valid icon file (python tools/make_icons.py)")
    else:
        fail("favicon.ico missing (python tools/make_icons.py); browsers probe /favicon.ico")

    if (ROOT / "CNAME").read_text(encoding="utf-8").strip() != "arcusconsultllc.com":
        fail("CNAME must be arcusconsultllc.com")
    if f"Sitemap: {SITE}sitemap.xml" not in (ROOT / "robots.txt").read_text(encoding="utf-8"):
        fail("robots.txt: Sitemap line missing")
    if f"<loc>{SITE}</loc>" not in (ROOT / "sitemap.xml").read_text(encoding="utf-8"):
        fail("sitemap.xml: home page missing")

    if errors:
        print("\n".join("FAIL " + e for e in errors))
        sys.exit(1)
    print(f"ok: {len(pages)} pages, no outside requests, no forms, scripts within limits")


if __name__ == "__main__":
    main()
