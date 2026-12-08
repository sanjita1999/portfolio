#!/usr/bin/env python3
"""Build the public CV documents.

  Academic CV (2 pages max):        cv.html      and assets/Sanjita_Prajapati_CV.pdf
  Industry research resume (1 page): resume.html  and assets/Sanjita_Prajapati_Resume.pdf


Publications are pulled from publications.html; everything else is the curated
text below, kept short so the CV fits on two Letter pages. Contact details are
limited to the ISU email, LinkedIn, Google Scholar, GitHub and Medium.
Run:  python3 build_cv.py   (needs google-chrome for the PDFs; the HTML is written either way)
The script fails if a PDF runs past its page limit or if private details show up."""
import datetime, pathlib, re, shutil, subprocess, sys, tempfile

SITE = pathlib.Path(__file__).resolve().parent
MAX_PAGES = 2
NAME = "Sanjita Prajapati"
TITLE = "Ph.D. Student, Computer Engineering, Iowa State University"
SEEKING = "Seeking a Summer 2027 research internship. Ph.D. expected Fall 2028."
CONTACT = [("sanjitap@iastate.edu", "mailto:sanjitap@iastate.edu"),
           ("sanjita1999.github.io/portfolio", "https://sanjita1999.github.io/portfolio/"),
           ("linkedin.com/in/sanjitap", "https://www.linkedin.com/in/sanjitap/"),
           ("Google Scholar", "https://scholar.google.com/citations?user=DpHQvdkAAAAJ&hl=en"),
           ("github.com/sanjita1999", "https://github.com/sanjita1999"),
           ("medium.com/@psanjita18", "https://medium.com/@psanjita18")]
FORBIDDEN = ["gmail", "+1 ", "515", "phone", "Ames, IA 5", "—"]  # private text and em dashes must not appear

SUMMARY = ("Ph.D. researcher in trustworthy AI and multimodal learning, advised by Dr. Anuj Sharma at the Reactor Laboratory. "
           "My work covers foundation model evaluation and reliability, privacy-preserving representation learning, and physical AI "
           "with evidence-grounded generative models, tested in healthcare (clinical speech) and transportation safety. "
           "First-author papers at ML4H 2026 and AIAS+ 2026; author of a $200K Amazon Research Award proposal; 480+ citations. "
           "I also build and run production software for Iowa DOT and InTrans.")

EDUCATION = [
    ("Ph.D., Computer Engineering (Software Systems)", "Iowa State University", "Aug 2024 to Fall 2028 (expected)", "GPA 3.74/4.0. Advisor: Dr. Anuj Sharma."),
    ("B.Tech., Electrical and Electronics Engineering", "Banasthali University, Rajasthan, India", "Jul 2017 to Jun 2021", "GPA 8.2/10."),
]

EXPERIENCE = [
    ("Iowa State University, Reactor Laboratory", "Graduate Research Assistant", "Aug 2024 to present", [
        "Clinical speech AI with NIH Bridge2AI Voice: measurement validity of speech benchmarks (ML4H 2026), acoustic detectability across nine disease cohorts and cognitive signals in in-vehicle speech (AIAS+ 2026), privacy-preserving speech representations (under review).",
        "Physical AI for transportation: evaluation of generative video models on safety-critical driving scenes (under review) and physics-grounded crash simulation; proposal author for a $200K Amazon Research Award and an NSF ACCESS GPU allocation.",
        "Built and maintain production apps for Iowa DOT and InTrans (ReactorIQ, WorkzoneIQ, Winter Maintenance IQ, TrafficSignalVerse); safety monitoring scaled from 100 to 500 cameras; manage lab AWS accounts and GPU servers.",
    ]),
    ("Vaidio AI (IronYun, Inc.)", "Applied AI Research Intern", "May 2026 to Aug 2026", [
        "Production pipeline for synthetic CCTV traffic video (CARLA, NVIDIA Cosmos, Blender) generating repeatable near-miss and crash scenarios to validate near-miss detection and TTC/PET metrics.",
    ]),
    ("The Data Mine, Purdue University (Beck's Hybrids)", "Graduate Data Science Researcher", "Aug 2025 to Dec 2025", [
        "Yield and test-weight prediction from multi-year kernel, soil and environment data (mixed-effects models, XGBoost, Random Forest) for hybrid ranking.",
    ]),
    ("Indian Institute of Technology Kanpur", "Research Assistant", "Oct 2022 to Jul 2024", [
        "Real-time helmet and red-light violation detection, tracking and vehicle re-identification; evaluated VLMs (CLIP, BLIP, OWL-ViT, LLaVA-NeXT, GPT-4o) for transportation; multi-level GANs for thermal night detection.",
        "AI City Challenge Track 5 organizing committee (CVPR Workshops 2023 and 2024): data collection, 12-member annotation team, evaluation.",
    ]),
    ("Efkon India Pvt. Ltd.", "Software Engineer", "Aug 2021 to Sep 2022", [
        "Edge computer-vision pipeline on NVIDIA Jetson Xavier (DeepStream, Kafka) replacing large GPU servers at about one tenth of the cost; C++ interface to adaptive traffic-signal hardware.",
    ]),
]

