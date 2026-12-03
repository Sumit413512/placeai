"""Authenticated browser coverage for the date-based Study Tracker."""
from datetime import timedelta
from pathlib import Path
from uuid import uuid4

from playwright.sync_api import expect
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import User, UserRole, StudentProfile, utcnow
from app.study_models import StudyDaily, StudyActivityEvent
from app.study_service import local_day
from app.utils import get_hashed_password
from test_browser_smoke import BASE_URL, browser, local_server  # noqa: F401


def test_student_calendar_tasks_activity_and_responsive_layout(browser, local_server):
    engine = create_engine('sqlite:///' + str(local_server))
    suffix = uuid4().hex[:10]
    email = f'study-{suffix}@example.com'
    password = 'IsolatedStudyTest2026!'
    now = utcnow()
    today = local_day(now, 'Asia/Kolkata')
    with Session(engine) as db:
        user = User(email=email, username='study-' + suffix, hashed_password=get_hashed_password(password),
                    role=UserRole.student, is_active=True, email_verified=True,
                    created_at=now-timedelta(days=12))
        db.add(user); db.flush()
        db.add(StudentProfile(user_id=user.id, full_name='Study verification'))
        db.add(StudyDaily(user_id=user.id, day=today, notes_seconds=95, video_seconds=0,
                          sections_completed=1, lessons_completed=0))
        db.add(StudyActivityEvent(user_id=user.id, day=today, occurred_at=now, kind='notes',
                                  title='SQL study verification', detail='Section 1.2 viewed',
                                  resource_id='isolated-notebook', active_seconds=95,
                                  event_id='browser-' + suffix))
        db.commit()

    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    page.add_init_script("localStorage.setItem('placeai.analytics.preference.v1','declined')")
    page.goto(BASE_URL + '/sign-in?role=student', wait_until='load')
    page.locator('#role-login-form input[name=email]').fill(email)
    page.locator('#role-login-form input[name=password]').fill(password)
    with page.expect_response(lambda response: '/auth/login-role' in response.url) as login:
        page.locator('#role-login-form button[type=submit]').click()
    assert login.value.status == 200, login.value.json().get('detail')
    page.get_by_role('button', name='Skip for now', exact=True).click()
    page.locator('#app-nav [data-view="study-tracker"]').click()

    expect(page.get_by_role('heading', name='Study Tracker', exact=True)).to_be_visible()
    expect(page.get_by_role('heading', name='Your learning calendar', exact=True)).to_be_visible()
    expect(page.locator('.study-selected-date>section')).to_have_count(2)
    expect(page.get_by_role('heading', name='To-do', exact=True)).to_be_visible()
    expect(page.get_by_role('heading', name='PlaceAI Activity', exact=True)).to_be_visible()
    expect(page.locator('.study-placeai-activity')).to_contain_text('SQL study verification')
    expect(page.locator('.study-placeai-activity')).to_contain_text('1 min 35 sec active')
    expect(page.locator('.study-calendar-day.is-active')).to_have_count(1)
    assert page.locator('.study-metrics,.study-plans,.study-targets,.study-next').count() == 0

    page.get_by_label('Add a task for this date').fill('Review SQL joins')
    page.get_by_role('button', name='Save task', exact=True).click()
    task = page.get_by_text('Review SQL joins', exact=True)
    expect(task).to_be_visible()
    page.get_by_role('checkbox').check()
    expect(task).to_have_class('is-complete')
    page.reload(wait_until='load')
    page.locator('#app-nav [data-view="study-tracker"]').click()
    expect(page.get_by_text('Review SQL joins', exact=True)).to_be_visible()
    expect(page.get_by_role('checkbox')).to_be_checked()

    active_day = page.locator('.study-calendar-day.is-active')
    active_day.focus(); active_day.press('Enter')
    expect(page.get_by_role('heading', name='To-do', exact=True)).to_be_focused()

    current_year = today.year
    page.get_by_label('Year').select_option(str(current_year + 1))
    page.get_by_label('Month').select_option('1')
    expect(page.locator('.study-calendar-day.is-future').first).to_be_visible()
    page.locator('.study-calendar-day.is-future').first.click()
    expect(page.locator('.study-placeai-activity')).to_contain_text('future date')
    expect(page.locator('.study-todo')).to_contain_text('No tasks saved')

    for width in (1440, 768, 390, 320):
        page.set_viewport_size({'width': width, 'height': 900})
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), width
    page.set_viewport_size({'width': 390, 'height': 900})
    output = Path('../../outputs/placeai-study-20261203')
    output.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(output / 'study-tracker-mobile.png'), full_page=True)
    page.set_viewport_size({'width': 1440, 'height': 1000})
    page.screenshot(path=str(output / 'study-tracker-desktop.png'), full_page=True)
    page.close(); engine.dispose()
