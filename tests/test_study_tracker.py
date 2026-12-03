import json
from datetime import datetime, timedelta
from uuid import uuid4
import pytest
from app.models import LearningNotebook,StudentProfile,MockInterview,Job,VideoViewerProgress,VideoCourse,utcnow
from app.routers import study_tracker
from app.study_models import StudyActivityEvent,StudyDaily,StudyTask,NotebookProgress,StudyPlan
from test_learning_hub import hub,plan_data,chapter_data  # noqa: F401
from test_learning_video import video,ready_lesson  # noqa: F401

@pytest.fixture
def tracker(hub):
    hub.client.app.include_router(study_tracker.router)
    return hub

def book(tracker):
    row=LearningNotebook(user_id=tracker.owner.id,request_id=str(uuid4()),title='SQL notes',state='ready',
        input_json=json.dumps({'topic':'SQL','chapters':8}),plan_json=json.dumps({**plan_data(),'chapters':plan_data()['chapters'][:1]}),chapters_json=json.dumps([chapter_data()]),sources_json=json.dumps([{'title':'PostgreSQL','url':'https://www.postgresql.org/docs/current/'}]))
    tracker.db.add(row);tracker.db.commit();return row

def plan(tracker,**changes):
    r=tracker.client.post('/study-tracker/plans',json={'title':'Data engineering path',**changes});assert r.status_code==201,r.text;return r.json()

def test_notebook_deletion_is_recoverable_private_and_stops_a_live_lease(tracker):
    row=book(tracker);identifier=row.id
    row.lease_token='private-worker-lease';row.lease_until=utcnow()+timedelta(minutes=8);tracker.db.commit()
    assert tracker.client.delete('/learning-hub/'+identifier).status_code==200
    tracker.db.refresh(row);assert row.state=='deleted' and row.lease_token is None
    assert tracker.client.get('/learning-hub').json()['items']==[]
    for tail in ['', '/pdf']:
        assert tracker.client.get('/learning-hub/'+identifier+tail).status_code==404
    assert len(tracker.client.get('/learning-hub?trash=true').json()['items'])==1
    tracker.actor[0]=tracker.other
    assert tracker.client.post('/learning-hub/'+identifier+'/restore').status_code==404
    assert tracker.client.get('/learning-hub?trash=true').json()['items']==[]
    tracker.actor[0]=tracker.owner
    assert tracker.client.post('/learning-hub/'+identifier+'/restore').json()['ready_to_begin']
    assert tracker.client.get('/learning-hub/'+identifier+'/pdf').status_code==200

def test_notes_visit_does_not_award_completion_pdf_marks_are_idempotent_and_undoable(tracker):
    row=book(tracker);p=plan(tracker)
    r=tracker.client.post(f"/study-tracker/plans/{p['id']}/goals",json={'kind':'notes','resource_id':row.id,'target':999});assert r.status_code==201,r.text
    assert r.json()['target']==3
    path='/study-tracker/notes/'+row.id
    assert tracker.client.put(path,json={'section_key':'1.2','event_id':str(uuid4()),'active_seconds':60}).json()['completed']==0
    mark={'section_key':'1.2','event_id':str(uuid4()),'source':'offline','through':True,'completed':True}
    assert tracker.client.put(path,json=mark).json()['percent']==66
    assert tracker.client.put(path,json=mark).json()['completed']==2
    assert tracker.client.get(path).json()['last_section']=='1.2'
    daily=tracker.db.query(StudyDaily).one();tracker.db.refresh(daily);assert daily.sections_completed==2 and daily.notes_seconds==0
    summary=tracker.client.get('/study-tracker').json()
    assert summary['plans'][0]['goals'][0]['completed']==2 and summary['plans'][0]['percent']==66
    assert tracker.client.put(path,json={'section_key':'1.2','event_id':str(uuid4()),'completed':False}).json()['completed']==1
    assert tracker.client.put(path,json={'section_key':'9.9','event_id':str(uuid4()),'completed':True}).status_code==422
    tracker.actor[0]=tracker.other
    for endpoint in [path]:
        assert tracker.client.get(endpoint).status_code==404
        assert tracker.client.put(endpoint,json=mark).status_code==404
    assert tracker.client.get('/study-tracker').json()['plans']==[]
    assert tracker.client.patch('/study-tracker/plans/'+p['id'],json={'daily_minutes':30}).status_code==404

