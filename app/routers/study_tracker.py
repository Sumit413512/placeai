from __future__ import annotations
from calendar import monthrange
from datetime import date, timedelta, timezone
import json
from typing import Literal
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.orm import Session
from app.database import get_db
from app.dependencies import require_student
from app.models import User, utcnow
from app.study_models import (StudyPlan, StudyGoal, NotebookProgress, StudyDaily, StudyTargets,
                              StudyTask, StudyActivityEvent)
from app import study_service as service, study_targets

router = APIRouter(prefix='/study-tracker', tags=['Study tracker'])


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)


class ZonedInput(Input):
    timezone: str = Field(default='Asia/Kolkata', max_length=64)

    @field_validator('timezone')
    @classmethod
    def valid_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise ValueError('Choose a valid time zone') from None
        return value


class PlanInput(ZonedInput):
    request_id: UUID = Field(default_factory=uuid4)
    title: str = Field(min_length=3,max_length=180)
    roadmap_id: str | None = Field(default=None,max_length=100)
    daily_minutes: int = Field(default=45,ge=5,le=480)
    target_date: date | None = None


class TargetCounts(Input):
    minutes: int = Field(default=0, ge=0, le=3360, strict=True)
    notes: int = Field(default=0, ge=0, le=500, strict=True)
    lessons: int = Field(default=0, ge=0, le=500, strict=True)
    mocks: int = Field(default=0, ge=0, le=100, strict=True)


class TargetsInput(ZonedInput):
    daily: TargetCounts
    weekly: TargetCounts
    reminders: bool = False


@router.put('/targets')
def save_targets(body: TargetsInput, user: User=Depends(require_student), db: Session=Depends(get_db)):
    service.lock_owner(db, user)
    row = db.get(StudyTargets, user.id)
    if row is None:
        existing_plan = db.query(StudyPlan).filter_by(user_id=user.id).order_by(StudyPlan.created_at).first()
        has_history = db.query(StudyDaily.user_id).filter_by(user_id=user.id).first() is not None
        zone = service.user_zone(db, user.id) if existing_plan or has_history else body.timezone
        row = StudyTargets(user_id=user.id, timezone=zone)
        db.add(row)
    today = service.local_day(utcnow(), row.timezone)
    if body.reminders and not row.reminders:
        row.reminder_start_day = today
    row.daily_json = json.dumps(body.daily.model_dump())
    row.weekly_json = json.dumps(body.weekly.model_dump())
    row.reminders = body.reminders
    db.commit()
    return study_targets.progress(db, user, today, row.timezone,
                                  service.mock_records(db, user, since=today-timedelta(days=6), zone=row.timezone))


class PlanUpdate(Input):
    daily_minutes: int = Field(ge=5,le=480)
    target_date: date | None = None
    paused: bool = False


class GoalInput(Input):
    kind: Literal['notes','video','mock','task','milestone']
    resource_id: str = Field(default='',max_length=100)
    title: str = Field(default='',max_length=240)
    target: int = Field(default=1,ge=1,le=1000)


class GoalUpdate(Input):
    completed: int = Field(ge=0,le=1000)


class ReadingInput(Input):
    section_key: str = Field(pattern=r'^\d{1,2}\.\d{1,2}$')
    completed: bool | None = None
    through: bool = False
    source: Literal['web','offline'] = 'web'
    active_seconds: int = Field(default=0,ge=0,le=60)
    event_id: UUID


class TaskInput(Input):
    day: date
    title: str = Field(min_length=1, max_length=240)


class TaskUpdate(Input):
    title: str | None = Field(default=None, min_length=1, max_length=240)
    completed: bool | None = None


TRACKING_ROLLOUT_DAY = date(2026, 10, 24)


def tracking_start(user, zone):
    account_day = service.local_day(user.created_at, zone) if user.created_at else TRACKING_ROLLOUT_DAY
    return max(TRACKING_ROLLOUT_DAY, account_day)