FUNDING_AWARDS = [
    ("Amazon Research Awards, Build on Trainium (Responsible AI)", "2026", "$200,000 in AWS credits; proposal author (PI Prof. Anuj Sharma)."),
    ("NSF ACCESS advanced cyberinfrastructure allocation", "2025 to 2027", "2,000 GPU hours for fine-tuning vision-language models for crash detection."),
    ("Second Place, Student Poster Competition, ITS Heartland Annual Meeting", "Apr 2026", "Physics-informed neural network for smart work zone traffic simulation."),
    ("Second Place, Thomas J. Seburn Student Paper Award, Joint SDITE/MOVITE Meeting", "Apr 2025", "Evaluation of visual language models for transportation engineering."),
    ("Travel scholarships", "2026", "NIH Bridge2AI All-Hands Meeting ($2,500); N.E.W. Conference, Boston University ($1,000)."),
]

TALKS = [
    ("Talks and papers", "ML4H Symposium 2026, Sydney (paper); NIH Bridge2AI Fall All-Hands Meeting 2026, Rockville (talk); Transportation Research Board 105th Annual Meeting 2026 (talk); CTRG 2025, IIT Guwahati (paper); AIAS 2025 (paper)."),
    ("Posters", "Chen Institute Symposium AIAS+ 2026, San Francisco (two posters); ITS Heartland 2026 (second place); Joint SDITE/MOVITE 2025 (Seburn award)."),
]

SERVICE = [
    ("Peer review", "ICLR 2026, MLHC 2026, ML4H 2026, AIAS 2025, AIAS+ 2026, IEEE ITSC 2026, CTRG 2025."),
    ("Mentorship", "Five undergraduates at Iowa State (2024 to present); two Ph.D. and two master's students at IIT Kanpur (2022 to 2024)."),
    ("Leadership", "Transportation Student Association officer, Iowa State (2025 to 2026); AI City Challenge Track 5 organizer (2023 to 2024); co-facilitated three AI4ward bootcamps on LLMs and responsible AI (2026)."),
    ("Outreach", "3,700+ LinkedIn followers, 650,000+ impressions in the past year; technical articles on Medium; AWS Kiro and Bridge2AI ONE Voice hackathons (2026)."),
]

SKILLS = [
    ("AI / ML", "Computer vision, generative models, vision-language models, LLMs, physics-informed neural networks, clinical speech intelligence, privacy-preserving learning, model calibration, edge AI"),
    ("Frameworks", "PyTorch, TensorFlow, OpenCV, GStreamer, NVIDIA DeepStream, WavLM, Whisper, NVIDIA NeMo, CARLA, Blender, NVIDIA Cosmos, FastAPI, Docker"),
    ("Cloud and data", "AWS (EC2, EMR, Glue, Athena, Lambda, S3, SageMaker, Amplify, Cognito, Trainium), PySpark, Apache Sedona, CI/CD, distributed GPU training"),
    ("Programming", "Python, C, C++, R, SQL, React, Shell, Git, Linux server administration"),
]

