#!/usr/bin/env python3
"""Build conferences.html from conferences.md and the photo folders under
assets/img/conferences/. Run:  python3 build_conferences.py"""
import html, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_blog import page, SITE

IMG = SITE / "assets" / "img" / "conferences"
EXT = (".jpg", ".jpeg", ".png", ".webp")

def parse():
    text = (SITE / "conferences.md").read_text(encoding="utf-8")
    items = []
    for block in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, rest = block.partition("\n")
        it = {"title": title.strip()}
        for line in rest.splitlines():
            if ":" in line and not line.startswith(" "):
                k, v = line.split(":", 1); it[k.strip().lower()] = v.strip()
        it["photos"] = sorted(f for f in (IMG / it.get("folder", "_none")).glob("*") if f.suffix.lower() in EXT) if it.get("folder") else []
        items.append(it)
    return items

SMALL = {"a", "an", "and", "at", "in", "of", "on", "the", "with", "for", "to"}
KEEP = {"ml4h": "ML4H", "aias": "AIAS+", "nih": "NIH", "trb": "TRB", "its": "ITS", "iit": "IIT", "ai": "AI", "san": "San", "dc": "D.C."}
def caption(f):
    """File name to caption: 'poster-12-acoustic-detectability' -> 'Poster 12 Acoustic Detectability'."""
    words = re.sub(r"[-_]+", " ", f.stem).strip().split()
    out = []
    for i, w in enumerate(words):
        lw = w.lower()
        if lw in KEEP: out.append(KEEP[lw])
        elif i and lw in SMALL: out.append(lw)
        else: out.append(w[:1].upper() + w[1:])
    return " ".join(out)

def gallery(it):
    if not it["photos"]:
        return ""
    group = html.escape(it.get("folder", ""))
    tiles = "".join(
        f'<a class="shot" href="assets/img/conferences/{group}/{f.name}" data-lightbox="{group}" data-caption="{html.escape(caption(f))}">'
        f'<img src="assets/img/conferences/{group}/{f.name}" alt="{html.escape(caption(f))}" loading="lazy"></a>'
        for f in it["photos"])
    n = len(it["photos"])
    return f'<div class="gallery" data-count="{n}">{tiles}</div>'

def main():
    items = parse()
    rows = []
    for it in items:
        tag = html.escape(it.get("role", ""))
        cls = {"Paper": "health", "Posters": "status", "Talk": "status", "Award": "mobility"}.get(it.get("role", ""), "")
        link = f' <a class="conf-link" href="{html.escape(it["link"])}" target="_blank" rel="noopener">Event site ↗</a>' if it.get("link") else ""
        rows.append(f'''        <article class="conf reveal">
          <div class="conf-when"><time>{html.escape(it.get("date", ""))}</time><span>{html.escape(it.get("place", ""))}</span></div>
          <div class="conf-body">
            <div class="card-meta"><span class="tag {cls}">{tag}</span></div>
            <h3>{html.escape(it["title"])}</h3>
            <p>{html.escape(it.get("what", ""))}{link}</p>
            {gallery(it)}
          </div>
        </article>''')
    photos = sum(len(i["photos"]) for i in items)
    main_html = f'''  <section class="cs-hero">
    <div class="wrap">
      <span class="eyebrow">Conferences</span>
      <h1>Where I've <em>presented</em>.</h1>
      <p class="lead">Talks, posters, awards and organizing work, newest first. {len(items)} events, {photos} photos so far. Click a photo to enlarge it.</p>
    </div>
  </section>
  <section class="section" style="padding-top: 8px">
    <div class="wrap">
      <div class="confs">
{chr(10).join(rows)}
      </div>
    </div>
  </section>'''
    (SITE / "conferences.html").write_text(page("Conferences — Sanjita Prajapati",
        "Conferences where Sanjita Prajapati has presented papers, posters and talks, with photo galleries.",
        main_html, 0, "conferences.html", url="conferences.html"), encoding="utf-8")
    print(f"wrote conferences.html ({len(items)} events, {photos} photos)")

if __name__ == "__main__":
    main()
