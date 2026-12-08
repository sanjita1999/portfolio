#!/usr/bin/env python3
"""Build the blog.

Write a post as a Markdown file in blog/posts/ (copy blog/posts/_template.md),
then run:

    python3 build_blog.py

This creates one page per post in blog/, rebuilds blog.html (the list of
posts) and refreshes the "Latest writing" cards on the home page.
Files in blog/posts/ whose names start with "_" are skipped.

Posts can also be .html files (the imported Medium posts are), using the same
front matter at the top. Only the Python standard library is needed.
"""
import html
import pathlib
import re
from datetime import date

SITE = pathlib.Path(__file__).resolve().parent
POSTS = SITE / "blog" / "posts"
OUT = SITE / "blog"
WORDS_PER_MIN = 220

# LinkedIn newsletter. Put the newsletter's LinkedIn address here to show a
# "Subscribe" button on the blog page; leave it empty to hide the button.
NEWSLETTER_NAME = "My LinkedIn newsletter"
NEWSLETTER_URL = ""


# ---------------------------------------------------------------- front matter
def read_post(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        raise SystemExit(f"{path.name}: must start with a --- front matter block")
    _, head, body = text.split("---", 2)
    meta = {}
    for line in head.strip().splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            meta[key.strip().lower()] = value.strip()
    for key in ("title", "date"):
        if not meta.get(key):
            raise SystemExit(f"{path.name}: front matter needs '{key}:'")
    meta["date"] = date.fromisoformat(meta["date"])
    meta["tags"] = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    meta["slug"] = meta.get("slug") or path.stem
    meta["kind"] = meta.get("kind", "post").lower()
    if meta["kind"] == "newsletter":
        meta["tags"] = ["Newsletter"] + [t for t in meta["tags"] if t.lower() != "newsletter"]
    if meta.get("cover") and not (SITE / meta["cover"]).exists():
        print(f"warning: {path.name}: cover image {meta['cover']} not found, showing no cover")
        meta["cover"] = ""
    body = body.strip("\n")
    meta["html"] = markdown(body) if path.suffix == ".md" else body
    # A newsletter issue with a link and no body is just a card pointing at LinkedIn.
    meta["external"] = meta.get("link") if (meta.get("link") and not meta["html"].strip()) else ""
    words = len(re.sub(r"<[^>]+>", " ", meta["html"]).split())
    meta["minutes"] = max(1, round(words / WORDS_PER_MIN))
    if not meta.get("summary"):
        first = re.search(r"<p>(.*?)</p>", meta["html"], re.S)
        plain = html.unescape(re.sub(r"<[^>]+>", "", first.group(1))) if first else ""
        meta["summary"] = plain if len(plain) <= 180 else plain[:177].rsplit(" ", 1)[0] + "…"
    return meta


# ---------------------------------------------------------------- markdown
def inline(text):
    """Bold, italic, inline code, links and images inside one line."""
    codes = []
    def keep(m):
        codes.append("<code>" + html.escape(m.group(1)) + "</code>")
        return f"\x00{len(codes) - 1}\x00"
    text = re.sub(r"`([^`]+)`", keep, text)
    text = html.escape(text, quote=False)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", r'<img src="\2" alt="\1" loading="lazy">', text)
    def link(m):
        label, url = m.group(1), m.group(2)
        ext = url.startswith(("http://", "https://"))
        extra = ' target="_blank" rel="noopener"' if ext else ""
        return f'<a href="{url}"{extra}>{label}</a>'
    text = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", text)
    text = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"<em>\1</em>", text)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def markdown(src):
    """A small Markdown subset: headings, paragraphs, lists, quotes,
    fenced code, images with captions, horizontal rules."""
    lines = src.splitlines()
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            lang = s[3:].strip()
            i += 1
            code = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                code.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>" + html.escape("\n".join(code)) + "</code></pre>")
            continue
        m = re.match(r"(#{1,4})\s+(.*)", s)
        if m:
            level = min(len(m.group(1)) + 1, 4)  # "#" becomes <h2>: the page title is the <h1>
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1
            continue
        if re.fullmatch(r"(-{3,}|\*{3,})", s):
            out.append("<hr>")
            i += 1
            continue
        m = re.fullmatch(r"!\[([^\]]*)\]\(([^)\s]+)\)", s)
        if m:
            alt = html.escape(m.group(1))
            cap = f"<figcaption>{alt}</figcaption>" if alt else ""
            out.append(f'<figure><img src="{m.group(2)}" alt="{alt}" loading="lazy">{cap}</figure>')
            i += 1
            continue
        if s.startswith(">"):
            quote = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote.append(lines[i].strip()[1:].strip())
                i += 1
            out.append("<blockquote>" + markdown("\n".join(quote)) + "</blockquote>")
            continue
        if re.match(r"([-*+]|\d+[.)])\s+", s):
            ordered = bool(re.match(r"\d", s))
            tag = "ol" if ordered else "ul"
            items = []
            while i < len(lines) and re.match(r"\s*([-*+]|\d+[.)])\s+", lines[i]):
                items.append(re.sub(r"\s*([-*+]|\d+[.)])\s+", "", lines[i], count=1))
                i += 1
                while i < len(lines) and lines[i].startswith(("  ", "\t")) and lines[i].strip():
                    items[-1] += " " + lines[i].strip()
                    i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(x)}</li>" for x in items) + f"</{tag}>")
            continue
        para = []
        while i < len(lines) and lines[i].strip() and not re.match(
                r"\s*(#{1,4}\s|```|>|[-*+]\s|\d+[.)]\s|!\[)", lines[i]):
            para.append(lines[i].strip())
            i += 1
        if not para:  # a line the rules above did not take
            para.append(s)
            i += 1
        out.append("<p>" + inline(" ".join(para)) + "</p>")
    return "\n".join(out)