def task_data(row):
    return {'id': row.id, 'day': str(row.day), 'title': row.title, 'completed': row.completed}


@router.get('/calendar')
def calendar_month(year: int = Query(ge=2020, le=2100), month: int = Query(ge=1, le=12),
                   user: User = Depends(require_student), db: Session = Depends(get_db)):
    zone = service.user_zone(db, user.id)
    today = service.local_day(utcnow(), zone)
    started = tracking_start(user, zone)
    first = date(year, month, 1)
    last = date(year, month, monthrange(year, month)[1])
    rows = {row.day: row for row in db.query(StudyDaily).filter(
        StudyDaily.user_id == user.id, StudyDaily.day >= first, StudyDaily.day <= last).all()}
    mocks = service.mock_records(db, user, since=first, zone=zone)
    mock_days = set()
    for row in mocks:
        day = service.local_day(row.completed_at or row.created_at, zone)
        if day <= last:
            mock_days.add(day)
    days = []
    for number in range(1, last.day + 1):
        day = date(year, month, number)
        row = rows.get(day)
        has_activity = bool(row and (row.notes_seconds or row.video_seconds or row.sections_completed
                                     or row.lessons_completed)) or day in mock_days
        if day > today:
            status = 'future'
        elif has_activity:
            status = 'active'
        elif day < started:
            status = 'untracked'
        elif day < today:
            status = 'inactive'
        else:
            status = 'today-empty'
        days.append({'date': str(day), 'status': status})
    return {
        'year': year, 'month': month, 'days': days, 'today': str(today),
        'tracking_started': str(started), 'timezone': zone,
        'min_year': started.year, 'max_year': today.year + 1,
        'status_basis': ('Green means authenticated PlaceAI learning activity was recorded. Red is used only for '
                         'past dates on or after tracking began with no activity. Earlier dates are untracked.'),
    }


@router.get('/days/{day}')
def day_detail(day: date, user: User = Depends(require_student), db: Session = Depends(get_db)):
    zone = service.user_zone(db, user.id)
    today = service.local_day(utcnow(), zone)
    started = tracking_start(user, zone)
    tasks = db.query(StudyTask).filter_by(user_id=user.id, day=day).order_by(
        StudyTask.created_at, StudyTask.id).all()
    events = db.query(StudyActivityEvent).filter_by(user_id=user.id, day=day).order_by(
        StudyActivityEvent.occurred_at, StudyActivityEvent.id).all()
    activities = []
    logged = {'notes': 0, 'video': 0}
    local_zone = ZoneInfo(zone)
    for event in events:
        if event.kind in logged:
            logged[event.kind] += event.active_seconds
        moment = event.occurred_at.replace(tzinfo=timezone.utc).astimezone(local_zone)
        activities.append({
            'kind': event.kind, 'title': event.title, 'detail': event.detail,
            'active_seconds': event.active_seconds, 'captured_at': moment.isoformat(), 'source': 'event',
        })
    aggregate = db.get(StudyDaily, (user.id, day))
    if aggregate:
        for kind, total, title in (
            ('notes', aggregate.notes_seconds, 'Notes viewed'),
            ('video', aggregate.video_seconds, 'Course learning'),
        ):
            remainder = max(0, total - logged[kind])
            if remainder:
                activities.append({
                    'kind': kind, 'title': title,
                    'detail': 'Verified active time; item-level detail was not captured for this activity.',
                    'active_seconds': remainder, 'captured_at': None, 'source': 'daily_aggregate',
                })
        if aggregate.sections_completed:
            activities.append({
                'kind': 'notes', 'title': 'Note sections completed',
                'detail': f'{aggregate.sections_completed} completed', 'active_seconds': 0,
                'captured_at': None, 'source': 'daily_aggregate',
            })
        if aggregate.lessons_completed:
            activities.append({
                'kind': 'video', 'title': 'Course lessons completed',
                'detail': f'{aggregate.lessons_completed} video and quiz completions', 'active_seconds': 0,
                'captured_at': None, 'source': 'daily_aggregate',
            })
    for mock in service.mock_records(db, user, since=day, zone=zone):
        completed = mock.completed_at or mock.created_at
        if service.local_day(completed, zone) != day:
            continue
        moment = completed.replace(tzinfo=timezone.utc).astimezone(local_zone)
        activities.append({
            'kind': 'mock', 'title': 'Mock interview completed',
            'detail': 'Completed PlaceAI interview practice', 'active_seconds': 0,
            'captured_at': moment.isoformat(), 'source': 'mock_interview',
        })
    activities.sort(key=lambda item: item['captured_at'] or '')
    return {
        'date': str(day), 'timezone': zone, 'today': str(today), 'tracking_started': str(started),
        'tasks': [task_data(row) for row in tasks], 'activities': activities,
        'activity_available': day >= started and day <= today,
        'activity_basis': ('Active time counts bounded note-reading and video-playback intervals only. Paused, idle, '
                           'background, seeking and offline time are not counted. Detailed event names are shown only '
                           'where they were captured; older totals remain labelled as aggregates.'),
    }


