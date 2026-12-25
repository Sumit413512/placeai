import io
import json
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from pypdf import PdfReader

from app.resume_ats import build_pdf, starter_text
from app.resume_evidence import analyze, extract_lines
from test_resume_evidence_vault import pdf_bytes


@pytest.mark.parametrize(('role', 'primary', 'secondary'), [
    ('Business analyst', 'SQL', 'Power BI'),
    ('Software engineer', 'C++', 'Java'),
    ('Product designer', 'Figma', 'User research'),
    ('Finance analyst', 'Excel', 'Financial modelling'),
    ('Cloud engineer', 'AWS', 'Terraform'),
    ('Frontend developer', 'React', 'JavaScript'),
])
@pytest.mark.parametrize('evidence', ['used', 'negated', 'missing'])
def test_layout_preserves_visible_words_and_role_score(role, primary, secondary, evidence):
    details = {
        'used': f'Built reports from 426 verified records using {primary} and {secondary}.',
        'negated': f'No {primary} experience. Learning {secondary}.',
        'missing': 'Built weekly reports from 426 verified records.',
    }
    source = ['Riya D’Souza', 'riya@example.invalid | Pune, India', 'Professional Summary',
              'Final-year student with a focus on reporting.', 'Education',
              'B.Tech, Example University | 2022–2026', 'Selected Projects',
              f'• {details[evidence]}', 'Volunteer Experience',
              'Coordinated a campus workshop with a budget of ₹2,500.']
    profile = SimpleNamespace(target_role=role, skills=[], role_requirements_json=json.dumps([
        {'label': primary, 'priority': 'required'}, {'label': secondary, 'priority': 'preferred'},
    ]))
    original = pdf_bytes([line.replace('₹', 'INR ') for line in source])
    editable = '\n'.join(source)
    result = build_pdf(editable)
    viewer = PdfReader(io.BytesIO(result))
    assert len(viewer.pages) == 1
    assert viewer.pages[0].extract_text().split() == editable.split()
    expected, reviewed = analyze(original, profile), analyze(result, profile)
    assert reviewed['role_score'] == expected['role_score']
    assert [item['status'] for item in reviewed['requirements']] == [item['status'] for item in expected['requirements']]
    fonts = [font.get_object() for font in viewer.pages[0]['/Resources']['/Font'].values()]
    embedded = {str(font['/BaseFont']).split('+')[-1] for font in fonts
                if '/FontDescriptor' in font and '/FontFile2' in font['/FontDescriptor']}
    assert embedded == {'DejaVuSans', 'DejaVuSans-Bold'}


def test_wrapped_phrase_retains_its_evidence_on_export():
    source = ['Riya D’Souza', 'riya@example.invalid', 'Projects',
              'Built a report for the student council and reconciled 426 campus records using Power BI for reporting.']
    profile = SimpleNamespace(target_role='Reporting analyst', skills=[], role_requirements_json=json.dumps([
        {'label': 'Power BI', 'priority': 'required'},
    ]))
    original = pdf_bytes(source)
    draft, changed = starter_text(original, [])
    raw = build_pdf(draft)
    assert len(PdfReader(io.BytesIO(raw)).pages[0].extract_text(extraction_mode='layout').splitlines()) > len(source)
    assert extract_lines(raw)[0][-1]['quote'] == source[-1]
    assert analyze(raw, profile)['role_score'] == analyze(original, profile)['role_score'] == 100
    assert not changed


def test_pages_contain_text_and_keep_first_line_with_each_section():
    body = 'Implemented a reporting pipeline and reconciled 426 campus records before each weekly release.'
    source = ['Riya D’Souza', 'riya@example.invalid'] + [
        line for _ in range(3) for line in ['Projects', 'Campus reporting | 2026', *([body] * 22)]
    ]
    pdf = PdfReader(io.BytesIO(build_pdf('\n'.join(source))))
    assert 2 <= len(pdf.pages) < 8
    text = [page.extract_text(extraction_mode='layout') for page in pdf.pages]
    assert ' '.join(text).split() == ' '.join(source).split()
    for page in text:
        if 'Projects' in page:
            assert 'Projects Campus reporting | 2026' in ' '.join(page.split())


def test_unsupported_character_returns_clear_error_instead_of_corrupting_pdf():
    with pytest.raises(HTTPException, match='cannot render'):
        build_pdf('Riya Example\nEducation\nFinal-year student at Example University. 🧪')


def test_starter_replaces_known_legacy_bullets_without_changing_facts(monkeypatch):
    source = ['Riya D’Souza', 'riya@example.invalid \uf09f Pune, India', 'Projects',
              '\uf0a7 Built reports from 426 verified records.']
    with monkeypatch.context() as patch:
        patch.setattr('app.resume_evidence.extract_lines', lambda _: ([{'quote': line} for line in source], 1))
        draft, prioritized = starter_text(b'', [])
    assert not prioritized
    assert draft.splitlines() == [line.translate({0xf09f: '•', 0xf0a7: '•'}) for line in source]
    rendered = PdfReader(io.BytesIO(build_pdf(draft))).pages[0].extract_text()
    assert rendered.split() == draft.split()



def test_large_heading_and_following_block_remain_separated_in_plain_pdf_text():
    source = [
        "Riya D’Souza",
        "riya@example.invalid | Pune, India",
        "Professional Summary",
        "Final-year student building reliable data and software projects.",
        "Education",
        "B.Tech, Example University | 2022–2026",
        "Selected Projects",
        "Built reports from 426 verified records using Python and SQL.",
    ]
    draft = "\n".join(source)
    raw = build_pdf(draft)
    page = PdfReader(io.BytesIO(raw)).pages[0]

    # ATS-facing plain extraction must not concatenate the large name heading
    # with the smaller contact line or otherwise lose a word boundary.
    assert page.extract_text().split() == draft.split()
    lines, _ = extract_lines(raw)
    assert " ".join(row["quote"] for row in lines).split() == draft.split()
