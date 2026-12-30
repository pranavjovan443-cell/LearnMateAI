from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db, get_current_user
from app.models.models import User, Subject, Topic
from app.schemas.schemas import SubjectCreate, SubjectResponse, TopicCreate, TopicResponse

from app.services.subject_seed import seed_default_subjects_for_user, DEFAULT_SUBJECTS_CATALOG

router = APIRouter()

@router.get("/catalog")
def get_subject_catalog():
    """Returns the full catalog of preset subjects available for quick addition."""
    return DEFAULT_SUBJECTS_CATALOG

@router.post("/seed_defaults", response_model=List[SubjectResponse])
def seed_default_subjects(
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    """Seeds missing default subjects for current user."""
    seed_default_subjects_for_user(db, current_user.id)
    return db.query(Subject).filter(Subject.user_id == current_user.id).all()

@router.get("/", response_model=List[SubjectResponse])
def list_subjects(
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    if not subjects:
        seed_default_subjects_for_user(db, current_user.id)
        subjects = db.query(Subject).filter(Subject.user_id == current_user.id).all()
    return subjects

@router.post("/", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def create_subject(
    subject_in: SubjectCreate, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subject = Subject(
        user_id=current_user.id,
        title=subject_in.title,
        description=subject_in.description,
        code=subject_in.code,
        color=subject_in.color or "#4F46E5"
    )
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject

@router.get("/{subject_id}", response_model=SubjectResponse)
def get_subject(
    subject_id: int, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    return subject

@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    subject_id: int, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    db.delete(subject)
    db.commit()
    return None

@router.get("/{subject_id}/topics", response_model=List[TopicResponse])
def list_topics(
    subject_id: int, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    return db.query(Topic).filter(Topic.subject_id == subject_id).order_by(Topic.order).all()

@router.post("/{subject_id}/topics", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
def add_topic(
    subject_id: int, 
    topic_in: TopicCreate, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    subject = db.query(Subject).filter(Subject.id == subject_id, Subject.user_id == current_user.id).first()
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    
    topic = Topic(
        subject_id=subject.id,
        title=topic_in.title,
        description=topic_in.description,
        order=topic_in.order or 0,
        mastery_level=0.0,
        is_weak=False
    )
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic

@router.put("/topics/{topic_id}/mastery", response_model=TopicResponse)
def update_topic_mastery(
    topic_id: int, 
    mastery_level: float, 
    db: Session = Depends(get_db), 
    current_user: User = Depends(get_current_user)
):
    topic = db.query(Topic).filter(Topic.id == topic_id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    
    topic.mastery_level = max(0.0, min(100.0, mastery_level))
    topic.is_weak = topic.mastery_level < 50.0
    db.commit()
    db.refresh(topic)
    return topic
