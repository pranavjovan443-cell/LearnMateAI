from datetime import datetime, timedelta, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import StudyPlan, StudySchedule, StudyTask, Subject, Topic, User
from app.services.ai_service import ai_service

router = APIRouter()


class StudyPlanCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    title: str
    target_exam: str
    target_date: str
    daily_study_hours: float = 2.0


class ScheduleCreateRequest(BaseModel):
    title: str
    cadence: str = "weekly"  # daily, weekly, monthly
    daily_hours: float = 2.0
    priority: str = "high"


class TaskCreateRequest(BaseModel):
    title: str
    description: Optional[str] = ""
    task_type: Optional[str] = "Concept Learning"
    due_date: str
    reminder_time: Optional[str] = "19:00"
    estimated_minutes: Optional[int] = 45
    priority: Optional[str] = "medium"
    subject_id: Optional[int] = None


@router.get("/")
def list_plans(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    plans = (
        db.query(StudyPlan)
        .filter(StudyPlan.user_id == current_user.id)
        .order_by(StudyPlan.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "title": p.title,
            "target_exam": p.target_exam,
            "target_date": p.target_date,
            "daily_study_hours": p.daily_study_hours,
            "daily_tasks": p.daily_tasks,
            "status": p.status,
            "created_at": p.created_at,
        }
        for p in plans
    ]


@router.post("/generate", status_code=status.HTTP_201_CREATED)
def generate_study_plan(
    req: StudyPlanCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tasks = ai_service.generate_study_plan(
        title=req.title,
        target_exam=req.target_exam,
        target_date=req.target_date,
        daily_hours=req.daily_study_hours,
    )
    plan = StudyPlan(
        user_id=current_user.id,
        subject_id=req.subject_id,
        title=sanitize_text(req.title, 200),
        target_exam=sanitize_text(req.target_exam, 160),
        target_date=req.target_date,
        daily_study_hours=req.daily_study_hours,
        daily_tasks=tasks,
        status="active",
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)

    # Also sync concrete StudyTask records with deadlines
    today = datetime.now(timezone.utc).date()
    for t in tasks:
        due = (today + timedelta(days=max(0, int(t.get("day", 1)) - 1))).isoformat()
        db.add(
            StudyTask(
                user_id=current_user.id,
                subject_id=req.subject_id,
                title=f"{req.title}: {t.get('topic', 'Study')}",
                description=t.get("description", ""),
                task_type=t.get("task_type", "Concept Learning"),
                due_date=due,
                estimated_minutes=int(float(t.get("hours", req.daily_study_hours)) * 60),
                priority="high" if t.get("day", 1) <= 2 else "medium",
            )
        )
    db.commit()
    return {
        "id": plan.id,
        "title": plan.title,
        "target_exam": plan.target_exam,
        "target_date": plan.target_date,
        "daily_study_hours": plan.daily_study_hours,
        "daily_tasks": plan.daily_tasks,
        "status": plan.status,
        "created_at": plan.created_at,
    }


@router.get("/schedules")
def list_schedules(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    items = (
        db.query(StudySchedule)
        .filter(StudySchedule.user_id == current_user.id)
        .order_by(StudySchedule.created_at.desc())
        .all()
    )
    return [
        {
            "id": s.id,
            "title": s.title,
            "cadence": s.cadence,
            "start_date": s.start_date,
            "end_date": s.end_date,
            "daily_hours": s.daily_hours,
            "priority": s.priority,
            "status": s.status,
            "tasks_count": len(s.tasks),
        }
        for s in items
    ]


@router.post("/schedules/generate", status_code=status.HTTP_201_CREATED)
def generate_adaptive_schedule(
    req: ScheduleCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = datetime.now(timezone.utc).date()
    span = {"daily": 1, "weekly": 7, "monthly": 28}.get(req.cadence.lower(), 7)
    end_date = today + timedelta(days=span - 1)

    sched = StudySchedule(
        user_id=current_user.id,
        title=sanitize_text(req.title, 200),
        cadence=req.cadence.lower(),
        start_date=today.isoformat(),
        end_date=end_date.isoformat(),
        daily_hours=req.daily_hours,
        priority=req.priority,
    )
    db.add(sched)
    db.commit()
    db.refresh(sched)

    # Pull user's real weak topics first so schedule prioritizes them!
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    s_ids = [s.id for s in subjects]
    topics = (
        db.query(Topic)
        .filter(Topic.subject_id.in_(s_ids))
        .order_by(Topic.is_weak.desc(), Topic.mastery_level.asc())
        .limit(span)
        .all()
        if s_ids else []
    )
    task_types = ["Concept Learning", "Active Recall", "Hands-on Practice", "Mock Quiz", "Revision"]
    created_tasks = []
    for day_offset in range(min(span, 10)):
        due = (today + timedelta(days=day_offset)).isoformat()
        tp = topics[day_offset % len(topics)].title if topics else f"{req.title} — Session {day_offset + 1}"
        t = StudyTask(
            user_id=current_user.id,
            schedule_id=sched.id,
            title=tp,
            description=f"Adaptive {req.cadence} slot prioritizing weak/pending topics.",
            task_type=task_types[day_offset % len(task_types)],
            due_date=due,
            reminder_time="19:00",
            estimated_minutes=max(20, int(req.daily_hours * 60)),
            priority="high" if (topics and day_offset < 2) else req.priority,
        )
        db.add(t)
        created_tasks.append(t)
    db.commit()
    return {"id": sched.id, "title": sched.title, "cadence": sched.cadence, "tasks_created": len(created_tasks)}


@router.get("/tasks")
def list_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    tasks = (
        db.query(StudyTask)
        .filter(StudyTask.user_id == current_user.id)
        .order_by(StudyTask.is_completed.asc(), StudyTask.due_date.asc())
        .all()
    )
    return [
        {
            "id": t.id,
            "title": t.title,
            "description": t.description,
            "task_type": t.task_type,
            "due_date": t.due_date,
            "reminder_time": t.reminder_time,
            "estimated_minutes": t.estimated_minutes,
            "priority": t.priority,
            "is_completed": t.is_completed,
            "reschedule_count": t.reschedule_count or 0,
        }
        for t in tasks
    ]


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(
    req: TaskCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    t = StudyTask(
        user_id=current_user.id,
        subject_id=req.subject_id,
        title=sanitize_text(req.title, 200),
        description=sanitize_text(req.description, 800),
        task_type=req.task_type or "Concept Learning",
        due_date=req.due_date,
        reminder_time=req.reminder_time,
        estimated_minutes=max(10, min(360, req.estimated_minutes or 45)),
        priority=req.priority or "medium",
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return {"id": t.id, "title": t.title, "due_date": t.due_date, "is_completed": t.is_completed}


@router.patch("/tasks/{task_id}/toggle")
def toggle_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    t = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found.")
    t.is_completed = not t.is_completed
    t.completed_at = datetime.now(timezone.utc).replace(tzinfo=None) if t.is_completed else None
    db.commit()
    return {"id": t.id, "is_completed": t.is_completed}


@router.delete("/tasks/{task_id}")
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    t = db.query(StudyTask).filter(StudyTask.id == task_id, StudyTask.user_id == current_user.id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found.")
    db.delete(t)
    db.commit()
    return {"status": "deleted", "id": task_id}


@router.post("/tasks/auto-reschedule")
def auto_reschedule_overdue(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    today = datetime.now(timezone.utc).date()
    today_str = today.isoformat()
    overdue = (
        db.query(StudyTask)
        .filter(
            StudyTask.user_id == current_user.id,
            StudyTask.is_completed == False,  # noqa: E712
            StudyTask.due_date < today_str,
        )
        .order_by(StudyTask.priority.desc(), StudyTask.due_date.asc())
        .all()
    )
    moved = []
    for idx, t in enumerate(overdue):
        new_due = (today + timedelta(days=idx % 3)).isoformat()
        t.due_date = new_due
        t.reschedule_count = (t.reschedule_count or 0) + 1
        moved.append({"id": t.id, "title": t.title, "new_due_date": new_due})
    db.commit()
    return {"rescheduled_count": len(moved), "tasks": moved}
