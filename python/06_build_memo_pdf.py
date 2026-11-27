"""
06_build_memo_pdf.py
Renders docs/memo.md into docs/memo.pdf as a typeset two-page memo.

Uses a print stylesheet plus a headless Chromium print, which gives far better
control over page breaks and typography than a generic markdown converter.

Run from the project root:
    python python/06_build_memo_pdf.py
"""

import re
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs" / "memo.md"
PDF = ROOT / "docs" / "memo.pdf"

md = MD.read_text()


def unwrap(text):
    """Join soft-wrapped paragraph lines before any inline parsing.

    Without this, bold or code spans that straddle a line break are never
    matched, because the inline regex runs per line.
    """
    out, buf = [], []
    special = ("#", "|", "-", "*", ">", "`")
    import re as _re
    for line in text.split("\n"):
        s_ = line.strip()
        is_list = s_.startswith(("- ", "* ")) or bool(_re.match(r"^\d+\.\s", s_))
        # An indented, non-empty line continues the list item above it.
        if (line.startswith(("  ", "\t")) and s_ and not is_list
                and out and (out[-1].strip().startswith(("- ", "* "))
                             or _re.match(r"^\d+\.\s", out[-1].strip()))):
            out[-1] = out[-1].rstrip() + " " + s_
            continue
        is_special = (not s_) or s_.startswith(special) or is_list
        if is_special:
            if buf:
                out.append(" ".join(buf))
                buf = []
            out.append(line)
        else:
            buf.append(s_)
    if buf:
        out.append(" ".join(buf))
    return "\n".join(out)


md = unwrap(md)


def md_to_html(text):
    """Small, purpose-built converter. Handles only what the memo actually uses."""
    out, in_table, in_list = [], False, False
    for raw in text.split("\n"):
        line = raw.rstrip()

        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if all(set(c) <= set("-: ") and c for c in cells):
                continue  # separator row
            if not in_table:
                out.append("<table>")
                in_table = True
                tag = "th"
            else:
                tag = "td"
            out.append("<tr>" + "".join(f"<{tag}>{inline(c)}</{tag}>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False

        m = re.match(r"^(\d+)\.\s+(.*)", line)
        if m:
            if not in_list:
                out.append("<ol>")
                in_list = "ol"
            out.append(f"<li>{inline(m.group(2))}</li>")
            continue
        if line.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = "ul"
            out.append(f"<li>{inline(line[2:])}</li>")
            continue
        if in_list and not line.startswith(("   ", "  ")):
            out.append(f"</{in_list}>")
            in_list = False

        if line.startswith("### "):
            out.append(f"<h3>{inline(line[4:])}</h3>")
        elif line.startswith("## "):
            out.append(f"<h2>{inline(line[3:])}</h2>")
        elif line.startswith("# "):
            out.append(f"<h1>{inline(line[2:])}</h1>")
        elif line.startswith("---"):
            out.append("<hr>")
        elif line.strip() == "":
            out.append("")
        else:
            out.append(f"<p>{inline(line)}</p>")

    if in_table:
        out.append("</table>")
    if in_list:
        out.append(f"</{in_list}>")

    html = "\n".join(out)
    # merge consecutive <p> lines into single paragraphs
    html = re.sub(r"</p>\n<p>", " ", html)
    return html


def inline(s):
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`(.+?)`", r"<code>\1</code>", s)
    return s


body = md_to_html(md)

DOC = f"""<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Source+Serif+4:opsz,wght@8..60,400;8..60,600&family=Barlow+Condensed:wght@600&family=IBM+Plex+Mono:wght@400&display=swap" rel="stylesheet">
<style>
@page {{ size: A4; margin: 20mm 18mm 18mm; }}
body {{ font-family:"Source Serif 4", Georgia, serif; font-size:10.2pt; line-height:1.48;
        color:#15242E; margin:0; }}
h1 {{ font-family:"Barlow Condensed", sans-serif; font-size:23pt; line-height:1.05;
      text-transform:uppercase; margin:0 0 4mm; border-bottom:2px solid #15242E;
      padding-bottom:3mm; letter-spacing:.01em; }}
h2 {{ font-family:"Barlow Condensed", sans-serif; font-size:14pt; text-transform:uppercase;
      letter-spacing:.05em; margin:7mm 0 2mm; color:#C0442B; }}
h3 {{ font-family:"Barlow Condensed", sans-serif; font-size:11pt; text-transform:uppercase;
      letter-spacing:.06em; margin:5mm 0 1.5mm; color:#4A5C63; }}
p {{ margin:0 0 2.6mm; text-align:justify; hyphens:auto; }}
strong {{ font-weight:600; }}
hr {{ border:0; border-top:1px solid #DCE2DE; margin:5mm 0; }}
ul,ol {{ margin:0 0 3mm; padding-left:5mm; }}
li {{ margin-bottom:1.4mm; }}
table {{ width:100%; border-collapse:collapse; font-size:9pt; margin:2mm 0 4mm;
         font-family:"Barlow Condensed", sans-serif; }}
th {{ background:#15242E; color:#fff; text-align:right; padding:1.6mm 2mm;
      font-weight:600; letter-spacing:.04em; font-size:9pt; }}
th:first-child {{ text-align:left; }}
td {{ text-align:right; padding:1.5mm 2mm; border-bottom:1px solid #DCE2DE;
      font-variant-numeric:tabular-nums; }}
td:first-child {{ text-align:left; }}
code {{ font-family:"IBM Plex Mono", monospace; font-size:8.6pt; background:#F1F4F1;
        padding:0 1mm; }}
/* the memo header block: To / From / Re */
body > p:nth-of-type(1) {{ font-family:"Barlow Condensed",sans-serif; font-size:10.5pt;
   background:#F1F4F1; padding:3mm 4mm; border-left:3px solid #C0442B; text-align:left; }}
h2 {{ break-after:avoid; }}
table {{ break-inside:avoid; }}
</style></head><body>{body}</body></html>"""

tmp = ROOT / "docs" / "_memo_print.html"
tmp.write_text(DOC)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page()
    pg.goto(f"file://{tmp.resolve()}")
    pg.wait_for_timeout(1200)
    pg.pdf(path=str(PDF), format="A4", print_background=True,
           margin={"top": "18mm", "bottom": "16mm", "left": "17mm", "right": "17mm"})
    b.close()

tmp.unlink()
print(f"Written: {PDF}")