@router.post('/tasks', status_code=201)
def create_task(body: TaskInput, user: User = Depends(require_student), db: Session = Depends(get_db)):
    service.lock_owner(db, user)
    if db.query(StudyTask.id).filter_by(user_id=user.id, day=body.day).count() >= 100:
        raise HTTPException(409, 'You can keep up to 100 tasks on one date')
    row = StudyTask(user_id=user.id, day=body.day, title=body.title)
    db.add(row); db.commit(); db.refresh(row)
    return task_data(row)


@router.patch('/tasks/{identifier}')
def update_task(identifier: str, body: TaskUpdate, user: User = Depends(require_student),
                db: Session = Depends(get_db)):
    service.lock_owner(db, user)
    row = db.query(StudyTask).filter_by(id=identifier, user_id=user.id).first()
    if not row:
        raise HTTPException(404, 'Task not found')
    changes = body.model_dump(exclude_none=True)
    if not changes:
        raise HTTPException(422, 'Choose a task change')
    for key, value in changes.items():
        setattr(row, key, value)
    db.commit()
    return task_data(row)


@router.delete('/tasks/{identifier}', status_code=204)
def delete_task(identifier: str, user: User = Depends(require_student), db: Session = Depends(get_db)):
    service.lock_owner(db, user)
    row = db.query(StudyTask).filter_by(id=identifier, user_id=user.id).first()
    if not row:
        raise HTTPException(404, 'Task not found')
    db.delete(row); db.commit()


def owned_plan(db, identifier, user):
    row = db.query(StudyPlan).filter_by(id=identifier,user_id=user.id).first()
    if not row: raise HTTPException(404,'Study plan not found')
    return row


@router.get('')
def overview(user:User=Depends(require_student),db:Session=Depends(get_db)):
    mocks = service.mock_records(db,user)
    plans = db.query(StudyPlan).filter_by(user_id=user.id).order_by(StudyPlan.created_at.desc()).limit(20).all()
    zone = service.user_zone(db,user.id); today=service.local_day(utcnow(),zone)
    daily = {row.day:row for row in db.query(StudyDaily).filter(StudyDaily.user_id==user.id,StudyDaily.day>=today-timedelta(days=27)).all()}
    mock_days = {}
    for row in mocks:
        day=service.local_day(row.completed_at or row.created_at,zone);mock_days[day]=mock_days.get(day,0)+1
    days=[]
    for offset in range(27,-1,-1):
        day=today-timedelta(days=offset); row=daily.get(day)
        days.append({'date':str(day),'minutes':round(((row.notes_seconds+row.video_seconds) if row else 0)/60,1),
                     'sections_completed':row.sections_completed if row else 0,
                     'lessons_completed':row.lessons_completed if row else 0,'mock_sessions':mock_days.get(day,0)})
    active=lambda item:item['minutes']>0 or item['sections_completed']>0 or item['mock_sessions'] or item['lessons_completed']>0
    streak=0
    for item in reversed(days if active(days[-1]) else days[:-1]):
        if not active(item):break
        streak+=1
    return {'plans':[service.plan_data(db,p,user,mocks) for p in plans], 'daily':days,'timezone':zone,
            'targets':study_targets.progress(db,user,today,zone,mocks),
            'today_minutes':days[-1]['minutes'],'average_daily_minutes':round(sum(d['minutes'] for d in days[-7:])/7,1),
            'active_days':sum(active(d) for d in days),'streak_days':streak,'completed_mock_sessions':len(mocks),
            'activity_basis':'Study time includes active reading and playback. Offline reading records completed sections only. Older mock interviews use their session date.'}


