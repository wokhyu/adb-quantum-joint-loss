"""Render the whole prototype repository into one PDF ("prototype package").

The PDF contains a file manifest with SHA-256 hashes, the README, environment specification, sample results
(tables and figures) and the full source code with line numbers. It is a printable copy of the GitHub
repository for submission portals that do not accept ZIP archives.

Usage: python scripts/build_package.py [output.pdf]   (default: submission/Pig4_prototype_package.pdf)
Needs Google Chrome or Microsoft Edge for the PDF export, like scripts/build_report.py.
"""
from __future__ import annotations

import hashlib
import html
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_report import CSS, convert  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPO_URL = "https://github.com/wokhyu/adb-quantum-joint-loss"

SECTIONS = [
    ("Source code: model, baselines, quantum and tensor-network engines", "src/"),
    ("Source code: experiment and build scripts", "scripts/"),
    ("Source code: tests", "tests/"),
    ("Source code: presentation build", "deck/"),
]
CODE_EXT = {".py", ".js", ".json", ".txt"}
DATA_FILES = {"deck/deck_data.json"}  # listed in the manifest, printed in full only if small

PACKAGE_CSS = """
h2.part { page-break-before: always; }
h3.file { font-family: Consolas, monospace; font-size: 10pt; margin-top: 12pt; background: #eef2f8;
          padding: 3pt 5pt; border-left: 3px solid #12305a; }
pre.code { font-family: Consolas, monospace; font-size: 7.4pt; line-height: 1.32; margin: 0 0 8pt;
           white-space: pre-wrap; word-break: break-all; border: 1px solid #e3e7ee; padding: 3pt 4pt; }
pre.code .ln { color: #9aa3b0; display: inline-block; width: 3.2em; text-align: right; margin-right: 0.8em;
               user-select: none; }
table.manifest td { font-family: Consolas, monospace; font-size: 7.6pt; }
table.manifest td:first-child { text-align: left; }
.meta td { text-align: left; font-size: 9.5pt; }
.meta td:first-child { width: 28%; color: #333; }
"""


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


def tracked_files() -> list[str]:
    return [f for f in git("ls-files").splitlines() if f]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_block(text: str) -> str:
    lines = text.rstrip("\n").split("\n")
    rows = (f'<span class="ln">{n}</span>{html.escape(line, quote=False)}' for n, line in enumerate(lines, 1))
    return '<pre class="code">' + "\n".join(rows) + "</pre>"


def anchor(path: str) -> str:
    return "f-" + path.replace("/", "-").replace(".", "-")


def manifest(files: list[str], printed: set[str]) -> str:
    rows = []
    for f in files:
        p = ROOT / f
        size = p.stat().st_size
        where = f'<a href="#{anchor(f)}">printed</a>' if f in printed else "in repository"
        rows.append(f"<tr><td>{html.escape(f)}</td><td>{size:,}</td><td>{sha256(p)[:16]}</td><td>{where}</td></tr>")
    head = "<tr><th>File</th><th>Bytes</th><th>SHA-256 (first 16 hex)</th><th>In this PDF</th></tr>"
    return f'<table class="manifest">{head}{"".join(rows)}</table>'


