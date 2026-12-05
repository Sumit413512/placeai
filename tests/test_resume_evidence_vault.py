import io
import json
import pytest
from uuid import uuid4
from reportlab.pdfgen.canvas import Canvas
from app import resume_evidence
from app.lab_models import CodingAssessmentAttempt
from app.models import Organization, StudentProfile, User, UserRole, Resume, StudentDocument, utcnow
from app.routers import students, enterprise
from app.storage import save_file
from test_learning_hub import hub  # noqa: F401


def pdf_bytes(lines):
    buffer = io.BytesIO()
    c = Canvas(buffer)
    for i, text in enumerate(lines):
        c.drawString(40, 800-i*22, text)
    c.save()
    return buffer.getvalue()


@pytest.fixture
def evidence(hub):
    hub.client.app.include_router(students.router)
    hub.client.app.include_router(enterprise.router)
    org = Organization(name='Evidence College', slug='evidence-college')
    other_org = Organization(name='Other College', slug='other-evidence-college')
    hub.db.add_all([org, other_org]); hub.db.flush()
    hub.owner.organization_id = org.id
    hub.other.organization_id = org.id
    profile = StudentProfile(user_id=hub.owner.id, organization_id=org.id, full_name='Test student', degree='B.Tech', current_semester=4)
    admin = User(username='evidence-admin',email='admin@evidence.invalid',hashed_password='test-only',role=UserRole.institution_admin,organization_id=org.id)
    outsider = User(username='evidence-outsider',email='admin@other.invalid',hashed_password='test-only',role=UserRole.institution_admin,organization_id=other_org.id)
    hub.db.add_all([profile,admin,outsider,StudentProfile(user_id=hub.other.id,organization_id=org.id)]); hub.db.commit()
    hub.profile=profile;hub.admin=admin;hub.outsider=outsider;hub.org=org
    return hub


def test_resume_quote_credit_negations_profile_claims_and_no_fabricated_skill(evidence):
    p=evidence.profile
    p.target_role='Data engineer';p.skills=['Redis']
    p.role_requirements_json=json.dumps([{'label':s,'priority':'required'} for s in ['Python','SQL','Redis','Docker']])
    raw=pdf_bytes(['Education: Bachelor of Engineering','Projects','Built Python pipelines for 100 records',
                   'Skills: SQL','No Redis experience','Learning Docker basics','Portfolio https://github.com/example'])
    result=resume_evidence.analyze(raw,p)
    assert result['resume_score']==40 and result['score_adjustments']
    entries={x['label']:x for x in result['requirements']}
    assert entries['Python']['status']=='documented'
    assert entries['SQL']['status']=='partial'
    assert entries['Redis']['status']=='not_found' and entries['Redis']['credit']==0 and entries['Redis']['profile_claim']
    assert entries['Docker']['status']=='partial'
    lines,_=resume_evidence.extract_lines(raw)
    for item in result['requirements']:
        for quote in item['evidence']:
            assert quote in lines
    # Profile-only claims and an AI-generated summary cannot manufacture resume quotes.
    p.role_requirements_json=json.dumps([{'label':'Kubernetes','priority':'required'}])
    assert resume_evidence.analyze(raw,p)['role_score']==0
    assert resume_evidence.analyze(raw,p)['requirements'][0]['evidence']==[]


def test_resume_api_upload_review_target_change_and_account_isolation(evidence):
    api=evidence.client
    target={'role':'Data engineer','requirements':[{'label':'Python','priority':'required'},{'label':'Redis','priority':'preferred'}]}
    assert api.put('/students/resume/target',json=target).status_code==200
    raw=pdf_bytes(['Education: Bachelor of Engineering','Projects','Built Python pipelines for 100 records','Skills: Python, SQL'])
    assert api.post('/students/resume',files={'file':('resume.pdf',raw,'application/pdf')}).status_code==201
    reviewed=api.post('/students/resume/evidence');assert reviewed.status_code==200,reviewed.text
    assert reviewed.json()['role_score']==66
    assert api.get('/students/resume/evidence').json()['alignment']['current']
    target['requirements'][0]['label']='Java'
    api.put('/students/resume/target',json=target)
    assert api.get('/students/resume/evidence').json()['alignment']['score'] is None
    assert api.put('/students/resume/target',json={'role':'Role','requirements':[{'label':'  '}]}).status_code==422
    assert api.put('/students/resume/target',json={**target,'score':100}).status_code==422
    assert api.put('/students/profile',json={'target_role':None}).status_code==200
    assert api.get('/students/resume/evidence').json()['target']=={'role':'','requirements':[]}
    assert api.post('/students/resume/evidence').json()['role_score'] is None
    evidence.actor[0]=evidence.other
    assert api.get('/students/resume/evidence').json()['review'] is None
    assert api.post('/students/resume/evidence').status_code==404
    evidence.actor[0]=evidence.admin
    assert api.get('/students/resume/evidence').status_code==403


