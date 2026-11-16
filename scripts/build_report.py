"""Render report/proposal.md to report/proposal.html and report/proposal.pdf (Chrome headless).

Supports a small Markdown subset: #/##/### headings, fenced code blocks, paragraphs, '- ', '* ' and '1. ' lists, pipe tables,
images ![caption](path), **bold**, *italic*, `code`, [text](url), and {{include results/tables.md#Table X}}.
"""
from __future__ import annotations

import html
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "report"

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'Cambria', 'Georgia', serif; font-size: 10.5pt; line-height: 1.42; color: #111; }
h1 { font-size: 19pt; text-align: center; margin: 0 0 4pt; color: #12305a; }
.subtitle { text-align: center; color: #444; margin-bottom: 14pt; }
h2 { font-size: 13.5pt; color: #12305a; border-bottom: 1px solid #c9d3e0; padding-bottom: 2pt; margin-top: 16pt; }
h3 { font-size: 11.5pt; color: #12305a; margin-top: 11pt; margin-bottom: 4pt; }
p { margin: 4pt 0 6pt; text-align: justify; }
table { border-collapse: collapse; margin: 6pt 0 8pt; font-size: 8.6pt; width: 100%; page-break-inside: avoid; }
th, td { border: 1px solid #c9d3e0; padding: 2.5pt 4pt; text-align: right; }
th { background: #eef2f8; text-align: center; }
td:first-child, td:nth-child(2) { text-align: left; }
figure { margin: 8pt 0; text-align: center; page-break-inside: avoid; }
figure img { max-width: 100%; }
figcaption { font-size: 9pt; color: #333; margin-top: 3pt; }
code { font-family: Consolas, monospace; font-size: 9pt; background: #f3f4f6; padding: 0 2pt; }
ul, ol { margin: 3pt 0 6pt 16pt; padding-left: 8pt; }
li { margin: 1.5pt 0; }
.box { border-left: 3px solid #12305a; background: #f5f8fc; padding: 5pt 8pt; margin: 6pt 0; }
a { color: #1d4ed8; text-decoration: none; }
pre.block { font-family: Consolas, monospace; font-size: 8.5pt; background: #f3f4f6; padding: 4pt 6pt;
            white-space: pre-wrap; page-break-inside: avoid; }
"""


def inline(s: str) -> str:
    s = html.escape(s, quote=False)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![*\w])\*([^*]+)\*(?!\w)", r"<i>\1</i>", s)
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', s)
    return s


def include(directive: str) -> list[str]:
    path, _, section = directive.partition("#")
    text = (ROOT / path.strip()).read_text(encoding="utf-8").splitlines()
    if not section:
        return text
    out, on = [], False
    for line in text:
        if line.startswith("## "):
            on = line[3:].strip().startswith(section.strip())
            if on and line[3:].strip().startswith("Table"):
                out.append(f"**{line[3:].strip()}**")
                out.append("")
            continue
        if on:
            out.append(line)
    return out


def convert(md: str) -> str:
    lines = []
    for line in md.splitlines():
        m = re.match(r"\{\{include (.+)\}\}", line.strip())
        lines.extend(include(m.group(1)) if m else [line])
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("```"):
            i += 1
            block = []
            while i < len(lines) and not lines[i].strip().startswith("```"):
                block.append(html.escape(lines[i], quote=False))
                i += 1
            out.append('<pre class="block">' + "\n".join(block) + "</pre>")
        elif s.startswith("# "):
            out.append(f"<h1>{inline(s[2:])}</h1>")
        elif s.startswith("## "):
            out.append(f"<h2>{inline(s[3:])}</h2>")
        elif s.startswith("### "):
            out.append(f"<h3>{inline(s[4:])}</h3>")
        elif s.startswith(":::subtitle"):
            out.append(f'<div class="subtitle">{inline(s[11:].strip())}</div>')
        elif s.startswith(":::box"):
            out.append(f'<div class="box">{inline(s[6:].strip())}</div>')
        elif s.startswith("!["):
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
            src = (ROOT / m.group(2)).resolve().as_uri()
            out.append(f'<figure><img src="{src}"><figcaption>{inline(m.group(1))}</figcaption></figure>')
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
            body = [c for c in cells[1:] if not all(re.fullmatch(r":?-{2,}:?", x) for x in c)]
            t = "<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in cells[0]) + "</tr>"
            for r in body:
                t += "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>"
            out.append(t + "</table>")
            continue
        elif re.match(r"^(- |\* |\d+\. )", s):
            ordered = bool(re.match(r"^\d+\. ", s))
            tag = "ol" if ordered else "ul"
            items = []
            while i < len(lines) and re.match(r"^(- |\* |\d+\. )", lines[i].strip()):
                item = re.sub(r"^(- |\* |\d+\. )", "", lines[i].strip())
                i += 1
                while i < len(lines) and lines[i].startswith("  ") and lines[i].strip() and \
                        not re.match(r"^(- |\* |\d+\. )", lines[i].strip()):
                    item += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline(item)}</li>")
            out.append(f"<{tag}>" + "".join(items) + f"</{tag}>")
            continue
        else:
            para = [s]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|\||!\[|- |\* |\d+\. |:::|\{\{|```)", lines[i].strip()):
                para.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(para))}</p>")
            continue
        i += 1
    return "\n".join(out)


def main():
    src = REPORT / "proposal.md"
    body = convert(src.read_text(encoding="utf-8"))
    title = "Tensor networks and quantum amplitude estimation for joint catastrophe loss"
    page = f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>"
    out_html = REPORT / "proposal.html"
    out_html.write_text(page, encoding="utf-8")
    browsers = [shutil.which("chrome"), r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]
    exe = next((b for b in browsers if b and Path(b).exists()), None)
    if exe is None:
        print("No Chrome/Edge found; open report/proposal.html and print to PDF.")
        return
    pdf = REPORT / "proposal.pdf"
    subprocess.run([exe, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", out_html.resolve().as_uri()], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    print(f"wrote {pdf.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    sys.exit(main())