def build(out_pdf: Path) -> Path:
    files = tracked_files()
    commit = git("rev-parse", "HEAD")
    date = git("log", "-1", "--format=%cd", "--date=format:%Y-%m-%d %H:%M %z")
    dirty = bool(git("status", "--porcelain", "--untracked-files=no"))

    code_files = {prefix: [f for f in files if f.startswith(prefix) and Path(f).suffix in CODE_EXT
                           and (f not in DATA_FILES or (ROOT / f).stat().st_size < 20_000)]
                  for _, prefix in SECTIONS}
    printed = {f for fs in code_files.values() for f in fs} | {"README.md", "requirements.txt",
                                                               "results/tables.md", "results/aer_demo.md"}

    parts = [
        "<h1>Prototype package: joint-loss modelling with tensor networks and quantum amplitude estimation</h1>",
        '<div class="subtitle">ADB Quantum Innovation Challenge, Phase 1. Team Pig4</div>',
        '<table class="meta">'
        f'<tr><td>Repository</td><td><a href="{REPO_URL}">{REPO_URL}</a></td></tr>'
        f"<tr><td>Commit</td><td><code>{commit}</code>{' (with uncommitted changes)' if dirty else ''}</td></tr>"
        f"<tr><td>Commit date</td><td>{date}</td></tr>"
        f"<tr><td>Files</td><td>{len(files)} tracked files; {len(printed)} printed in full below</td></tr>"
        "</table>",
        "<p>This PDF is a complete printed copy of the prototype repository at the commit above: the README "
        "(setup and run instructions), environment specification, sample results and every source file with "
        "line numbers. Binary or bulky files (figures, JSON result data, the proposal and deck) are listed in "
        "the manifest with their SHA-256 hashes; the figures are reproduced in the results section. The "
        "hashes let a reviewer check that this copy matches the GitHub repository "
        "(<code>sha256sum &lt;file&gt;</code> or <code>Get-FileHash &lt;file&gt;</code>).</p>",
        "<h2>Contents</h2><ol>"
        '<li><a href="#manifest">File manifest</a></li>'
        '<li><a href="#readme">README: setup, execution, hardware and simulators, AI disclosure</a></li>'
        '<li><a href="#env">Environment and dependencies</a></li>'
        '<li><a href="#results">Sample results</a></li>'
        + "".join(f'<li><a href="#{anchor(prefix)}">{html.escape(title)}</a></li>' for title, prefix in SECTIONS)
        + "</ol>",
        '<h2 class="part" id="manifest">1. File manifest</h2>',
        manifest(files, printed),
        '<h2 class="part" id="readme">2. README</h2>',
        f'<h3 class="file" id="{anchor("README.md")}">README.md</h3>',
        convert((ROOT / "README.md").read_text(encoding="utf-8")).replace("<h1>", "<h3>").replace("</h1>", "</h3>"),
        '<h2 class="part" id="env">3. Environment and dependencies</h2>',
        f'<h3 class="file" id="{anchor("requirements.txt")}">requirements.txt</h3>',
        code_block((ROOT / "requirements.txt").read_text(encoding="utf-8")),
        "<p>Tested with Python 3.11.9 on Windows 11 (CPU only). No GPU, quantum hardware account or API key "
        "is needed. Quantum circuits run on Qiskit <code>Statevector</code> and Qiskit Aer "
        "<code>AerSimulator</code> (noiseless, shot-based).</p>",
        '<h2 class="part" id="results">4. Sample results</h2>',
        "<p>Produced by the scripts in section 5 and committed under <code>results/</code>.</p>",
        f'<h3 class="file" id="{anchor("results/tables.md")}">results/tables.md</h3>',
        convert((ROOT / "results/tables.md").read_text(encoding="utf-8")),
        f'<h3 class="file" id="{anchor("results/aer_demo.md")}">results/aer_demo.md</h3>',
        convert((ROOT / "results/aer_demo.md").read_text(encoding="utf-8")),
        '<h3 class="file">results/*.png</h3>',
    ]
    for png in sorted(f for f in files if f.startswith("results/") and f.endswith(".png")):
        src = (ROOT / png).resolve().as_uri()
        parts.append(f'<figure><img src="{src}"><figcaption><code>{html.escape(png)}</code></figcaption></figure>')

    for k, (title, prefix) in enumerate(SECTIONS, 5):
        parts.append(f'<h2 class="part" id="{anchor(prefix)}">{k}. {html.escape(title)}</h2>')
        for f in code_files[prefix]:
            parts.append(f'<h3 class="file" id="{anchor(f)}">{html.escape(f)}</h3>')
            parts.append(code_block((ROOT / f).read_text(encoding="utf-8")))

    title = "Pig4 prototype package"
    page = (f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title>"
            f"<style>{CSS}{PACKAGE_CSS}</style></head><body>{''.join(parts)}</body></html>")
    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    out_html = out_pdf.with_suffix(".html")
    out_html.write_text(page, encoding="utf-8")

    browsers = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                "/usr/bin/google-chrome", "/usr/bin/chromium"]
    exe = next((b for b in browsers if Path(b).exists()), None)
    if exe is None:
        print(f"No Chrome/Edge found; open {out_html.name} and print to PDF.")
        return out_html
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--allow-file-access-from-files",
                    f"--print-to-pdf={out_pdf}", out_html.resolve().as_uri()], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
    out_html.unlink()
    return out_pdf


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "submission" / "Pig4_prototype_package.pdf"
    pdf = build(out.resolve())
    try:
        print(f"wrote {pdf.relative_to(ROOT).as_posix()}")
    except ValueError:
        print("wrote", pdf.name)


if __name__ == "__main__":
    main()