def test_private_document_requires_specific_consent_and_withdrawal_is_immediate(evidence):
    api=evidence.client
    raw=pdf_bytes(['Semester 4 academic record for isolated local test'])
    response=api.post('/enterprise/documents?document_type=marksheet&semester=4&visibility=institution_only',files={'file':('semester4.pdf',raw,'application/pdf')})
    assert response.status_code==201,response.text
    identifier=response.json()['id'];path='/enterprise/documents/'+identifier
    evidence.actor[0]=evidence.admin
    assert api.get('/enterprise/documents?student_id='+evidence.profile.id).json()==[]
    assert api.get(path+'/download').status_code==404
    evidence.actor[0]=evidence.owner
    assert api.post(path+'/submit',json={'consent':False,'organization_id':evidence.org.id}).status_code==422
    assert api.post(path+'/submit',json={'consent':True,'organization_id':evidence.outsider.organization_id}).status_code==403
    assert api.post(path+'/submit',json={'consent':True,'organization_id':evidence.org.id}).status_code==200
    assert api.patch(path+'/metadata',json={'semester':3}).status_code==409
    evidence.actor[0]=evidence.admin
    directory=api.get('/enterprise/documents/institution?semester=4&course=B.Tech').json()
    assert directory['students'][0]['name']=='Test student'
    assert directory['students'][0]['documents'][0]['semester']==4
    assert api.get(path+'/download').status_code==200
    evidence.actor[0]=evidence.outsider
    assert api.get('/enterprise/documents/institution').json()['students']==[]
    assert api.get(path+'/download').status_code==404
    evidence.actor[0]=evidence.other
    assert api.get(path+'/download').status_code==404
    assert api.delete(path+'/submission').status_code==404
    evidence.actor[0]=evidence.owner
    assert api.delete(path+'/submission').status_code==200
    assert api.patch(path+'/metadata',json={'semester':3,'label':'Semester 3'}).status_code==200
    assert api.get(path+'/download').status_code==200
    evidence.actor[0]=evidence.admin
    assert api.get(path+'/download').status_code==404
    assert api.get('/enterprise/documents/institution').json()['students'][0]['documents']==[]


def test_profile_semester_validation_and_missing_profile_blocks_submission(evidence):
    api=evidence.client
    assert api.put('/students/profile',json={'current_semester':21}).status_code==422
    assert api.put('/students/profile',json={'current_semester':6,'enrollment_number':'TEST-06','academic_year':'2026–27'}).status_code==200
    assert api.get('/students/profile').json()['current_semester']==6
    assert api.get('/enterprise/documents/context').json()['semester']==6
    assert api.post('/enterprise/documents?document_type=untrusted',files={'file':('x.pdf',pdf_bytes(['test']),'application/pdf')}).status_code==422


def test_changing_role_names_or_ai_parsing_does_not_inflate_readiness(evidence):
    from app.services import placement_readiness
    p=evidence.profile
    before=placement_readiness(p,evidence.db)
    p.desired_roles=['Engineer','Analyst','Developer','Scientist']
    p.resume=Resume(original_filename='resume.pdf',filepath='test',is_parsed=True,ai_parsed_data_json=json.dumps({'summary':'Expert at everything','experience':[{'description':'invented'}]}))
    evidence.db.add(p);evidence.db.commit()
    after=placement_readiness(p,evidence.db)
    components={x['name']:x['score'] for x in after['components']}
    assert components['Role alignment']==0 and components['Resume strength']==0 and components['Project evidence']==0
    old={x['name']:x['score'] for x in before['components']}
    for key in ['Academic eligibility','Interview readiness']:
        assert components[key]==old[key]


