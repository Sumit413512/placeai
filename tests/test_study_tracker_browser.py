"""Authenticated browser coverage for the date-based Study Tracker."""
from datetime import timedelta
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
    dialog = page.get_by_role('dialog')
    active_day = page.locator('.study-calendar-day.is-active')
    expect(active_day).to_have_count(1)
    expect(dialog).to_be_hidden()
    assert page.locator('.study-metrics,.study-plans,.study-targets,.study-next').count() == 0

    active_day.focus()
    active_day.press('Enter')
    expect(dialog).to_be_visible()
    choices = dialog.locator('.study-dialog-choices').get_by_role('button')
    expect(choices).to_have_text(['To-do Tasks ›', 'PlaceAI Activity ›'])
    expect(choices.first).to_be_focused()
    dialog.get_by_role('button', name='PlaceAI Activity', exact=True).click()
    expect(dialog.get_by_role('heading', name='PlaceAI Activity')).to_be_visible()
    expect(dialog).to_contain_text('SQL study verification')
    expect(dialog).to_contain_text('1 min 35 sec active')
    dialog.get_by_role('button', name='Minimize dialog').click()
    expect(dialog).to_be_hidden()
    page.get_by_role('button', name='Resume PlaceAI Activity', exact=False).click()
    expect(dialog).to_contain_text('SQL study verification')
    page.keyboard.press('Escape')
    expect(dialog).to_be_hidden()
    expect(active_day).to_be_focused()

    active_day.click()
    dialog.get_by_role('button', name='To-do Tasks', exact=True).click()
    field = dialog.get_by_label('Add a task', exact=True)
    field.fill('Review SQL joins')
    dialog.get_by_role('button', name='Minimize dialog').click()
    expect(dialog).to_be_hidden()
    page.get_by_role('button', name='Resume To-do Tasks', exact=False).click()
    expect(field).to_have_value('Review SQL joins')
    dialog.get_by_role('button', name='Save task', exact=True).click()
    task = dialog.get_by_text('Review SQL joins', exact=True)
    expect(task).to_be_visible()
    dialog.get_by_role('checkbox').check()
    expect(task).to_have_class('is-complete')
    dialog.get_by_role('button', name='Close dialog', exact=True).click()
    expect(dialog).to_be_hidden()
    expect(page.locator('#study-minimized')).to_be_hidden()
    page.reload(wait_until='load')
    page.locator('#app-nav [data-view="study-tracker"]').click()
    active_day.click()
    dialog.get_by_role('button', name='To-do Tasks', exact=True).click()
    expect(task).to_be_visible()
    expect(dialog.get_by_role('checkbox')).to_be_checked()
    dialog.get_by_role('button', name='Delete task: Review SQL joins').click()
    expect(dialog).to_contain_text('No tasks saved for this date.')
    dialog.get_by_role('button', name='Close dialog', exact=True).click()

    page.get_by_label('Year').select_option(str(today.year + 1))
    page.get_by_label('Month').select_option('1')
    expect(page.locator(f'[data-study-day="{today.year + 1}-01-01"]')).to_be_visible()
    next_day = page.locator('.study-calendar-day.is-future').first

    for width in (1440, 768, 390, 320):
        page.set_viewport_size({'width': width, 'height': 768})
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), width
        assert page.locator('.study-calendar').bounding_box()['y'] + page.locator('.study-calendar').bounding_box()['height'] <= 768
    next_day.click()
    dialog.get_by_role('button', name='PlaceAI Activity', exact=True).click()
    expect(dialog).to_contain_text('future date')
    assert dialog.evaluate('el => el.getBoundingClientRect().bottom <= innerHeight')
    dialog.get_by_role('button', name='Close dialog', exact=True).click()
    next_day.click()
    dialog.get_by_role('button', name='To-do Tasks', exact=True).click()
    expect(dialog).to_contain_text('No tasks saved for this date.')
    page.close()
    engine.dispose()