# ---------------------------------------------------------------- page shell
def shell_parts():
    """Header and footer come from index.html, so nav changes reach the blog."""
    page = (SITE / "index.html").read_text(encoding="utf-8")
    top, rest = page.split('<main id="main">', 1)
    bottom = rest.split("</main>", 1)[1]
    return top, bottom


def fix_paths(chunk, depth):
    if depth == 0:
        return chunk
    pre = "../" * depth
    return re.sub(r'(href|src)="(?!https?:|mailto:|#|/|\.\./|data:)([^"]*)"',
                  lambda m: f'{m.group(1)}="{pre}{m.group(2)}"', chunk)


SITE_URL = "https://sanjita1999.github.io/portfolio/"


def page(title, desc, main, depth, current, image=None, url=""):
    top, bottom = shell_parts()
    top = top.replace(' aria-current="page"', "")
    top = top.replace(f'<a href="{current}">', f'<a href="{current}" aria-current="page">', 1)
    top = re.sub(r"<title>.*?</title>", f"<title>{html.escape(title)}</title>", top, flags=re.S)
    top = re.sub(r'(<meta (?:name="description"|property="og:description") content=")[^"]*"',
                 lambda m: m.group(1) + html.escape(desc) + '"', top)
    top = re.sub(r'(<meta property="og:title" content=")[^"]*"',
                 lambda m: m.group(1) + html.escape(title) + '"', top)
    if image:  # image is a site-root path; social cards need an absolute URL
        top = re.sub(r'(<meta property="og:image" content=")[^"]*"',
                     lambda m: m.group(1) + SITE_URL + image + '"', top)
    top = re.sub(r'(<link rel="canonical" href=")[^"]*"', lambda m: m.group(1) + SITE_URL + url + '"', top)
    top = re.sub(r'(<meta property="og:url" content=")[^"]*"', lambda m: m.group(1) + SITE_URL + url + '"', top)
    return fix_paths(top, depth) + '<main id="main">\n' + main + "\n</main>" + fix_paths(bottom, depth)


# ---------------------------------------------------------------- pieces
ARROW = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M5 12h14M13 6l6 6-6 6"/></svg>'


def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def nice_date(d):
    return d.strftime("%b %-d, %Y")


def card(p, prefix="", feature=False):
    cover = (f'<div class="card-media"><img src="{prefix}{html.escape(p["cover"])}" alt="" loading="lazy"></div>'
             if p.get("cover") else
             '<div class="card-media plain" style="background: var(--accent-soft); color: var(--accent)">'
             '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.4" aria-hidden="true">'
             '<path d="M4 20h4L19 9l-4-4L4 16v4zM14 6l4 4"/></svg></div>')
    tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in p["tags"][:2])
    cats = " ".join(slug(t) for t in p["tags"])
    cls = "card post-card reveal" + (" feature" if feature else "")
    href = html.escape(p["external"]) if p["external"] else f'{prefix}blog/{p["slug"]}.html'
    ext = ' target="_blank" rel="noopener"' if p["external"] else ""
    verb = "Read on LinkedIn ↗" if p["external"] else "Read"
    return f'''        <a class="{cls}" href="{href}"{ext} data-cat="{cats}">
          {cover}
          <div class="card-body">
            <div class="card-meta"><div class="tags">{tags}</div><span class="eyebrow">{p["minutes"]} min read</span></div>
            <h3>{html.escape(p["title"])}</h3>
            <p>{html.escape(p["summary"])}</p>
            <span class="card-link"><time datetime="{p["date"].isoformat()}">{nice_date(p["date"])}</time> · {verb} {ARROW}</span>
          </div>
        </a>'''