@router.get('/resources')
def resources(user:User=Depends(require_student),db:Session=Depends(get_db)):
    return service.resource_catalog(db,user)


@router.post('/plans',status_code=201)
def create_plan(body:PlanInput,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user)
    existing_request=db.query(StudyPlan).filter_by(user_id=user.id,request_id=str(body.request_id)).first()
    if existing_request:
        if any(getattr(existing_request,k)!=getattr(body,k) for k in ('title','roadmap_id','daily_minutes','target_date')):
            raise HTTPException(409,'This request identifier already belongs to another study plan')
        return service.plan_data(db,existing_request,user,service.mock_records(db,user))
    if db.query(StudyPlan).filter_by(user_id=user.id).count()>=20:raise HTTPException(409,'You can keep up to 20 study plans')
    if body.roadmap_id:service.owned_roadmap(db,body.roadmap_id,user)
    # One calendar convention per student avoids splitting the same activity across days.
    existing=db.query(StudyPlan).filter_by(user_id=user.id).order_by(StudyPlan.created_at).first()
    data=body.model_dump()
    data['request_id']=str(body.request_id)
    if existing or db.get(StudyTargets, user.id) or db.query(StudyDaily.user_id).filter_by(user_id=user.id).first():
        data['timezone']=service.user_zone(db,user.id)
    if body.target_date and body.target_date < service.local_day(utcnow(), data['timezone']):
        raise HTTPException(422, 'Choose today or a future target date')
    row=StudyPlan(user_id=user.id,**data);db.add(row);db.commit()
    return service.plan_data(db,row,user,service.mock_records(db,user))


@router.patch('/plans/{identifier}')
def update_plan(identifier:str,body:PlanUpdate,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user);row=owned_plan(db,identifier,user)
    for key,value in body.model_dump().items():setattr(row,key,value)
    db.commit();return service.plan_data(db,row,user,service.mock_records(db,user))


@router.post('/plans/{identifier}/goals',status_code=201)
def add_goal(identifier:str,body:GoalInput,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user);plan=owned_plan(db,identifier,user)
    if db.query(StudyGoal).filter_by(plan_id=plan.id).count()>=30:raise HTTPException(409,'A plan can contain up to 30 goals')
    resource,title,target=body.resource_id,body.title,body.target
    if body.kind=='notes':
        book=service.notebook(db,resource,user);outline=service.sections(book)
        if not outline:raise HTTPException(409,'Wait until the complete notebook is ready')
        title,target=book.title,len(outline)
    elif body.kind=='video':
        from app.routers.learning_video import owner_course,course_data
        course=owner_course(db,resource,user);data=course_data(db,course,user)
        if not data['course_ready']:raise HTTPException(409,'Wait until the complete course is ready')
        title,target=course.title,len(data['lessons'])
    elif body.kind=='mock':resource,title='mock-interview','Mock interview practice'
    elif body.kind=='milestone':
        if not plan.roadmap_id:raise HTTPException(422,'Link a roadmap before adding its outcomes')
        source=service.owned_roadmap(db,plan.roadmap_id,user)
        milestone=next((m for m in service.roadmap_milestones(source) if m['key']==resource),None)
        if not milestone:raise HTTPException(422,'Choose an outcome from the linked roadmap')
        title,target=milestone['title'],1
    else:
        if len(title)<3:raise HTTPException(422,'Describe your task in at least three characters')
        resource=title.casefold()[:100]
    existing=db.query(StudyGoal).filter_by(plan_id=plan.id,kind=body.kind,resource_id=resource).first()
    if existing:return service.goal_data(db,existing,user,service.mock_records(db,user))
    row=StudyGoal(plan_id=plan.id,kind=body.kind,resource_id=resource,title=title,target=target)
    db.add(row);db.commit();return service.goal_data(db,row,user,service.mock_records(db,user))


