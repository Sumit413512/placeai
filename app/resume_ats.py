"""Deterministic role targeting and source-preserving resume PDF drafts."""
from __future__ import annotations

import io
import re
from pathlib import Path
from typing import NamedTuple

from fastapi import HTTPException
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import getFont, registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app import resume_evidence

MAX_DRAFT_CHARS = 50_000
FONT_DIR = Path(__file__).parent / 'assets' / 'resume'
REGULAR = 'PlaceAIResume'
BOLD = 'PlaceAIResumeBold'
for font_name, filename in ((REGULAR, 'DejaVuSans.ttf'), (BOLD, 'DejaVuSans-Bold.ttf')):
    registerFont(TTFont(font_name, str(FONT_DIR / filename)))

SKILL_TERMS = (
    'Python', 'SQL', 'Excel', 'Power BI', 'Tableau', 'Statistics', 'Pandas', 'NumPy', 'DAX',
    'ETL', 'Data modelling', 'Data visualisation', 'Spark', 'Airflow', 'dbt', 'Snowflake',
    'PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'BigQuery', 'AWS', 'Azure', 'Google Cloud',
    'Java', 'JavaScript', 'TypeScript', 'C++', 'C#', 'Go', 'Rust', 'HTML', 'CSS', 'React',
    'Angular', 'Vue', 'Node.js', 'Next.js', 'Spring Boot', 'FastAPI', 'Django', 'Flask',
    'Git', 'Docker', 'Kubernetes', 'Terraform', 'CI/CD', 'Linux', 'APIs', 'Testing',
    'Data structures', 'Accessibility', 'Figma', 'User research', 'Machine learning',
    'PyTorch', 'TensorFlow', 'Salesforce', 'CRM', 'Lead generation', 'Negotiation',
    'Market research', 'Financial modelling', 'Accounting', 'SAP', 'Project management',
)
SKILLS_LINE = re.compile(r'^(?P<label>(?:technical )?skills)\s*:\s*(?P<items>.+)$', re.I)
SECTION = re.compile(
    r'^(education|(?:technical |core |professional )?skills|(?:work |professional |relevant )?experience|'
    r'(?:academic |personal |selected )?projects|internships?|certifications(?: and training)?|'
    r'(?:professional |career )?summary|profile|objective|(?:awards(?: (?:and|&) honors)?|honors|achievements)|'
    r'(?:volunteer experience|volunteering)|(?:positions of responsibility|leadership(?: experience)?)|'
    r'publications|languages|activities|interests|coursework):?$', re.I
)
CONTACT = re.compile(r'@|https?://|(?:linkedin|github)\.com|(?:\+?\d[\d(). -]{8,}\d)')
LEGACY_BULLET = re.compile(r'^\uf0a7(?=\s)|(?<=\s)\uf09f(?=\s)')
BULLET = re.compile(r'^[•●▪◦‣–—*-]\s+')
ENTRY_SECTION = re.compile(r'experience|projects|internship|leadership|responsibility|education', re.I)
ACTION = re.compile(
    r'^(?:achieved|analysed|analyzed|automated|built|collaborated|conducted|coordinated|created|delivered|'
    r'designed|developed|drove|established|implemented|improved|increased|led|managed|maintained|'
    r'optimized|organised|organized|produced|reduced|researched|supported|tested|wrote)\b', re.I
)
DATE = re.compile(r'\b(?:19|20)\d{2}\b|\bpresent\s*$', re.I)


class ResumeBlock(NamedTuple):
    text: str
    kind: str


class LayoutStyle(NamedTuple):
    font: str
    size: float
    leading: float
    before: float
    after: float


STYLES = {
    'name': LayoutStyle(BOLD, 21, 24, 0, 3),
    'contact': LayoutStyle(REGULAR, 10, 12, 0, 2),
    'section': LayoutStyle(BOLD, 11.5, 14, 10, 6),
    'entry': LayoutStyle(BOLD, 11, 14, 4, 2),
    'body': LayoutStyle(REGULAR, 11, 14, 0, 2),
    'bullet': LayoutStyle(REGULAR, 11, 14, 0, 2),
}


def _blocks(text: str):
    section = ''
    before_content = True
    name_seen = False
    for line in filter(None, map(resume_evidence.normalize, text.splitlines())):
        match = SECTION.fullmatch(line)
        if match:
            section = match[1]
            before_content = False
            yield ResumeBlock(line, 'section')
        elif before_content and len(line) <= 140 and CONTACT.search(line):
            yield ResumeBlock(line, 'contact')
        elif before_content and not name_seen and len(line) <= 60 and re.fullmatch(r"[\w .’'\-]+", line) and not any(c.isdigit() for c in line):
            yield ResumeBlock(line, 'name')
            name_seen = True
        elif BULLET.match(line) or (ENTRY_SECTION.search(section) and section.casefold() != 'education' and ACTION.match(line)):
            yield ResumeBlock(line, 'bullet')
            before_content = False
        elif ENTRY_SECTION.search(section) and len(line) <= 105 and DATE.search(line):
            yield ResumeBlock(line, 'entry')
            before_content = False
        else:
            yield ResumeBlock(line, 'body')
            before_content = False


