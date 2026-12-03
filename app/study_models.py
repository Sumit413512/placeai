"""Private study plans and self-reported reading, separate from assessment scores."""
from sqlalchemy import Boolean, Column, Date, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from app.database import Base
from app.models import generate_uuid, utcnow


class StudyPlan(Base):
    __tablename__ = 'study_plans'
    __table_args__ = (Index('ix_study_plan_owner', 'user_id', 'created_at'),
                     UniqueConstraint('user_id','request_id',name='uq_study_plan_request'))
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = Column(String(180), nullable=False)
    request_id = Column(String(36), nullable=False, default=generate_uuid)
    # Provenance only: deleting a source roadmap must not erase a student's plan.
    roadmap_id = Column(String)
    daily_minutes = Column(Integer, nullable=False, default=45)
    target_date = Column(Date)
    timezone = Column(String(64), nullable=False, default='Asia/Kolkata')
    paused = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class StudyGoal(Base):
    __tablename__ = 'study_goals'
    __table_args__ = (UniqueConstraint('plan_id', 'kind', 'resource_id', name='uq_study_goal_resource'),)
    id = Column(String, primary_key=True, default=generate_uuid)
    plan_id = Column(String, ForeignKey('study_plans.id', ondelete='CASCADE'), nullable=False, index=True)
    kind = Column(String(20), nullable=False)
    resource_id = Column(String(100), nullable=False)
    title = Column(String(240), nullable=False)
    target = Column(Integer, nullable=False)
    manual_completed = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, nullable=False, default=utcnow)


class NotebookProgress(Base):
    __tablename__ = 'learning_notebook_progress'
    notebook_id = Column(String, ForeignKey('learning_notebooks.id', ondelete='CASCADE'), primary_key=True)
    section_key = Column(String(24), primary_key=True)
    completed = Column(Boolean, nullable=False, default=False)
    completed_at = Column(DateTime)
    last_read_at = Column(DateTime, nullable=False, default=utcnow)
    source = Column(String(12), nullable=False, default='web')
    last_event_id = Column(String(36))


class StudyDaily(Base):
    __tablename__ = 'study_daily_activity'
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    day = Column(Date, primary_key=True)
    notes_seconds = Column(Integer, nullable=False, default=0)
    video_seconds = Column(Integer, nullable=False, default=0)
    lessons_completed = Column(Integer, nullable=False, default=0, server_default="0")
    sections_completed = Column(Integer, nullable=False, default=0)
    last_pulse_at = Column(DateTime)


class StudyTargets(Base):
    __tablename__ = 'study_targets'
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    daily_json = Column(Text, nullable=False, default='{}')
    weekly_json = Column(Text, nullable=False, default='{}')
    timezone = Column(String(64), nullable=False, default='Asia/Kolkata')
    reminders = Column(Boolean, nullable=False, default=False)
    reminder_start_day = Column(Date)
    last_digest_day = Column(Date)


class StudyTask(Base):
    """A private, date-specific student to-do item."""
    __tablename__ = 'study_tasks'
    __table_args__ = (Index('ix_study_task_owner_day', 'user_id', 'day', 'created_at'),)
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    day = Column(Date, nullable=False)
    title = Column(String(240), nullable=False)
    completed = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, default=utcnow)
    updated_at = Column(DateTime, nullable=False, default=utcnow, onupdate=utcnow)


class StudyActivityEvent(Base):
    """Bounded, authenticated detail for learning actions captured after rollout."""
    __tablename__ = 'study_activity_events'
    __table_args__ = (
        Index('ix_study_event_owner_day', 'user_id', 'day', 'occurred_at'),
        UniqueConstraint('user_id', 'event_id', name='uq_study_activity_event'),
    )
    id = Column(String, primary_key=True, default=generate_uuid)
    user_id = Column(String, ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    day = Column(Date, nullable=False)
    occurred_at = Column(DateTime, nullable=False, default=utcnow)
    kind = Column(String(24), nullable=False)
    title = Column(String(240), nullable=False)
    detail = Column(String(240), nullable=False, default='')
    resource_id = Column(String(100))
    active_seconds = Column(Integer, nullable=False, default=0)
    event_id = Column(String(64), nullable=False)
