"""PRD.md를 읽기 편한 PDF로 만든다.

실행: python scripts/build_pdf.py
Chrome 또는 Edge가 설치되어 있어야 한다. 결과는 docs/IndieLog-PRD.pdf.
"""
import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "PRD.md"
OUTPUT = ROOT / "docs" / "IndieLog-PRD.pdf"
BROWSERS = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)

STYLE = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Malgun Gothic", "Apple SD Gothic Neo", sans-serif; font-size: 10pt;
       line-height: 1.65; color: #1f2328; word-break: keep-all; overflow-wrap: anywhere; }
h1 { font-size: 24pt; margin: 0 0 2mm; letter-spacing: -0.5px; }
.byline { color: #656d76; font-size: 9.5pt; margin: 0 0 6mm; padding-bottom: 4mm; border-bottom: 2px solid #1f2328; }
h2 { font-size: 14.5pt; margin: 9mm 0 3mm; padding-bottom: 1.5mm; border-bottom: 1px solid #d0d7de;
     break-after: avoid; }
h3 { font-size: 11.5pt; margin: 6mm 0 2mm; break-after: avoid; }
p { margin: 0 0 2.5mm; }
ul, ol { margin: 0 0 3mm; padding-left: 5.5mm; }
li { margin-bottom: 1mm; }
strong { font-weight: 700; }
code { font-family: Consolas, monospace; font-size: 8.8pt; background: #f0f2f4; padding: 0.3mm 1.2mm; border-radius: 2px; }
a { color: #0550ae; text-decoration: none; }
table { width: 100%; border-collapse: collapse; margin: 1mm 0 4mm; font-size: 8.8pt; line-height: 1.5; }
th { background: #f0f2f4; text-align: left; font-weight: 700; }
th, td { border: 1px solid #d0d7de; padding: 1.6mm 2.2mm; vertical-align: top; }
tr { break-inside: avoid; }
.label { font-weight: 700; margin: 4mm 0 1mm; break-after: avoid; }
pre { font-family: Consolas, "Malgun Gothic", monospace; font-size: 8pt; line-height: 1.5; background: #f6f8fa;
      border: 1px solid #d0d7de; border-radius: 3px; padding: 2.5mm 3mm; margin: 1mm 0 4mm;
      white-space: pre-wrap; break-inside: avoid; }
figure { margin: 2mm 0 4mm; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 190mm; }
.pagebreak { break-after: page; }
"""


def inline(text):
    """굵게, 코드, 링크를 HTML로 바꾼다."""
    text = html.escape(text, quote=False)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    return re.sub(r"(?<![\"'>])(https?://[^\s<]+)", r'<a href="\1">\1</a>', text)


def table_to_html(rows):
    cells = [[cell.strip() for cell in row.strip().strip("|").split("|")] for row in rows]
    head, body = cells[0], cells[2:]
    out = ["<table><thead><tr>"] + [f"<th>{inline(cell)}</th>" for cell in head] + ["</tr></thead><tbody>"]
    for row in body:
        out.append("<tr>" + "".join(f"<td>{inline(cell)}</td>" for cell in row) + "</tr>")
    return "".join(out) + "</tbody></table>"


def list_to_html(lines, tag):
    items = [re.sub(r"^(\d+\.|-)\s+", "", line) for line in lines]
    return f"<{tag}>" + "".join(f"<li>{inline(item)}</li>" for item in items) + f"</{tag}>"


def take_while(lines, start, test):
    end = start
    while end < len(lines) and test(lines[end]):
        end += 1
    return lines[start:end], end


def markdown_to_html(markdown):
    lines, out, index = markdown.splitlines(), [], 0
    while index < len(lines):
        line = lines[index]
        if not line.strip():
            index += 1
        elif line.startswith("```"):
            block, index = take_while(lines, index + 1, lambda text: not text.startswith("```"))
            out.append("<pre>" + html.escape("\n".join(block), quote=False) + "</pre>")
            index += 1
        elif line.strip() == "---":
            out.append('<div class="pagebreak"></div>')
            index += 1
        elif line.startswith("!["):
            alt, path = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", line.strip()).groups()
            out.append(f'<figure><img src="{(ROOT / path).as_uri()}" alt="{html.escape(alt)}"></figure>')
            index += 1
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            out.append(f"<h{level}>{inline(line[level:].strip())}</h{level}>")
            index += 1
        elif line.startswith("|"):
            block, index = take_while(lines, index, lambda text: text.startswith("|"))
            out.append(table_to_html(block))
        elif line.startswith("- "):
            block, index = take_while(lines, index, lambda text: text.startswith("- "))
            out.append(list_to_html(block, "ul"))
        elif re.match(r"\d+\. ", line):
            block, index = take_while(lines, index, lambda text: re.match(r"\d+\. ", text))
            out.append(list_to_html(block, "ol"))
        else:
            is_label = re.fullmatch(r"\*\*[^*]+\*\*", line.strip())
            out.append(f'<p class="label">{inline(line)}</p>' if is_label else f"<p>{inline(line)}</p>")
            index += 1
    return "\n".join(out)


def build_page(markdown):
    body = markdown_to_html(markdown)
    # 제목 바로 아래 한 줄(판, 날짜)은 부제로 꾸민다.
    body = re.sub(r"(</h1>\n)<p>(.*?)</p>", r'\1<p class="byline">\2</p>', body, count=1)
    return f'<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><title>IndieLog PRD</title><style>{STYLE}</style></head><body>{body}</body></html>'


def find_browser():
    for path in BROWSERS:
        if Path(path).exists():
            return path
    sys.exit("Chrome 또는 Edge를 찾지 못했습니다.")


def main():
    OUTPUT.parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as folder:
        page = Path(folder) / "prd.html"
        page.write_text(build_page(SOURCE.read_text(encoding="utf-8")), encoding="utf-8")
        subprocess.run(
            [find_browser(), "--headless", "--disable-gpu", "--no-pdf-header-footer",
             f"--user-data-dir={Path(folder) / 'profile'}",
             f"--print-to-pdf={OUTPUT}", page.as_uri()],
            check=True, capture_output=True, timeout=120,
        )
    print(f"만들었습니다: {OUTPUT}")


if __name__ == "__main__":
    main()