def test_web_time_is_wall_clock_bounded_and_study_progress_cannot_change_grades(tracker,monkeypatch):
    row=book(tracker);plan(tracker)
    now=utcnow();monkeypatch.setattr(study_tracker,'utcnow',lambda:now)
    payload={'section_key':'1.1','event_id':str(uuid4()),'active_seconds':60}
    path='/study-tracker/notes/'+row.id
    tracker.client.put(path,json=payload)
    now+=timedelta(seconds=20);payload['event_id']=str(uuid4());tracker.client.put(path,json=payload)
    now+=timedelta(seconds=1);payload['event_id']=str(uuid4());tracker.client.put(path,json=payload)
    daily=tracker.db.query(StudyDaily).one();tracker.db.refresh(daily);assert daily.notes_seconds==21
    assert tracker.client.put(path,json={**payload,'percent':100}).status_code==422
    assert tracker.client.get(path).json()['completed']==0

def test_mock_goals_count_actual_complete_assessments_not_client_counts(tracker):
    profile=StudentProfile(user_id=tracker.owner.id);tracker.db.add(profile);tracker.db.flush()
    job=Job(recruiter_id='isolated-fixture',title='SQL engineer',description='Isolated test role');tracker.db.add(job);tracker.db.flush()
    for score,status in [(80,'complete'),(20,'incomplete'),(None,'pending')]:
        tracker.db.add(MockInterview(student_id=profile.id,job_id=job.id,questions_json='[]',answers_json='[]',overall_score=score,evaluation_json=json.dumps({'analysis_status':status})))
    tracker.db.commit();p=plan(tracker)
    goal=tracker.client.post(f"/study-tracker/plans/{p['id']}/goals",json={'kind':'mock','target':20}).json()
    assert goal['completed']==1 and goal['percent']==5
    assert tracker.client.patch('/study-tracker/goals/'+goal['id'],json={'completed':20}).status_code==409
    assert tracker.client.post('/study-tracker/plans',json={'title':'Bad zone','timezone':'invalid/zone'}).status_code==422

def test_video_goals_follow_the_viewers_private_completion_and_quiz(video):
    video.api.app.include_router(study_tracker.router)
    identifier,lesson_id,_=ready_lesson(video)
    p=video.api.post('/study-tracker/plans',json={'title':'Video learning plan'}).json()
    endpoint=f"/study-tracker/plans/{p['id']}/goals"
    goal=video.api.post(endpoint,json={'kind':'video','resource_id':identifier});assert goal.status_code==201,goal.text
    assert goal.json()['completed']==0 and goal.json()['target']==4
    from app.models import VideoProgress
    row=VideoViewerProgress(user_id=video.owner.id,lesson_id=lesson_id,video_completed=True,practice_completed=False);video.db.add(row);video.db.commit()
    assert video.api.get('/study-tracker').json()['plans'][0]['goals'][0]['completed']==0
    row.practice_completed=True;video.db.commit()
    assert video.api.get('/study-tracker').json()['plans'][0]['goals'][0]['completed']==1
    video.actor[0]=video.other
    assert video.api.post(endpoint,json={'kind':'video','resource_id':identifier}).status_code==404
    enrolled=video.api.post('/learning-hub/video',json={'topic':'SQL','request_id':'other-viewer-request-001'})
    assert enrolled.status_code==202 and enrolled.json()['id']==identifier
    other=video.api.post('/study-tracker/plans',json={'title':'My separate progress'}).json()
    own_goal=video.api.post('/study-tracker/plans/'+other['id']+'/goals',json={'kind':'video','resource_id':identifier})
    assert own_goal.status_code==201 and own_goal.json()['completed']==0


def test_plan_idempotency_and_roadmap_outcomes_are_owner_checked(tracker):
    from app.roadmap_models import CareerRoadmap
    profile=StudentProfile(user_id=tracker.owner.id);tracker.db.add(profile);tracker.db.flush()
    road=CareerRoadmap(student_id=profile.id,title='Data engineering',roadmap_json=json.dumps({'phases':[{'name':'Foundations','outcomes':['Explain SQL joins']}]}));tracker.db.add(road);tracker.db.commit()
    body={'title':'Roadmap study','roadmap_id':road.id,'request_id':str(uuid4())}
    first=tracker.client.post('/study-tracker/plans',json=body);assert first.status_code==201
    again=tracker.client.post('/study-tracker/plans',json=body);assert again.json()['id']==first.json()['id']
    assert tracker.client.post('/study-tracker/plans',json={**body,'title':'Changed request'}).status_code==409
    goal=tracker.client.post('/study-tracker/plans/'+first.json()['id']+'/goals',json={'kind':'milestone','resource_id':'0:0','title':'Invented outcome'})
    assert goal.status_code==201 and goal.json()['title']=='Explain SQL joins'
    assert tracker.client.patch('/study-tracker/goals/'+goal.json()['id'],json={'completed':1}).json()['percent']==100
    tracker.actor[0]=tracker.other
    assert tracker.client.post('/study-tracker/plans',json={'title':'Steal roadmap','roadmap_id':road.id}).status_code==404
    assert tracker.client.get('/study-tracker/resources').json()['roadmaps']==[]