def requirements_from_posting(description: str) -> list[str]:
    """Suggest only vocabulary actually present in the supplied job description."""
    found = []
    for skill in SKILL_TERMS:
        match = re.search(r'(?<![\w+#])' + re.escape(skill) + r'(?![\w+#])', description, 0 if skill == 'Go' else re.I)
        if match:
            found.append((match.start(), skill))
    return [skill for _, skill in sorted(found)[:30]]


def starter_text(raw: bytes, requirements: list[dict]) -> tuple[str, bool]:
    """Retain each extracted line and move exact role skills up in an explicit comma list."""
    lines, _ = resume_evidence.extract_lines(raw)
    priorities = {row['label'].casefold(): (0 if row['priority'] == 'required' else 1) for row in requirements}
    original = [row['quote'] for row in lines]
    draft = []
    prioritized = False
    for line in original:
        # Some older PDFs expose Word bullet glyphs as private-use characters.
        line = LEGACY_BULLET.sub('•', line)
        match = SKILLS_LINE.fullmatch(line)
        if match and ',' in match['items']:
            items = [part.strip() for part in match['items'].split(',')]
            if all(items):
                ordered = sorted(items, key=lambda item: priorities.get(item.casefold(), 2))
                prioritized |= ordered != items
                line = f"{match['label']}: {', '.join(ordered)}"
        draft.append(line)
    return '\n'.join(draft), prioritized


def _wrap(line: str, font: str, size: float, width: float) -> list[str]:
    rows, current = [], ''
    for word in line.split():
        candidate = f'{current} {word}' if current else word
        if stringWidth(word, font, size) > width:
            raise HTTPException(422, 'A word or link is too long for the PDF. Shorten it or add a space.')
        if current and stringWidth(candidate, font, size) > width:
            rows.append(current)
            current = word
        else:
            current = candidate
    return [*rows, current]


def build_pdf(text: str) -> bytes:
    """Build a text-based resume and verify that its visible text matches the draft."""
    if len(text) > MAX_DRAFT_CHARS or len(text.splitlines()) > 1000:
        raise HTTPException(422, 'The draft is too long. Shorten it before exporting.')
    if any(ord(char) < 32 and char not in '\t\n\r' for char in text):
        raise HTTPException(422, 'Remove hidden control characters from the draft.')
    supported = getFont(REGULAR).face.charToGlyph.keys() & getFont(BOLD).face.charToGlyph.keys()
    if any(not char.isspace() and ord(char) not in supported for char in text):
        raise HTTPException(422, 'This PDF template cannot render one or more characters in the draft. Your original PDF is still available.')

    stream = io.BytesIO()
    pdf = Canvas(stream, pagesize=A4, pageCompression=1, invariant=1, initialFontName=REGULAR)
    pdf.setTitle('Tailored resume')
    pdf.setCreator(resume_evidence.RESUME_LAYOUT_CREATOR)
    width, height = A4
    margin = 48
    top = height - margin
    y = top
    for block in _blocks(text):
        font, size, leading, before, after = STYLES[block.kind]
        indent = 14 if block.kind == 'bullet' else 0
        marker = BULLET.match(block.text) if indent else None
        content = block.text[marker.end():] if marker else block.text
        rows = _wrap(content, font, size, width - 2 * margin - indent)
        remaining = before + size + (len(rows) - 1) * leading
        if block.kind == 'section':
            remaining += leading + after + STYLES['entry'].before + STYLES['entry'].size
        if y - remaining < margin and y < top:
            pdf.showPage()
            y = top
        y -= before if y < top else 0
        while rows:
            capacity = int((y - margin - size) // leading) + 1
            current, rows = rows[:capacity], rows[capacity:]
            baseline = y - size
            pdf.addLiteral('/PlaceAIResumeLine BMC')
            if indent:
                if marker:
                    pdf.setFont(font, size)
                    pdf.drawString(margin, baseline, marker[0].strip())
                else:
                    pdf.setFillColorRGB(0.16, 0.16, 0.16)
                    pdf.circle(margin + 3, baseline + 3.3, 1.4, fill=1, stroke=0)
            pdf.setFillColorRGB(0.10, 0.10, 0.10)
            for row_index, row in enumerate(current):
                # Emit each visual line as its own text run. This preserves
                # visitor-text fragments for the enclosing marked-content
                # block, allowing the parser to reconstruct the full source
                # line even when the PDF wraps it onto multiple visual rows.
                # Keep a text separator at each block boundary for plain-mode
                # extractors that merge adjacent blocks with different fonts.
                suffix = ' ' if row_index == len(current) - 1 else ''
                pdf.setFont(font, size)
                pdf.drawString(margin + indent, baseline - row_index * leading, row + suffix)
            pdf.addLiteral('EMC')
            y = baseline - (len(current) - 1) * leading - 3 - after
            if block.kind == 'section':
                pdf.setStrokeColorRGB(0.63, 0.66, 0.70)
                pdf.setLineWidth(0.35)
                pdf.line(margin, y + 4, width - margin, y + 4)
            if rows:
                pdf.showPage()
                y = top
                indent, marker = 0, None
    pdf.save()
    raw = stream.getvalue()
    lines, _ = resume_evidence.extract_lines(raw)
    rendered = ' '.join(row['quote'] for row in lines).split()
    if rendered != text.split():
        raise HTTPException(422, 'Some draft text could not be reproduced in the PDF. Check for unsupported symbols.')
    return raw