@router.patch('/goals/{identifier}')
def update_goal(identifier:str,body:GoalUpdate,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user)
    row=db.query(StudyGoal).join(StudyPlan).filter(StudyGoal.id==identifier,StudyPlan.user_id==user.id).first()
    if not row:raise HTTPException(404,'Goal not found')
    if row.kind not in {'task','milestone'}:raise HTTPException(409,'This goal updates from the linked learning activity')
    if body.completed>row.target:raise HTTPException(422,'Completed units cannot exceed your goal')
    row.manual_completed=body.completed;db.commit();return service.goal_data(db,row,user,service.mock_records(db,user))


@router.delete('/goals/{identifier}',status_code=204)
def remove_goal(identifier:str,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user)
    row=db.query(StudyGoal).join(StudyPlan).filter(StudyGoal.id==identifier,StudyPlan.user_id==user.id).first()
    if not row:raise HTTPException(404,'Goal not found')
    db.delete(row);db.commit()


@router.get('/notes/{identifier}')
def reading(identifier:str,user:User=Depends(require_student),db:Session=Depends(get_db)):
    return service.reading_data(db,service.notebook(db,identifier,user))


@router.put('/notes/{identifier}')
def save_reading(identifier:str,body:ReadingInput,user:User=Depends(require_student),db:Session=Depends(get_db)):
    service.lock_owner(db,user);book=service.notebook(db,identifier,user);outline=service.sections(book)
    keys=[s['key'] for s in outline]
    if body.section_key not in keys:raise HTTPException(422,'Choose an existing section of the complete notebook')
    if body.through and body.completed is not True:raise HTTPException(422,'Mark-through requires explicit completion')
    row=db.get(NotebookProgress,(identifier,body.section_key))
    if row and row.last_event_id==str(body.event_id):return service.reading_data(db,book)
    now=utcnow();daily=service.day_row(db,user.id,now)
    elapsed=max(0,(now-daily.last_pulse_at).total_seconds()) if daily.last_pulse_at else 0
    credited=int(min(body.active_seconds,elapsed,60)) if body.source=='web' else 0
    daily.notes_seconds+=credited
    daily.last_pulse_at=now
    selected=keys[:keys.index(body.section_key)+1] if body.through else [body.section_key]
    book.last_read_section=body.section_key
    changed=0
    for key in selected:
        item=db.get(NotebookProgress,(identifier,key))
        if item is None:
            item=NotebookProgress(notebook_id=identifier,section_key=key,completed=False);db.add(item)
        if body.completed is not None and item.completed!=body.completed:
            if body.completed:daily.sections_completed+=1;item.completed_at=now
            elif item.completed_at:
                old=db.get(StudyDaily,(user.id,service.local_day(item.completed_at,service.user_zone(db,user.id))))
                if old:old.sections_completed=max(0,old.sections_completed-1)
                item.completed_at=None
            item.completed=body.completed
            changed+=1
        item.source,item.last_read_at,item.last_event_id=body.source,now,str(body.event_id)
    if credited or changed:
        action = (f'{changed} section{"s" if changed != 1 else ""} completion updated' if changed
                  else f'Section {body.section_key} viewed')
        service.record_activity(db,user,now,kind='notes',title=book.title,detail=action,
                                resource_id=book.id,active_seconds=credited,event_id=body.event_id)
    db.commit();return service.reading_data(db,book)