def test_other_roles_cannot_open_student_tracking(tracker):
    from types import SimpleNamespace
    row=book(tracker);tracker.actor[0]=SimpleNamespace(role='recruiter')
    for path in ['/study-tracker','/study-tracker/resources','/study-tracker/notes/'+row.id]:
        assert tracker.client.get(path).status_code==403


def test_recurring_targets_use_calendar_activity_and_stay_private(tracker, monkeypatch):
    from datetime import datetime
    from app.study_service import day_row

    now = datetime(2026, 11, 23, 19, 5)  # Tuesday in Kolkata, Monday in UTC.
    monkeypatch.setattr(study_tracker, 'utcnow', lambda: now)
    settings = {'daily': {'notes': 2, 'minutes': 30, 'mocks': 1},
                'weekly': {'notes': 5, 'lessons': 4}, 'reminders': True, 'timezone': 'Asia/Kolkata'}
    response = tracker.client.put('/study-tracker/targets', json=settings)
    assert response.status_code == 200, response.text
    assert response.json()['day'] == '2026-11-24'
    assert response.json()['week_start'] == '2026-11-23'
    assert response.json()['week_end'] == '2026-11-29'

    previous_day = day_row(tracker.db, tracker.owner.id, now - timedelta(days=1))
    previous_day.lessons_completed = 3
    previous_day.notes_seconds = 30
    today = day_row(tracker.db, tracker.owner.id, now)
    today.video_seconds = 1830
    tracker.db.commit()

    row = book(tracker)
    mark = {'section_key': '1.2', 'event_id': str(uuid4()), 'completed': True, 'through': True, 'source': 'offline'}
    assert tracker.client.put('/study-tracker/notes/' + row.id, json=mark).status_code == 200

    profile = StudentProfile(user_id=tracker.owner.id)
    job = Job(recruiter_id='isolated-fixture', title='SQL engineer', description='Isolated test role')
    tracker.db.add_all([profile, job])
    tracker.db.flush()
    tracker.db.add(MockInterview(student_id=profile.id, job_id=job.id,
                                 questions_json='[]', answers_json='[]', overall_score=70,
                                 created_at=now-timedelta(days=1), completed_at=now))
    tracker.db.commit()
    targets = tracker.client.get('/study-tracker').json()['targets']
    assert targets['daily']['notes'] == {'done': 2, 'target': 2, 'left': 0}
    assert targets['daily']['minutes'] == {'done': 30, 'target': 30, 'left': 0}
    assert targets['daily']['mocks'] == {'done': 1, 'target': 1, 'left': 0}
    assert targets['weekly']['lessons'] == {'done': 3, 'target': 4, 'left': 1}
    assert targets['weekly']['minutes']['done'] == 31

    now += timedelta(days=6)
    targets = tracker.client.get('/study-tracker').json()['targets']
    assert targets['weekly']['lessons'] == {'done': 0, 'target': 4, 'left': 4}
    assert tracker.client.put('/study-tracker/targets', json={**settings, 'daily': {'notes': -1}}).status_code == 422
    tracker.actor[0] = tracker.other
    targets = tracker.client.get('/study-tracker').json()['targets']
    assert targets['weekly']['lessons'] == {'done': 0, 'target': 0, 'left': 0}
    assert not targets['reminders']


def test_recaps_honor_local_evening_preferences_and_retries(tracker, monkeypatch):
    from datetime import datetime
    from app.models import Notification, NotificationPreference
    from app.study_service import day_row
    from app.study_targets import create_due_digest

    now = datetime(2026, 11, 23, 14, 29)
    monkeypatch.setattr(study_tracker, 'utcnow', lambda: now)
    settings = {'daily': {'notes': 2, 'lessons': 1}, 'weekly': {'notes': 5},
                'reminders': True, 'timezone': 'Asia/Kolkata'}
    assert tracker.client.put('/study-tracker/targets', json=settings).status_code == 200
    day_row(tracker.db, tracker.owner.id, now).sections_completed = 2
    preference = NotificationPreference(user_id=tracker.owner.id, in_app=False)
    tracker.db.add(preference)
    tracker.db.commit()
    assert not create_due_digest(tracker.db, tracker.owner, now)
    now += timedelta(minutes=1)
    assert not create_due_digest(tracker.db, tracker.owner, now)
    preference.in_app = True
    tracker.db.commit()
    assert create_due_digest(tracker.db, tracker.owner, now)
    assert not create_due_digest(tracker.db, tracker.owner, now)
    assert not create_due_digest(tracker.db, tracker.owner, now+timedelta(hours=22))
    item = tracker.db.query(Notification).one()
    assert item.user_id == tracker.owner.id and item.link == 'study-tracker'
    assert item.title == 'Study recap · 23 Nov'
    assert item.message == ('Completed 2 note sections. Daily targets still need 1 video lesson with quiz. '
                            'Weekly targets still need 3 note sections.')
    assert create_due_digest(tracker.db, tracker.owner, now+timedelta(days=1, hours=22))
    assert tracker.db.query(Notification).count() == 2
    assert tracker.client.put('/study-tracker/targets', json={**settings, 'reminders': False}).status_code == 200
    tracker.db.expire_all()
    assert not create_due_digest(tracker.db, tracker.owner, now+timedelta(days=3))


