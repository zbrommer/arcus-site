# arcusconsultllc.com

One-page site for Arcus Consulting LLC. Plain static files, no build step.

## Files
- `index.html`: the page. CSS is inline; one small inline script shows the "Copy email" button where the clipboard API exists and announces "copied" / "couldn't copy" through a visually hidden `role=status` span (`#copymsg`).
- `404.html`: not-found page (GitHub Pages serves it automatically).
- Logo: the "Shelf cloud" mark (three bands cut from a circle, the bottom one gold). The header wordmark is inline SVG in `index.html` (fills via CSS classes `.ink`/`.gleam` → `var(--ink)`/`var(--gleam)`, so dark mode follows); `404.html` shows the mark alone the same way.
- `favicon.svg`, `favicon-32.png`, `apple-touch-icon.png`, `favicon.ico`: icons (the shelf mark on a dark rounded square). `favicon.ico` (16/32/48 px) isn't linked; it only answers browsers' automatic /favicon.ico request so it doesn't 404. The PNGs and the ICO are drawn by `python tools/make_icons.py` (stdlib only) to match the SVG; rerun it if the icon changes.
- `img/live-activity.png` + `.webp` (800×339, transparent rounded corners): the WI Shooting Hours iPhone Lock Screen Live Activity banner in the Work card, shown via `<picture>`. Cut from that repo's `widget-preview.yml` render `banner-legal-light.png` by `python tools/make_live_activity.py <png>` (needs Pillow). Keep each image under 150 KB.
- `robots.txt`, `sitemap.xml`: for https://arcusconsultllc.com/. Add any new public page to the sitemap.
- `CNAME`: custom domain for GitHub Pages.
- `check.py`: run `python check.py` before every commit (stdlib only).

## Rules
- No outside requests of any kind: no analytics, cookies, storage, web fonts, CDNs, embeds, images from other sites or forms. Images are self-hosted files in `img/` only. Fonts are system stacks. A strict Content-Security-Policy meta tag enforces this in the browser.
- The only links out are plain `<a>` links to https://wishootinghours.com and its App Store page.
- The footer says "This site uses no cookies and no tracking." Keep it true: if anything above changes, remove that line.
- Contact is the email address as plain text. No phone, street address, form or personal name.
- Don't mention Android or Google Play until the Play app is live.

`check.py` fails on any `http(s)://` in a `src`, `href`, `url(` or `@import` other than those two links (and the page's own canonical URL), on any form, iframe, embed or external script, on any image that isn't a `/img/` file on this site (or lacks alt, width, height and `loading="lazy"`, or is over 150 KB), on more than the one allowed inline script, and on a missing title, meta description, CSP or privacy line.

## Preview
`python -m http.server 8000` in this folder, then open http://localhost:8000. Light and dark follow the system setting.

## Deploy
Public repo https://github.com/zbrommer/arcus-site, GitHub Pages from the `main` branch root, custom domain `arcusconsultllc.com` (the `CNAME` file), "Enforce HTTPS" on. DNS: the four GitHub Pages A records on the apex and a `www` CNAME to the account's `github.io` host.