# --- Publications from publications.html -------------------------------
pubs = (SITE / "publications.html").read_text(encoding="utf-8")
def clean(t): return re.sub(r'<[^>]+>', '', t).replace('&amp;', '&')
PUBS = []  # (group heading, [(names, title, venue, link, status)])
for chunk in pubs.split('<div class="pub-group"')[1:]:
    h = clean(re.search(r'<h2>(.*?)</h2>', chunk).group(1))
    items = []
    for a in re.findall(r'<article class="pub[^"]*"[^>]*>.*?</article>', chunk, re.S):
        a = re.sub(r'<details.*?</details>', '', a, flags=re.S)
        status = clean(re.search(r'class="pub-status">(.*?)</em>', a).group(1))
        title = clean(re.search(r'<h3>(.*?)</h3>', a).group(1))
        auth = re.search(r'class="authors">(.*?)</p>', a, re.S).group(1)
        auth = re.sub(r'\.\s*(Accepted;|Published\.|Under review, 2026\.|Manuscript in preparation\.|Chapter manuscript).*$', '.', clean(auth)).strip()
        auth = auth.replace(NAME, f"<b>{NAME}</b>")
        links = re.findall(r'<a href="(https?://[^"]+)"[^>]*>([^<]*)</a>', a)
        link = f' <a href="{links[0][0]}">[{links[0][1].lower()}]</a>' if links else ''
        m = re.match(r'^(.*?(?:[a-z]{2}|\)|</b>))\.\s+(?=[A-Z0-9]|arXiv)(.*)$', auth, re.S)
        names, venue = (m.group(1), m.group(2)) if m else (auth.rstrip('.'), '')
        items.append((names, title, venue, link, status))
    PUBS.append((h, items))

def cite(item):
    names, title, venue, link, status = item
    title += "" if title.endswith(("?", "!")) else "."
    if status in ("Accepted", "Under review", "In preparation"):
        venue = (venue.rstrip(".") + ". " if venue else "") + status + "."
    return f"{names}. {title} {venue}{link}"

def pub_list(groups):
    out, n = [], 0
    for h, items in groups:
        lis = "".join(f'<li>{cite(it)}</li>' for it in items)
        out.append(f'<p class="sub">{h}</p><ol start="{n + 1}">{lis}</ol>')
        n += len(items)
    return "".join(out)

def rows(items):
    return "".join(f'<div class="row"><span class="k">{k}</span><div>{v}</div></div>' for k, v in items)

def edu_rows(items):
    return "".join(f'<div class="row"><span class="k">{when}</span><div><b>{deg}</b>, {org}. {note}</div></div>' for deg, org, when, note in items)
def exp_rows(items):
    return "".join(f'<div class="row"><span class="k">{when}</span><div><b>{org}</b>, {role}<ul>{"".join(f"<li>{b}</li>" for b in bullets)}</ul></div></div>'
                   for org, role, when, bullets in items)
def award_rows(items):
    return "".join(f'<div class="row"><span class="k">{when}</span><div><b>{what}</b> {note}</div></div>' for what, when, note in items)

SCHOLAR = '<p class="note">Full record: <a href="https://scholar.google.com/citations?user=DpHQvdkAAAAJ&amp;hl=en">Google Scholar</a>. Portfolio: <a href="https://sanjita1999.github.io/portfolio/">sanjita1999.github.io/portfolio</a>.</p>'
CV_SECTIONS = [
    ("Research summary", f'<p>{SUMMARY}</p>'),
    ("Education", edu_rows(EDUCATION)),
    ("Research and industry experience", exp_rows(EXPERIENCE)),
    ("Publications", pub_list(PUBS) + SCHOLAR),
    ("Funding and awards", award_rows(FUNDING_AWARDS)),
    ("Presentations", rows(TALKS)),
    ("Service, mentorship and outreach", rows(SERVICE)),
    ("Technical skills", rows(SKILLS)),
]