@pytest.mark.parametrize('quiz_first', [False, True])
def test_video_and_quiz_count_once_in_daily_targets(video, quiz_first):
    video.api.app.include_router(study_tracker.router)
    _, lesson_id, path = ready_lesson(video)
    if quiz_first:
        assert video.api.post(path+'/practice', json={'answers': [0, 0, 0]}).status_code == 200
        assert video.api.get('/study-tracker').json()['targets']['daily']['lessons']['done'] == 0
    for position in (0, 25, 50, 75, 95):
        record = video.db.get(VideoViewerProgress, (video.owner.id, lesson_id))
        if record:
            record.updated_at = utcnow() - timedelta(seconds=15)
            video.db.commit()
        assert video.api.put(path+'/progress', json={'position_seconds': position}).status_code == 200
    if not quiz_first:
        assert video.api.get('/study-tracker').json()['targets']['daily']['lessons']['done'] == 0
    for _ in range(2):
        assert video.api.post(path+'/practice', json={'answers': [0, 0, 0]}).status_code == 200
    assert video.api.put(path+'/progress', json={'position_seconds': 96}).status_code == 200
    assert video.api.get('/study-tracker').json()['targets']['daily']['lessons']['done'] == 1
    video.actor[0] = video.other
    assert video.api.get('/study-tracker').json()['targets']['daily']['lessons']['done'] == 0


def test_calendar_statuses_dated_tasks_activity_and_owner_isolation(tracker, monkeypatch):
    now = datetime(2026, 12, 3, 20, 0)  # 4 December in Asia/Kolkata.
    monkeypatch.setattr(study_tracker, 'utcnow', lambda: now)
    tracker.owner.created_at = datetime(2026, 10, 24, 8, 0)
    tracker.db.add(StudyDaily(user_id=tracker.owner.id, day=datetime(2026, 12, 3).date(),
                              notes_seconds=75, video_seconds=30, sections_completed=1,
                              lessons_completed=0))
    tracker.db.add(StudyActivityEvent(user_id=tracker.owner.id, day=datetime(2026, 12, 3).date(),
                                      occurred_at=datetime(2026, 12, 3, 18, 0), kind='notes',
                                      title='Database notes', detail='Section 1.1 viewed',
                                      active_seconds=75, event_id='event-1'))
    tracker.db.commit()

    month = tracker.client.get('/study-tracker/calendar?year=2026&month=12')
    assert month.status_code == 200
    statuses = {item['date']: item['status'] for item in month.json()['days']}
    assert statuses['2026-12-01'] == 'inactive'
    assert statuses['2026-12-03'] == 'active'
    assert statuses['2026-12-04'] == 'today-empty'
    assert statuses['2026-12-05'] == 'future'
    assert month.json()['timezone'] == 'Asia/Kolkata'

    created = tracker.client.post('/study-tracker/tasks', json={'day': '2026-12-03', 'title': 'Review joins'})
    assert created.status_code == 201
    task_id = created.json()['id']
    assert tracker.client.patch('/study-tracker/tasks/' + task_id, json={'completed': True}).json()['completed']
    detail = tracker.client.get('/study-tracker/days/2026-12-03').json()
    assert detail['tasks'] == [{'id': task_id, 'day': '2026-12-03', 'title': 'Review joins', 'completed': True}]
    assert any(item['title'] == 'Database notes' and item['active_seconds'] == 75 for item in detail['activities'])
    assert any(item['title'] == 'Course learning' and item['active_seconds'] == 30 for item in detail['activities'])

    tracker.actor[0] = tracker.other
    assert tracker.client.get('/study-tracker/days/2026-12-03').json()['tasks'] == []
    assert tracker.client.patch('/study-tracker/tasks/' + task_id, json={'completed': False}).status_code == 404
    assert tracker.client.delete('/study-tracker/tasks/' + task_id).status_code == 404
