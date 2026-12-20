"""Static Git viewer for the web release. All source is escaped at build time."""
from html import escape
from pathlib import Path

DESCRIPTIONS = {
    'README.md': 'Setup, results, provenance and limitations',
    'SUBMISSION.md': 'Winter Hacks writeup and AI disclosure',
    'replaysafe.py': 'AWS masking, aliases, capture and replay',
    'verify.py': 'Independent checker and seeded scenarios',
    'demo.py': 'Command line example and bundle import',
    'requirements.txt': 'Pinned Powertools dependency',
    'index.html': 'Winter dispatch desk',
    'app.js': 'In-browser replay and validation',
    'style.css': 'Responsive layout',
    'run-build.py': 'Isolated Python build environment',
    'build.py': 'Checks, synthetic fixtures and Git release',
    'source_page.py': 'Source browser',
    'vercel.json': 'Hosting settings',
    'LICENSE': 'MIT license',
}


def render_source(files, head, stamp, history, score):
    assert set(files) == DESCRIPTIONS.keys()
    entries = []
    for filename, note in DESCRIPTIONS.items():
        content = escape(Path(filename).read_text())
        entries.append(f"""<details class="source-file">
          <summary><code>{filename}</code><span>{note}</span></summary>
          <div><a href="/source/{filename}.txt">Open raw file ↗</a></div>
          <pre tabindex="0">{content}</pre></details>""")
    commits = "".join(f'<li><code>{escape(row.split("|")[0][:9])}</code> '
                      f'{escape(row.split("|")[1])}<br><small>{escape(row.split("|")[2])}</small></li>'
                      for row in history.splitlines())
    intro = "".join(f"<p>{escape(p)}</p>" for p in
                    Path("SUBMISSION.md").read_text().split("## Try it")[0].strip().split("\n\n")[1:])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ReplaySafe · Public Git repository</title><link rel="stylesheet" href="/style.css">
<meta name="description" content="Read the source, clone the Git repository and reproduce the winter dispatch incident."></head>
<body><header><div class="wrap nav"><a href="/" class="brand">ReplaySafe</a>
<nav><a href="/evaluation.json">Results ↗</a><a class="outline" href="/">Open demo ↗</a></nav></div></header>
<main class="repo">
<section class="intro"><div><p class="eyebrow">Shubhaang Kataruka &nbsp; / &nbsp; Public Git repository</p>
<h1>ReplaySafe</h1><p>Reproduce a duplicate dispatch without exposing shelter contacts.</p></div>
<div class="stamp">WEB EDITION<br><b>Python · MIT license</b></div></section>
<article class="clone"><div class="title"><h2>Clone the repository</h2>
<div class="actions"><a href="/ReplaySafe.bundle" download>Git bundle</a><a class="outline" href="/ReplaySafe.zip" download>Download ZIP ↓</a></div></div>
<pre tabindex="0">git clone https://replaysafe-winter.vercel.app/git/replaysafe ReplaySafe</pre>
<div class="mono">main &nbsp; · &nbsp; {head} &nbsp; · &nbsp; {stamp}</div></article>
<div class="repo-layout"><div>
<article><div class="title"><h2>Source files</h2><span class="mini">{len(files)} files</span></div>
{''.join(entries)}</article>
<article class="story"><div class="eyebrow">AWS Winter Hacks 2026</div><h2>Why keep the retry?</h2>{intro}</article></div>
<aside>
<article class="outcome"><p class="eyebrow">Independent replay check</p>
<strong>{score['oracle_matches']} / {score['cases']}</strong><p>Seeded synthetic incidents matched.</p>
<p>{score['refusals']} contact-dependent cases refused.</p>
<a href="/evaluation.json">Inspect results ↗</a></article>
<article><h2>Run locally</h2><p>Start in the cloned folder with Python 3.12 and Git.</p>
<pre tabindex="0">python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py --export case.json
python demo.py case.json
python verify.py</pre></article>
<article class="history"><h2>Release history</h2><ul>{commits}</ul><p>The local prototype began on 17 December. This repository contains the web edition published on 20 December.</p></article>
</aside></div>
<footer>ReplaySafe &nbsp; / &nbsp; Synthetic data only<a href="/">Return to the demo ↗</a></footer>
</main></body></html>"""
