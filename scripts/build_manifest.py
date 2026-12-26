"""Builds the _site folder that GitHub Pages publishes.

It scans every .html file in papers/, reads the paper details from the file,
writes _site/papers.json, and copies index.html and papers/ into _site.
Run automatically by .github/workflows/deploy.yml. No manual step needed.
"""
import json
import re
import shutil
from pathlib import Path

root = Path(__file__).resolve().parent.parent
site = root / "_site"
if site.exists():
    shutil.rmtree(site)
site.mkdir()

papers = []
# Folder layout (files stay where they are in the repo, nothing to move):
#   papers/*.html              -> Maths folder
#   papers/must-do/*.html      -> Maths > Must Do Test folder
#   papers/all-subject/*.html  -> All Subject folder (full 3-subject, 3-hour tests)
files = [(f, "") for f in sorted((root / "papers").glob("*.html"))]
files += [(f, "must-do") for f in sorted((root / "papers" / "must-do").glob("*.html"))]
files += [(f, "all-subject") for f in sorted((root / "papers" / "all-subject").glob("*.html"))]
for f, group in files:
    t = f.read_text(encoding="utf-8")

    def g(pat, cast=str, default=None):
        m = re.search(pat, t)
        return cast(m.group(1)) if m else default

    questions = len(re.findall(r"\{n:\d+,", t))
    plus = g(r"\bplus:\s*(\d+)", int, 4)
    title = g(r"\btitle:'([^']*)'") or g(r"<title>(.*?)</title>") or f.stem
    ch = re.search(r"Chapter\s+(\d+)", title)
    papers.append({
        "file": "papers/" + (group + "/" if group else "") + f.name,
        "group": group,
        "id": g(r"\bid:'([^']*)'") or f.stem,
        "title": title,
        "series": g(r"\bseries:'([^']*)'", str, ""),
        "subject": g(r"\bsubject:'([^']*)'", str, ""),
        "minutes": g(r"\bdurationMin:\s*(\d+)", int, 60),
        "questions": questions,
        "marks": questions * plus,
        "_order": int(ch.group(1)) if ch else 9999,
        "_nat": [int(x) for x in re.findall(r"\d+", title)],
    })

papers.sort(key=lambda p: (p["_order"], p["_nat"], p["title"]))
for p in papers:
    del p["_order"], p["_nat"]

(site / "papers.json").write_text(json.dumps(papers, indent=2), encoding="utf-8")
shutil.copy(root / "index.html", site / "index.html")
shutil.copytree(root / "papers", site / "papers")
# Each paper's "All papers" link goes back to the folder it lives in.
for sub, link in (("", "../index.html#maths"), ("must-do", "../../index.html#must-do"), ("all-subject", "../../index.html#all-subject")):
    for f in (site / "papers" / sub).glob("*.html"):
        f.write_text(f.read_text(encoding="utf-8").replace('href="../index.html"', 'href="%s"' % link), encoding="utf-8")
# One favicon for the whole site: replace favicon.png in the repo root to change it everywhere.
import re
if (root / "favicon.png").exists():
    shutil.copy(root / "favicon.png", site / "favicon.png")
    for f, prefix in [(site / "index.html", "")] + [(g, "../" * (len(g.relative_to(site).parts) - 1)) for g in (site / "papers").rglob("*.html")]:
        t = f.read_text(encoding="utf-8")
        t = re.sub(r'<link[^>]*rel="(?:shortcut )?icon"[^>]*>', '', t)
        t = t.replace("</head>", '<link rel="icon" type="image/png" href="%sfavicon.png?v=2"></head>' % prefix, 1)
        f.write_text(t, encoding="utf-8")
(site / ".nojekyll").write_text("")
print("Listed %d paper(s):" % len(papers))
for p in papers:
    print(" -", p["file"], "|", p["title"])
