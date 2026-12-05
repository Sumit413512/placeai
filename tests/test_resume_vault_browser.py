"""Real local UI -> authenticated HTTP -> isolated DB, with student and staff sessions."""
import re
from pathlib import Path
from uuid import uuid4
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from playwright.sync_api import expect
from app.models import User, UserRole, StudentProfile, Organization, utcnow
from app.lab_models import CodingAssessmentAttempt
from app.utils import get_hashed_password
from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401
from test_resume_evidence_vault import pdf_bytes


def sign_in(page,email,password,role='student'):
    page.goto(BASE_URL + f'/sign-in?role={role}',wait_until='load')
    page.locator('#role-login-form input[name=email]').fill(email)
    page.locator('#role-login-form input[name=password]').fill(password)
    page.locator('#role-login-form button[type=submit]').click()
    page.get_by_role('button',name='Skip for now',exact=True).click()
    expect(page.locator('#auth-overlay')).to_be_hidden()
    expect(page.locator('#app-shell')).to_be_visible()


def test_resume_review_and_consented_semester_documents(browser,local_server):
    engine=create_engine('sqlite:///'+str(local_server));suffix=uuid4().hex[:8]
    password='LocalEvidence2026!';email=f'evidence-{suffix}@example.com';admin_email=f'tpo-{suffix}@example.com'
    with Session(engine) as db:
        org=Organization(name='Evidence browser college',slug='evidence-'+suffix,is_active=True);db.add(org);db.flush()
        student=User(email=email,username='evidence-'+suffix,hashed_password=get_hashed_password(password),role=UserRole.student,email_verified=True,organization_id=org.id)
        admin=User(email=admin_email,username='tpo-'+suffix,hashed_password=get_hashed_password(password),role=UserRole.institution_admin,email_verified=True,organization_id=org.id)
        db.add_all([student,admin]);db.flush()
        db.add(StudentProfile(user_id=student.id,organization_id=org.id,full_name='Evidence browser student',degree='B.Tech',branch='Computer science',current_semester=4,is_verified=True))
        db.add(CodingAssessmentAttempt(
            user_id=student.id,
            request_id=str(uuid4()),
            concept_id='python.variables.v1',
            assessment_id='python.variables.verify.v1',
            assessment_version='1',
            evaluator_version='variables-product-v1',
            variant_id='cart-total',
            state='submitted',
            passed=True,
            submission_digest='8' * 64,
            submitted_at=utcnow(),
        ))
        db.commit()
    context=browser.new_context(viewport={'width':1440,'height':1000});page=context.new_page()
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1','declined')")
    sign_in(page,email,password)
    page.goto(BASE_URL+'/?view=resume',wait_until='load')
    expect(page.locator('[data-resume-passport]')).to_be_visible()
    expect(page.locator('[data-resume-passport]')).to_contain_text('Evidence you can substantiate')
    expect(page.locator('[data-resume-passport]')).to_contain_text('Variables and expressions')
    expect(page.locator('[data-resume-passport]')).to_contain_text('add 0 ATS points')
    expect(page.locator('[data-resume-passport]')).to_contain_text('not broad skill mastery')
    raw=pdf_bytes(['Education: Bachelor of Engineering','Projects','Built Python pipelines for 100 records','Skills: Python, SQL'])
    page.locator('#resume-file').set_input_files({'name':'evidence-resume.pdf','mimeType':'application/pdf','buffer':raw})
    expect(page.locator('.resume-card')).to_contain_text('evidence-resume.pdf')
    assert page.get_by_role('button',name='Parse with AI').count() == 0
    page.get_by_label('Target role',exact=True).fill('Data engineer')
    page.get_by_label('Job description (optional)',exact=True).fill('The role requires Python. Experience with Redis is preferred.')
    page.get_by_role('button',name='Find requirements in the posting').click()
    expect(page.get_by_label('Requirement 1',exact=True)).to_have_value('Python')
    expect(page.get_by_label('Requirement 2',exact=True)).to_have_value('Redis')
    page.get_by_label('Importance for requirement 2',exact=True).select_option('preferred')
    page.get_by_role('button',name='Check ATS match',exact=True).click()
    expect(page.locator('.ats-score')).to_contain_text('66')
    expect(page.locator('[data-resume-passport]')).to_contain_text('Variables and expressions')
    page.get_by_text('See the scoring and resume quotes',exact=True).click()
    expect(page.locator('#resume-evidence-panel')).to_contain_text('Built Python pipelines for 100 records')
    assert page.locator('.evidence-status.not_found').count()==1
    page.get_by_role('button',name='Improve and export PDF').click()
    draft = page.get_by_label('Resume draft',exact=True)
    expect(draft).to_have_value(re.compile('Built Python'))
    draft.fill(draft.input_value() + '\nBuilt a Redis cache for project queries.')
    page.locator('.ats-confirm input').check()
    page.get_by_role('button',name='Check the revised PDF').click()
    expect(page.locator('.ats-draft [role=status]')).to_have_text('Original 66/100 · Revised PDF 100/100')
    with page.expect_download() as revised:
        page.get_by_role('button',name='Download revised PDF').click()
    from app.resume_evidence import extract_lines
    revised_text = ' '.join(row['quote'] for row in extract_lines(Path(revised.value.path()).read_bytes())[0])
    assert 'Built a Redis cache for project queries.' in revised_text
    page.locator('#resume-file').set_input_files({'name':'bad.pdf','mimeType':'application/pdf','buffer':b'not a pdf'})
    expect(page.locator('#ats-upload-status')).to_contain_text('valid PDF')
    expect(page.locator('.resume-card')).to_contain_text('evidence-resume.pdf')
    output=Path('../../outputs/placeai-evidence-20261024');output.mkdir(parents=True,exist_ok=True)
    for width in (1440,768,390,320):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
    page.set_viewport_size({'width':1440,'height':1000})
    page.reload(wait_until='load')
    expect(page.locator('.ats-score')).to_contain_text('66')
    expect(page.locator('#auth-overlay')).to_be_hidden()
    page.goto(BASE_URL+'/?view=documents',wait_until='load')
    page.get_by_label('Document semester',exact=True).fill('4')
    page.get_by_label('Label',exact=True).fill('Semester 4 marksheet')
    page.locator('#student-document-file').set_input_files({'name':'semester4.pdf','mimeType':'application/pdf','buffer':raw})
    page.get_by_role('button',name='Upload document',exact=True).click()
    expect(page.locator('.vault-document')).to_contain_text('Private')
    for width in (1440,768,390,320):
        page.set_viewport_size({'width':width,'height':1000})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
    page.set_viewport_size({'width':1440,'height':1000})
    staff_context=browser.new_context(viewport={'width':1440,'height':1000});staff=staff_context.new_page()
    sign_in(staff,admin_email,password,'institution_admin')
    staff.goto(BASE_URL+'/?view=documents',wait_until='load')
    staff.get_by_label('Current semester',exact=True).fill('4')
    staff.get_by_label('Course',exact=True).fill('B.Tech')
    staff.get_by_role('button',name='Filter records',exact=True).click()
    staff.locator('.vault-student summary').click()
    expect(staff.locator('.vault-student')).to_contain_text('No documents submitted')
    page.locator('[data-vault-submit] input[type=checkbox]').check()
    page.get_by_role('button',name='Submit to institution',exact=True).click()
    expect(page.locator('.vault-document')).to_contain_text('Submitted to Evidence browser college')
    staff.get_by_role('button',name='Filter records',exact=True).click()
    staff.locator('.vault-student summary').click()
    expect(staff.locator('.vault-document')).to_contain_text('Semester 4 marksheet')
    with staff.expect_download() as download:
        with staff.expect_response(lambda r:'/documents/' in r.url and '/download' in r.url and r.status==200) as response:
            staff.get_by_role('button',name='Download',exact=True).click()
        assert response.value.status==200,response.value.text()
    assert Path(download.value.path()).read_bytes()==raw
    assert download.value.suggested_filename=='semester4.pdf'
    with staff.expect_popup() as preview:
        staff.get_by_role('button',name='View',exact=True).click()
    # Native PDF support varies; unsupported browsers must retain a usable fallback.
    preview.value.wait_for_function("""expected => {
        if(location.href.startsWith(expected))return true;
        const link=document.querySelector('[data-placeai-document-download]');
        return !!link && link.href.startsWith(expected);
    }""",arg='blob:'+BASE_URL+'/')
    preview.value.close()
    staff.screenshot(path=str(output/'local-institution-documents.png'),full_page=True)
    for width in (1440,768,390,320):
        staff.set_viewport_size({'width':width,'height':1000})
        assert staff.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),width
    page.get_by_role('button',name='Withdraw submission',exact=True).click()
    expect(page.locator('.vault-document')).to_contain_text('Private')
    staff.get_by_role('button',name='Filter records',exact=True).click()
    staff.locator('.vault-student summary').click()
    expect(staff.locator('.vault-document')).to_have_count(0)
    context.close();staff_context.close();engine.dispose()
