from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.security import sanitize_text
from app.models.models import (
    AssessmentResult,
    KnowledgeEdge,
    LearningGoal,
    LearningMemory,
    Lesson,
    Subject,
    Topic,
    User,
)
from app.services.learning_engine import (
    build_learning_dna,
    compute_transparent_mastery,
    record_daily_progress,
)
from app.services.orchestrator import (
    AgentOrchestrator,
    generate_podcast_script,
    generate_whiteboard_diagram,
)

router = APIRouter()


class GoalCreateRequest(BaseModel):
    title: str
    description: Optional[str] = ""
    target_date: Optional[str] = None
    priority: Optional[str] = "medium"
    target_mastery: Optional[float] = 85.0
    subject_id: Optional[int] = None


class MemoryCreateRequest(BaseModel):
    memory_type: str = "preference"
    topic_name: str = "General"
    content: str


class WhiteboardRequest(BaseModel):
    topic: str
    style: str = "flowchart"  # flowchart | mindmap


class PodcastRequest(BaseModel):
    title: str
    notes: str


class FocusSessionRequest(BaseModel):
    minutes: int = 25
    topic: Optional[str] = "Deep Focus"


class ResearchRequest(BaseModel):
    query: str


@router.get("/mastery")
def get_mastery(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return compute_transparent_mastery(db, current_user.id)


@router.get("/learning-dna")
def get_learning_dna(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return build_learning_dna(db, current_user.id)


@router.get("/assessments")
def list_assessments(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rows = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.user_id == current_user.id)
        .order_by(AssessmentResult.created_at.desc())
        .limit(40)
        .all()
    )
    return [
        {
            "id": r.id,
            "assessment_type": r.assessment_type,
            "topic_name": r.topic_name,
            "score": r.score,
            "max_score": r.max_score,
            "percentage": r.percentage,
            "difficulty": r.difficulty,
            "feedback_summary": r.feedback_summary,
            "created_at": r.created_at,
        }
        for r in rows
    ]


@router.get("/goals")
def list_goals(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    goals = db.query(LearningGoal).filter(LearningGoal.user_id == current_user.id).order_by(LearningGoal.created_at.desc()).all()
    return [
        {
            "id": g.id,
            "title": g.title,
            "description": g.description,
            "target_date": g.target_date,
            "priority": g.priority,
            "target_mastery": g.target_mastery,
            "status": g.status,
        }
        for g in goals
    ]


@router.post("/goals", status_code=status.HTTP_201_CREATED)
def create_goal(body: GoalCreateRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    g = LearningGoal(
        user_id=current_user.id,
        subject_id=body.subject_id,
        title=sanitize_text(body.title, 200),
        description=sanitize_text(body.description, 800),
        target_date=body.target_date,
        priority=body.priority or "medium",
        target_mastery=body.target_mastery or 85.0,
    )
    db.add(g)
    db.commit()
    db.refresh(g)
    return {"id": g.id, "title": g.title, "status": g.status, "priority": g.priority}


@router.patch("/goals/{goal_id}/toggle")
def toggle_goal(goal_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    g = db.query(LearningGoal).filter(LearningGoal.id == goal_id, LearningGoal.user_id == current_user.id).first()
    if not g:
        raise HTTPException(status_code=404, detail="Goal not found.")
    g.status = "completed" if g.status != "completed" else "active"
    db.commit()
    return {"id": g.id, "status": g.status}


@router.get("/memories")
def list_memories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    mems = (
        db.query(LearningMemory)
        .filter(LearningMemory.user_id == current_user.id)
        .order_by(LearningMemory.importance.desc(), LearningMemory.updated_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": m.id,
            "memory_type": m.memory_type,
            "topic_name": m.topic_name,
            "content": m.content,
            "source": m.source,
            "importance": m.importance,
            "occurrences": m.occurrences,
            "updated_at": m.updated_at,
        }
        for m in mems
    ]


@router.post("/memories", status_code=status.HTTP_201_CREATED)
def add_memory(body: MemoryCreateRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = LearningMemory(
        user_id=current_user.id,
        memory_type=sanitize_text(body.memory_type, 40),
        topic_name=sanitize_text(body.topic_name, 150),
        content=sanitize_text(body.content, 800),
        source="manual",
        importance=4,
    )
    db.add(m)
    db.commit()
    db.refresh(m)
    return {"id": m.id, "memory_type": m.memory_type, "topic_name": m.topic_name, "content": m.content}


@router.delete("/memories/{mem_id}")
def delete_memory(mem_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = db.query(LearningMemory).filter(LearningMemory.id == mem_id, LearningMemory.user_id == current_user.id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Memory not found.")
    db.delete(m)
    db.commit()
    return {"status": "deleted"}


@router.get("/knowledge-graph")
def get_knowledge_graph(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Builds a structured knowledge graph strictly from user's persisted subjects, topics & edges."""
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    nodes = []
    edges = []
    for s_idx, subj in enumerate(subjects):
        s_node_id = f"s-{subj.id}"
        nodes.append(
            {
                "id": s_node_id,
                "label": subj.title,
                "kind": "subject",
                "color": subj.color or "#6366F1",
                "mastery": round(sum(t.mastery_level for t in subj.topics) / len(subj.topics), 1) if subj.topics else 0.0,
            }
        )
        prev_topic_node = None
        for t in sorted(subj.topics, key=lambda x: x.order):
            t_node_id = f"t-{t.id}"
            nodes.append(
                {
                    "id": t_node_id,
                    "label": t.title,
                    "kind": "topic",
                    "color": "#EF4444" if t.is_weak else ("#10B981" if t.mastery_level >= 75 else "#3B82F6"),
                    "mastery": t.mastery_level,
                    "is_weak": t.is_weak,
                    "subject_id": subj.id,
                }
            )
            edges.append({"source": s_node_id, "target": t_node_id, "label": "contains"})
            if prev_topic_node:
                edges.append({"source": prev_topic_node, "target": t_node_id, "label": "prerequisite"})
            prev_topic_node = t_node_id

    custom_edges = db.query(KnowledgeEdge).filter(KnowledgeEdge.user_id == current_user.id).all()
    for ce in custom_edges:
        edges.append({"source": f"t-{ce.source_topic_id}", "target": f"t-{ce.target_topic_id}", "label": ce.relation_type})

    return {"nodes": nodes, "edges": edges}


@router.get("/recommendations")
def get_recommendations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    s_ids = [s.id for s in subjects]
    topics = db.query(Topic).filter(Topic.subject_id.in_(s_ids)).all() if s_ids else []
    weak = sorted([t for t in topics if t.is_weak or t.mastery_level < 60], key=lambda x: x.mastery_level)
    recs = []
    for t in weak[:6]:
        subj = next((s for s in subjects if s.id == t.subject_id), None)
        prereqs = t.prerequisites or []
        recs.append(
            {
                "topic_id": t.id,
                "topic_title": t.title,
                "subject": subj.title if subj else "General",
                "mastery_level": t.mastery_level,
                "recommended_action": "Take an Easy adaptive quiz + review prerequisites" if t.mastery_level < 40 else "Practice 2 coding/MCQ drills and schedule SM-2 revision",
                "prerequisites": prereqs,
                "difficulty_target": "Easy" if t.mastery_level < 40 else "Medium",
            }
        )
    return {
        "recommendations": recs,
        "dna": build_learning_dna(db, current_user.id),
    }


@router.post("/whiteboard")
def create_whiteboard(body: WhiteboardRequest, current_user: User = Depends(get_current_user)):
    return generate_whiteboard_diagram(body.topic, body.style)


@router.post("/podcast")
def create_podcast(body: PodcastRequest, current_user: User = Depends(get_current_user)):
    script = generate_podcast_script(sanitize_text(body.title, 160), sanitize_text(body.notes, 8000))
    return {"title": body.title, "script": script, "tts_ready": True}


@router.post("/focus-session")
def log_focus_session(body: FocusSessionRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    mins = max(1, min(180, body.minutes))
    prog = record_daily_progress(db, current_user.id, study_minutes=mins, focus_sessions=1)
    return {
        "logged_minutes": mins,
        "today_study_minutes": prog.study_minutes,
        "focus_sessions_today": prog.focus_sessions,
        "streak_days": prog.streak_count,
    }


@router.post("/research")
def run_research(body: ResearchRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return AgentOrchestrator.run(
        db=db,
        user=current_user,
        prompt=sanitize_text(body.query, 2000),
        mode="advanced",
        requested_agent="research",
    )