# --- Industry research resume (one page) --------------------------------
RESUME_SUMMARY = ("Applied AI researcher who takes models from paper to production. Research on foundation model evaluation, "
                  "privacy-preserving speech representations and physics-grounded generative simulation; first-author papers at "
                  "ML4H 2026 and AIAS+ 2026; 480+ citations. Ships and operates production AI systems on AWS used daily by Iowa DOT and InTrans.")
RESUME_EXPERIENCE = [
    ("Iowa State University, Reactor Laboratory", "Graduate Research Assistant", "Aug 2024 to present", [
        "Built a measurement-validity framework for clinical-speech benchmarks showing protocol-only models predict diagnosis (AUROC 0.995) across 629 participants; paper at ML4H 2026, code released.",
        "Research on privacy-preserving speech embeddings and on evaluating video world models for safety-critical driving (both under review); physics-grounded crash simulation in CARLA.",
        "Built and run ReactorIQ, WorkzoneIQ, Winter Maintenance IQ and TrafficSignalVerse; scaled camera safety monitoring from 100 to 500 feeds and cut ReactorIQ speed-alert latency from about 10 s to under 1 s.",
        "Wrote the $200K Amazon Research Award proposal (AWS Trainium credits, PI Prof. Anuj Sharma) and an NSF ACCESS allocation of 2,000 GPU hours; manage lab AWS accounts and GPU servers.",
    ]),
    ("Vaidio AI (IronYun, Inc.)", "Applied AI Research Intern", "May 2026 to Aug 2026", [
        "Built a production pipeline for synthetic CCTV traffic video (CARLA, NVIDIA Cosmos, Blender) that generates repeatable near-miss and crash scenarios to validate detection and TTC/PET metrics.",
    ]),
    ("Indian Institute of Technology Kanpur", "Research Assistant", "Oct 2022 to Jul 2024", [
        "Real-time violation detection, tracking and re-identification; early benchmark of VLMs for transportation; AI City Challenge Track 5 organizer at CVPR Workshops 2023 and 2024.",
    ]),
    ("Efkon India Pvt. Ltd.", "Software Engineer", "Aug 2021 to Sep 2022", [
        "Edge computer-vision pipeline on NVIDIA Jetson Xavier (DeepStream, Kafka) replacing GPU servers at about one tenth of the cost; C++ interface to adaptive signal hardware.",
    ]),
]
RESUME_PUB_TITLES = ("Protocol Before Pathology", "Acoustic Detectability", "TrafficAtlas", "The 8th AI City Challenge")
def selected_pubs():
    items = [it for _, group in PUBS for it in group if it[1].startswith(RESUME_PUB_TITLES)]
    return "<ol>" + "".join(f'<li>{cite(it)}</li>' for it in items) + "</ol>" + SCHOLAR
RESUME_SKILLS = [
    ("AI / ML", "Vision-language and generative models, LLMs, speech foundation models (WavLM, Whisper), privacy-preserving learning, calibration, edge AI"),
    ("Tools", "Python, C++, SQL, PyTorch, OpenCV, DeepStream, CARLA, NVIDIA Cosmos, FastAPI, Docker, React, AWS (EC2, Lambda, S3, SageMaker, Trainium), PySpark"),
]
RESUME_AWARDS = [
    ("Recognition", "2nd place, ITS Heartland poster (2026) and Seburn Student Paper Award (2025). Reviewer for ICLR, MLHC, ML4H and IEEE ITSC 2026; mentor to five undergraduates."),
]
RESUME_SECTIONS = [
    ("Summary", f'<p>{RESUME_SUMMARY}</p>'),
    ("Education", edu_rows(EDUCATION)),
    ("Experience", exp_rows(RESUME_EXPERIENCE)),
    ("Selected publications", selected_pubs()),
    ("Skills and recognition", rows(RESUME_SKILLS + RESUME_AWARDS)),
]

def render(label, sections, html_name, pdf_name, max_pages):
    body = "".join(f'<section><h2>{h}</h2>{c}</section>' for h, c in sections)
    contact = " &nbsp;|&nbsp; ".join(f'<a href="{u}">{v}</a>' for v, u in CONTACT)
    updated = datetime.date.today().strftime("%B %Y")
    doc = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{NAME} {label}</title><meta name="robots" content="noindex">
