"""A small, dependency-free HTML to PDF writer, used to export resumes.

WeasyPrint needs GTK on Windows and reportlab is an extra package, so this module renders the resume itself:
it reads the text from the saved builder HTML and lays it out on A4 pages with the two standard Helvetica
fonts that every PDF reader already has. It is deliberately limited to one column of headings, paragraphs
and bullet lists, which is what the resume templates use.

Limitation: the standard fonts cover Western European text only. Characters outside Windows-1252 (for
example Bangla) are drawn as "?"; the resume builder itself stays fully Unicode.
"""

from html.parser import HTMLParser

PAGE_WIDTH = 595  # A4 in points
PAGE_HEIGHT = 842
MARGIN_X = 56
MARGIN_TOP = 56
MARGIN_BOTTOM = 56

# Glyph widths from the Adobe core font metrics, in 1/1000 em, for characters 32 to 126.
HELVETICA = [
    278, 278, 355, 556, 556, 889, 667, 191, 333, 333, 389, 584, 278, 333, 278, 278,
    556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 278, 278, 584, 584, 584, 556,
    1015, 667, 667, 722, 722, 667, 611, 778, 722, 278, 500, 667, 556, 833, 722, 778,
    667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 278, 278, 278, 469, 556,
    333, 556, 556, 500, 556, 556, 278, 556, 556, 222, 222, 500, 222, 833, 556, 556,
    556, 556, 333, 500, 278, 556, 500, 722, 500, 500, 500, 334, 260, 334, 584,
]
HELVETICA_BOLD = [
    278, 333, 474, 556, 556, 889, 722, 238, 333, 333, 389, 584, 278, 333, 278, 278,
    556, 556, 556, 556, 556, 556, 556, 556, 556, 556, 333, 333, 584, 584, 584, 611,
    975, 722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833, 722, 778,
    667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611, 333, 278, 333, 584, 556,
    333, 556, 611, 556, 611, 556, 333, 611, 611, 278, 278, 556, 278, 889, 611, 611,
    611, 611, 389, 556, 333, 611, 556, 778, 556, 556, 500, 389, 280, 389, 584,
]

# kind -> (font, size, leading, space before, space after, indent)
STYLES = {
    "h1": ("F2", 22, 27, 0, 8, 0),
    "h2": ("F2", 11.5, 15, 10, 4, 0),
    "h3": ("F2", 11, 14, 6, 2, 0),
    "p": ("F1", 10.5, 14.5, 0, 6, 0),
    "li": ("F1", 10.5, 14.5, 0, 2, 14),
}

BLOCK_TAGS = {"h1", "h2", "h3", "p", "li", "div", "section", "header", "footer", "article", "blockquote"}
SKIP_TAGS = {"script", "style", "head", "title"}


class _TextExtractor(HTMLParser):
    """Turn the resume HTML into an ordered list of (kind, text) blocks."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocks = []
        self._buf = []
        self._kind = None
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS:
            self._skip += 1
        elif tag == "br":
            self._buf.append("\n")
        elif tag in BLOCK_TAGS:
            self._flush()
            if tag in ("h1", "h2", "h3", "p", "li"):
                self._kind = tag

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        elif tag in BLOCK_TAGS:
            self._flush()

    def handle_data(self, data):
        if not self._skip:
            self._buf.append(data)

    def _flush(self):
        text = "".join(self._buf).replace("\xa0", " ")
        self._buf = []
        kind = self._kind or "p"
        self._kind = None
        for line in text.split("\n"):
            line = " ".join(line.split())
            if line:
                self.blocks.append((kind, line))


def _width(text, font, size):
    table = HELVETICA_BOLD if font == "F2" else HELVETICA
    total = 0
    for char in text:
        code = ord(char)
        total += table[code - 32] if 32 <= code <= 126 else 556
    return total * size / 1000


def _wrap(text, font, size, max_width):
    words = text.split()
    if not words:
        return []
    lines, current = [], words[0]
    for word in words[1:]:
        candidate = current + " " + word
        if _width(candidate, font, size) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def _encode(text):
    return text.encode("cp1252", "replace")


def _escape(data):
    return data.replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")


def _content_stream(pages):
    out = []
    for page in pages:
        commands = [b"BT"]
        for font, size, x, y, text in page:
            commands.append(b"/%s %.1f Tf" % (font.encode(), size))
            commands.append(b"1 0 0 1 %.1f %.1f Tm" % (x, y))
            commands.append(b"(" + _escape(_encode(text)) + b") Tj")
        commands.append(b"ET")
        out.append(b"\n".join(commands))
    return out


def render_pdf(blocks):
    """Lay the blocks out on A4 pages and return the PDF file as bytes."""
    usable_width = PAGE_WIDTH - 2 * MARGIN_X
    pages, page = [], []
    y = PAGE_HEIGHT - MARGIN_TOP

    for kind, text in blocks:
        font, size, leading, before, after, indent = STYLES.get(kind, STYLES["p"])
        y -= before
        lines = _wrap(text, font, size, usable_width - indent)
        for index, line in enumerate(lines):
            if y - leading < MARGIN_BOTTOM:
                pages.append(page)
                page = []
                y = PAGE_HEIGHT - MARGIN_TOP
            y -= leading
            label = f"\u2022 {line}" if kind == "li" and index == 0 else (f"  {line}" if kind == "li" else line)
            page.append((font, size, MARGIN_X + indent, y, label))
        y -= after

    if page or not pages:
        pages.append(page)
    return _build_pdf(_content_stream(pages))


def _build_pdf(streams):
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,  # pages object, needs the kid list
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ]
    kids = []
    for index, stream in enumerate(streams):
        page_number = 5 + index * 2
        content_number = page_number + 1
        kids.append(page_number)
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_WIDTH} {PAGE_HEIGHT}] "
                f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_number} 0 R >>"
            ).encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects[1] = f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in kids)}] /Count {len(kids)} >>".encode()

    out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += b"%d 0 obj\n" % number + body + b"\nendobj\n"

    xref = len(out)
    out += b"xref\n0 %d\n" % (len(objects) + 1)
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += b"%010d 00000 n \n" % offset
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, xref)
    return bytes(out)


def html_to_pdf(html):
    """Convert resume builder HTML to PDF bytes."""
    parser = _TextExtractor()
    parser.feed(html or "")
    parser.close()
    blocks = parser.blocks or [("p", "This resume is empty.")]
    return render_pdf(blocks)