def test_ai_coaching_requires_consent_rejects_invented_quotes_and_cannot_set_scores(evidence,monkeypatch):
    from app import ai_provider
    from app.ai_rate_limit import student_ai_guard
    evidence.client.app.dependency_overrides[student_ai_guard]=lambda:None
    raw=pdf_bytes(['Education: Bachelor of Engineering','Projects','Built Python pipelines for 100 records','Skills: Python'])
    api=evidence.client
    api.post('/students/resume',files={'file':('resume.pdf',raw,'application/pdf')})
    original=api.post('/students/resume/evidence').json()
    calls=[]
    result={'findings':[{'page':1,'line':3,'quote':'Invented leadership experience','suggestion':'Add a clear account of your contribution.'}]}
    def model(prompt,**kwargs):
        calls.append(prompt)
        return json.dumps(result)
    monkeypatch.setattr(ai_provider,'call_ai_text',model)
    assert api.post('/students/resume/coaching',json={'consent':False}).status_code==422
    assert calls==[]
    assert api.post('/students/resume/coaching',json={'consent':True}).status_code==502
    assert 'coaching' not in api.get('/students/resume/evidence').json()['review']
    quote=original['project_examples'][0]
    result['findings'][0]={**quote,'suggestion':'Explain your own contribution and how you validated the pipeline result.'}
    response=api.post('/students/resume/coaching',json={'consent':True})
    assert response.status_code==200,response.text
    assert api.get('/students/resume/evidence').json()['review']['resume_score']==original['resume_score']
    result['score']=100
    assert api.post('/students/resume/coaching',json={'consent':True}).status_code==502


@pytest.mark.parametrize('role,primary,secondary', [
    ('Data analyst', 'SQL', 'Power BI'),
    ('Frontend developer', 'JavaScript', 'React'),
    ('Software engineer', 'Java', 'Testing'),
    ('Cloud engineer', 'Terraform', 'Kubernetes'),
    ('Data engineer', 'Python', 'ETL'),
    ('Sales associate', 'Salesforce', 'Lead generation'),
    ('Product designer', 'Figma', 'User research'),
    ('Finance analyst', 'Excel', 'Accounting'),
])
@pytest.mark.parametrize('document_variant,expected', [('applied', 100), ('mentions', 50), ('absent', 0), ('negated', 0)])
def test_ats_role_matrix(role, primary, secondary, document_variant, expected):
    from types import SimpleNamespace

    target = SimpleNamespace(target_role=role, skills=[],
                             role_requirements_json=json.dumps([
                                 {'label': primary, 'priority': 'required'},
                                 {'label': secondary, 'priority': 'preferred'},
                             ]))
    content = {
        'applied': [f'Built a team deliverable using {primary}.', f'Designed a separate solution using {secondary}.'],
        'mentions': [f'Skills: {primary}, {secondary}', f'Studying {primary} and {secondary}'],
        'absent': ['Volunteered on an environmental survey and maintained the project schedule.'],
        'negated': [f'No {primary} experience.', f'Unfamiliar with {secondary}.'],
    }[document_variant]
    raw = pdf_bytes(['Education: Bachelor of Engineering', 'Project and experience summary', *content])
    review = resume_evidence.analyze(raw, target)
    assert review['role_score'] == expected
    original, _ = resume_evidence.extract_lines(raw)
    assert all(quote in original for item in review['requirements'] for quote in item['evidence'])


def test_ats_upload_failures_preserve_original_and_export_checks_exact_pdf(evidence):
    import base64
    from app.resume_ats import build_pdf
    from app.routers.students import RESUME_LIMIT_BYTES
    from pypdf import PdfWriter

    api = evidence.client
    raw = pdf_bytes(['Education: Bachelor of Engineering', 'Projects',
                     'Built Python pipelines for 100 records', 'Skills: Excel, Python'])
    assert api.post('/students/resume',files={'file':('resume.pdf',raw,'application/pdf')}).status_code == 201
    blank = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(600, 800)
    writer.write(blank)
    protected = io.BytesIO()
    writer.encrypt('sample')
    writer.write(protected)
    for invalid, code in [(b'not a PDF', 400), (b'%PDF-broken', 422), (blank.getvalue(), 422),
                          (protected.getvalue(), 422),(b'x' * (RESUME_LIMIT_BYTES + 1), 413)]:
        response = api.post('/students/resume',files={'file':('replacement.pdf',invalid,'application/pdf')})
        assert response.status_code == code, response.text
        assert api.get('/students/resume/download').content == raw

    suggested = api.post('/students/resume/requirements', json={'description':'Build Python pipelines. Experience with Redis and JavaScript.'})
    assert suggested.json()['requirements'] == ['Python', 'Redis', 'JavaScript']
    target = {'role':'Data engineer','requirements':[
        {'label':'Python','priority':'required'}, {'label':'Redis','priority':'preferred'}]}
    review = api.post('/students/resume/evidence', json=target)
    assert review.status_code == 200, review.text
    assert review.json()['role_score'] == 66
    draft = api.get('/students/resume/draft').json()
    assert draft['prioritized'] and 'Skills: Python, Excel' in draft['text']
    assert 'Redis' not in draft['text']
    payload = {key:draft[key] for key in ('content_hash','target_hash','text')}
    assert api.post('/students/resume/draft',json={**payload,'confirmed':False}).status_code == 422
    payload['text'] += '\nBuilt a Redis cache for project queries.'
    result = api.post('/students/resume/draft',json={**payload,'confirmed':True})
    assert result.status_code == 200, result.text
    version = result.json()
    assert (version['original_score'],version['draft_score']) == (66,100)
    generated = base64.b64decode(version['pdf'], validate=True)
    assert generated == build_pdf(payload['text'])
    evidence.db.refresh(evidence.profile)
    assert resume_evidence.analyze(generated,evidence.profile)['role_score'] == 100
    assert api.get('/students/resume/download').content == raw
    assert api.get('/students/resume/evidence').json()['alignment']['score'] == 66

    evidence.actor[0] = evidence.other
    assert api.get('/students/resume/draft').status_code == 409
    evidence.actor[0] = evidence.owner
    assert api.post('/students/resume',files={'file':('updated.pdf',generated,'application/pdf')}).status_code == 201
    assert api.post('/students/resume/draft',json={**payload,'confirmed':True}).status_code == 409
    assert api.post('/students/resume/evidence',json=target).json()['role_score'] == 100