def post_page(p, newer, older):
    tags = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in p["tags"])
    original = (f' · <a href="{html.escape(p["original"])}" target="_blank" rel="noopener">Originally on Medium</a>'
                if p.get("original") else "")
    cover = (f'<figure class="post-cover"><img src="../{html.escape(p["cover"])}" alt=""></figure>'
             if p.get("cover") and p.get("show_cover", "yes") != "no" else "")
    nav = []
    for label, q in (("Newer", newer), ("Older", older)):
        if q:
            nav.append(f'<a class="next-cs" href="{q["slug"]}.html"><div><span class="eyebrow">{label} post</span>'
                       f'<h3>{html.escape(q["title"])}</h3></div>{ARROW}</a>')
    main = f'''  <article>
  <section class="cs-hero post-hero">
    <div class="wrap narrow">
      <a class="back" href="../blog.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M19 12H5M11 18l-6-6 6-6"/></svg>All posts</a>
      <div class="tags" style="margin-top:18px">{tags}</div>
      <h1>{html.escape(p["title"])}</h1>
      <p class="post-meta"><time datetime="{p["date"].isoformat()}">{nice_date(p["date"])}</time> · {p["minutes"]} min read{original}</p>
      {cover}
    </div>
  </section>
  <section class="section" style="padding-top: 24px">
    <div class="wrap narrow">
      <div class="post-body">
{p["html"]}
      </div>
      <div class="post-nav">{"".join(nav)}</div>
    </div>
  </section>
  </article>'''
    image = p["cover"] if p.get("cover") else None
    return page(f'{p["title"]} — Sanjita Prajapati', p["summary"], main, 1, "blog.html", image, f'blog/{p["slug"]}.html')


def index_page(posts):
    tags = sorted({t for p in posts for t in p["tags"]}, key=str.lower)
    filters = '<button class="filter" type="button" data-filter="all" aria-pressed="true">All</button>' + "".join(
        f'<button class="filter" type="button" data-filter="{slug(t)}" aria-pressed="false">{html.escape(t)}</button>'
        for t in tags)
    cards = "\n".join(card(p, feature=(i == 0)) for i, p in enumerate(posts))
    issues = sum(1 for p in posts if p["kind"] == "newsletter")
    sub = (f'<a class="btn btn-primary" href="{html.escape(NEWSLETTER_URL)}" target="_blank" rel="noopener">Subscribe on LinkedIn</a>'
           if NEWSLETTER_URL else "")
    banner = f'''
      <div class="newsletter reveal">
        <div><span class="eyebrow">Newsletter</span><h2>{html.escape(NEWSLETTER_NAME)}</h2>
        <p>Issues are published on LinkedIn and listed here alongside the blog. {issues} issue{"s" if issues != 1 else ""} so far.</p></div>
        <div class="hero-cta">{sub}<button class="btn btn-ghost filter" type="button" data-filter="newsletter" aria-pressed="false">Show issues</button></div>
      </div>''' if (issues or NEWSLETTER_URL) else ""
    main = f'''  <section class="cs-hero">
    <div class="wrap">
      <span class="eyebrow">Research notes &amp; technical blog</span>
      <h1>Notes from the lab and the terminal.</h1>
      <p class="lead">Tutorials and write-ups on computer vision, video pipelines, cloud deployment and research. {len(posts)} posts so far.</p>
    </div>
  </section>
  <section class="section" style="padding-top: 8px">
    <div class="wrap">
{banner}
      <div class="filters" role="group" aria-label="Filter posts by topic">{filters}</div>
      <div class="cards three">
{cards}
      </div>
    </div>
  </section>'''
    return page("Research Notes & Technical Blog — Sanjita Prajapati",
                "Research notes and technical tutorials by Sanjita Prajapati on trustworthy AI, computer vision, GStreamer and AWS.",
                main, 0, "blog.html", url="blog.html")


def update_home(posts):
    home = SITE / "index.html"
    text = home.read_text(encoding="utf-8")
    start, end = "<!-- blog:latest:start -->", "<!-- blog:latest:end -->"
    if start not in text:
        return
    cards = "\n".join(card(p) for p in posts[:3])
    block = f"{start}\n{cards}\n        {end}"
    text = re.sub(re.escape(start) + ".*?" + re.escape(end), lambda m: block, text, flags=re.S)
    home.write_text(text, encoding="utf-8")


def main():
    sources = [f for f in sorted(POSTS.glob("*")) if f.suffix in (".md", ".html") and not f.name.startswith("_")]
    posts = sorted((read_post(f) for f in sources), key=lambda p: p["date"], reverse=True)
    pages = [p for p in posts if not p["external"]]
    keep = set()
    for p in posts:
        i = pages.index(p) if p in pages else -1
        newer = pages[i - 1] if i > 0 else None
        older = pages[i + 1] if 0 <= i < len(pages) - 1 else None
        out = OUT / f'{p["slug"]}.html'
        if p["external"]:
            continue  # card only, no page
        out.write_text(post_page(p, newer, older), encoding="utf-8")
        keep.add(out.name)
        print("wrote", out.relative_to(SITE))
    for old in OUT.glob("*.html"):  # a post whose source was deleted
        if old.name not in keep:
            old.unlink()
            print("removed", old.relative_to(SITE))
    (SITE / "blog.html").write_text(index_page(posts), encoding="utf-8")
    print("wrote blog.html")
    update_home(posts)
    print("updated index.html (latest writing)")


if __name__ == "__main__":
    main()
