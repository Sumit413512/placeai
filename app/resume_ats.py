"""Deterministic role targeting and source-preserving resume PDF drafts."""
from __future__ import annotations

import io
import re
from pathlib import Path

import reportlab

from fastapi import HTTPException
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase.pdfmetrics import getFont, registerFont, stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

from app import resume_evidence

MAX_DRAFT_CHARS = 50_000
FONT_DIR = Path(reportlab.__file__).parent / 'fonts'
for font_name, filename in (('PlaceAIResume', 'Vera.ttf'), ('PlaceAIResumeBold', 'VeraBd.ttf')):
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
    r'^(education|(?:technical )?skills|(?:work |professional )?experience|projects|'
    r'certifications|summary|achievements|volunteering|publications|languages):?$', re.I
)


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
    for line in original:
        match = SKILLS_LINE.fullmatch(line)
        if match and ',' in match['items']:
            items = [part.strip() for part in match['items'].split(',')]
            if all(items):
                items.sort(key=lambda item: priorities.get(item.casefold(), 2))
                line = f"{match['label']}: {', '.join(items)}"
        draft.append(line)
    return '\n'.join(draft), draft != original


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
    """Rebuild a single-column text PDF and reject characters it cannot faithfully render."""
    if len(text) > MAX_DRAFT_CHARS or len(text.splitlines()) > 1000:
        raise HTTPException(422, 'The draft is too long. Shorten it before exporting.')
    if any(ord(char) < 32 and char not in '\t\n\r' for char in text):
        raise HTTPException(422, 'Remove hidden control characters from the draft.')
    glyphs = getFont('PlaceAIResume').face.charToGlyph
    bold_glyphs = getFont('PlaceAIResumeBold').face.charToGlyph
    if any(not char.isspace() and (ord(char) not in glyphs or ord(char) not in bold_glyphs) for char in text):
        raise HTTPException(422, 'This PDF template cannot render one or more characters in the draft. Your original PDF is still available.')

    stream = io.BytesIO()
    pdf = Canvas(stream, pagesize=A4, pageCompression=1, invariant=1)
    pdf.setTitle('Tailored resume')
    width, height = A4
    margin, row_height = 46, 15
    y = height - margin
    first_line = True
    for value in text.splitlines():
        line = resume_evidence.normalize(value)
        if not line:
            y -= 6
            continue
        heading = bool(SECTION.fullmatch(line))
        font = 'PlaceAIResumeBold' if first_line or heading else 'PlaceAIResume'
        size = 16 if first_line else (11.5 if heading else 10.5)
        if heading and y < margin + 2 * row_height:
            pdf.showPage()
            y = height - margin
        for row in _wrap(line, font, size, width - 2 * margin):
            if y < margin:
                pdf.showPage()
                y = height - margin
            pdf.setFont(font, size)
            pdf.drawString(margin, y, row)
            y -= 22 if first_line else row_height
        first_line = False
    pdf.save()
    raw = stream.getvalue()
    lines, _ = resume_evidence.extract_lines(raw)
    rendered = ' '.join(row['quote'] for row in lines).split()
    if rendered != text.split():
        raise HTTPException(422, 'Some draft text could not be reproduced in the PDF. Check for unsupported symbols.')
    return raw