def test_ats_scoring_does_not_credit_links_or_unrelated_actions(evidence):
    profile = evidence.profile
    profile.target_role = 'Developer'
    profile.role_requirements_json = json.dumps([
        {'label': 'SQL', 'priority': 'required'},
        {'label': 'Docker', 'priority': 'required'},
        {'label': 'Java', 'priority': 'required'},
    ])
    raw = pdf_bytes(['Education: Bachelor of Engineering', 'Built a project; Skills: Docker',
                     'Portfolio https://example.org/work/SQL', 'Built a JavaScript service.'])
    result = resume_evidence.analyze(raw, profile)
    assert [item['status'] for item in result['requirements']] == ['not_found','partial','not_found']


def test_passport_evidence_alignment_never_changes_resume_or_draft_score(evidence):
    api = evidence.client
    raw = pdf_bytes([
        'Education: Bachelor of Engineering',
        'Projects',
        'Built Python pipelines for 100 records',
        'Skills: Python, SQL',
    ])
    target = {
        'role': 'Data engineer',
        'requirements': [
            {'label': 'Python', 'priority': 'required'},
            {'label': 'Redis', 'priority': 'preferred'},
        ],
    }
    assert api.post('/students/resume', files={'file': ('resume.pdf', raw, 'application/pdf')}).status_code == 201
    before = api.post('/students/resume/evidence', json=target)
    assert before.status_code == 200, before.text
    assert before.json()['role_score'] == 66
    assert before.json()['passport_alignment']['ats_score_effect'] == 'none'
    assert {
        item['label']: item['status']
        for item in before.json()['passport_alignment']['requirements']
    } == {
        'Python': 'no_supportable_placeai_evidence',
        'Redis': 'no_supportable_placeai_evidence',
    }

    evidence.db.add(CodingAssessmentAttempt(
        user_id=evidence.owner.id,
        request_id=str(uuid4()),
        concept_id='python.variables.v1',
        assessment_id='python.variables.verify.v1',
        assessment_version='1',
        evaluator_version='variables-product-v1',
        variant_id='cart-total',
        state='submitted',
        passed=True,
        submission_digest='6' * 64,
        submitted_at=utcnow(),
    ))
    evidence.db.commit()

    after = api.get('/students/resume/evidence?include_preparation=false')
    assert after.status_code == 200, after.text
    payload = after.json()
    assert payload['alignment']['score'] == 66
    assert payload['review']['role_score'] == 66
    by_label = {item['label']: item for item in payload['passport_alignment']['requirements']}
    assert by_label['Python']['status'] == 'independent_or_simulated'
    assert by_label['Redis']['status'] == 'no_supportable_placeai_evidence'
    assert payload['passport_alignment']['ats_score_effect'] == 'none'

    serialized = str(payload['passport_alignment']).lower()
    for forbidden in ('source_id', 'submission_digest', 'evaluator_version', 'workspace_source'):
        assert forbidden not in serialized

    draft = api.get('/students/resume/draft')
    assert draft.status_code == 200, draft.text
    d = draft.json()
    checked = api.post('/students/resume/draft', json={
        'text': d['text'],
        'content_hash': d['content_hash'],
        'target_hash': d['target_hash'],
        'confirmed': True,
    })
    assert checked.status_code == 200, checked.text
    assert checked.json()['original_score'] == 66
    assert checked.json()['draft_score'] == 66
    assert 'passport_alignment' not in checked.json()