<style>
@page {{ size: Letter; margin: 11mm 13mm; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; font: 9.6pt/1.27 "Times New Roman", "Liberation Serif", Times, serif; color: #000; background: #fff; }}
.sheet {{ max-width: 190mm; margin: 0 auto; }}
a {{ color: #000; text-decoration: none; }}
b {{ font-weight: bold; }}
header {{ text-align: center; padding-bottom: 6pt; border-bottom: 1.2pt solid #000; }}
h1 {{ font-size: 20pt; font-weight: bold; margin: 0; letter-spacing: .02em; }}
.title {{ margin: 2pt 0 0; font-size: 10.5pt; }}
.seeking {{ margin: 1pt 0 0; font-size: 9.5pt; font-style: italic; }}
.contact {{ margin: 3pt 0 0; font-size: 9.2pt; }}
section {{ margin-top: 5pt; }}
h2 {{ font-size: 10pt; font-weight: bold; text-transform: uppercase; letter-spacing: .08em; margin: 0 0 2pt; padding-bottom: 1pt; border-bottom: .6pt solid #000; break-after: avoid; }}
p {{ margin: 0; }}
.row {{ display: grid; grid-template-columns: 88px 1fr; gap: 0 10px; padding: 1.2pt 0; break-inside: avoid; }}
.row .k {{ font-size: 9.2pt; }}
ul {{ margin: 1pt 0 0; padding-left: 13px; }} li {{ margin: 0 0 1pt; }}
ol {{ margin: 0 0 2pt; padding-left: 20px; }} ol li {{ margin: 0 0 .8pt; }}
.sub {{ font-style: italic; margin: 1.5pt 0 .5pt; break-after: avoid; }}
.note {{ font-size: 9.2pt; }}
.bar {{ margin-top: 5pt; padding-top: 3pt; border-top: .6pt solid #000; font-size: 8.5pt; display: flex; justify-content: space-between; }}
@media screen {{ body {{ background: #e9e9e9; padding: 32px 16px; }} .sheet {{ background: #fff; padding: 13mm 14mm; box-shadow: 0 20px 50px rgba(0,0,0,.2); }} }}
</style></head>
<body><div class="sheet">
<header><h1>{NAME}</h1><p class="title">{TITLE}</p><p class="seeking">{SEEKING}</p><p class="contact">{contact}</p></header>
{body}
<p class="bar"><span>{label}, {NAME}</span><span>Public version, updated {updated}</span></p>
</div></body></html>'''
    doc = doc.replace("–", "-")  # en dashes to hyphens too
    low = doc.lower()
    bad = [w for w in FORBIDDEN if w.lower() in low]
    if bad:
        sys.exit(f"refusing to write {html_name}: found forbidden text {bad}")
    (SITE / html_name).write_text(doc, encoding="utf-8")
    print("wrote", html_name)
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chrome:
        sys.exit(f"google-chrome not found: open {html_name} in a browser and print to PDF")
    out = SITE / "assets" / pdf_name
    prof = tempfile.mkdtemp(prefix="cvchrome")  # fresh profile each run; a reused one can hang
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--no-first-run", "--password-store=basic",
                    f"--user-data-dir={prof}", f"--print-to-pdf={out}", (SITE / html_name).as_uri()], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    shutil.rmtree(prof, ignore_errors=True)
    pages = None
    info = shutil.which("pdfinfo")
    if info:
        m = re.search(r"Pages:\s+(\d+)", subprocess.run([info, str(out)], capture_output=True, text=True).stdout)
        pages = int(m.group(1)) if m else None
    print("wrote", out.relative_to(SITE), f"({pages} pages)" if pages else "")
    if pages and pages > max_pages:
        sys.exit(f"{html_name} is {pages} pages; trim the text in build_cv.py to fit {max_pages}")

render("Curriculum vitae", CV_SECTIONS, "cv.html", "Sanjita_Prajapati_CV.pdf", MAX_PAGES)
render("Research resume", RESUME_SECTIONS, "resume.html", "Sanjita_Prajapati_Resume.pdf", 1)
