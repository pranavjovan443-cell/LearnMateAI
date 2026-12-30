from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow() -> datetime:
    """Naive UTC timestamp compatible with both SQLite and PostgreSQL columns."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# ---------------------------------------------------------------------------
# 1. Users, Profiles, Preferences, Sessions, Password Resets
# ---------------------------------------------------------------------------
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=False)
    role = Column(String(32), default="student", index=True)  # student, admin
    is_active = Column(Boolean, default=True)
    education_level = Column(String(100), default="Undergraduate")
    course = Column(String(150), default="Computer Science")
    semester = Column(String(80), default="Semester 4")
    target_exam = Column(String(150), default="End Term Exams")
    daily_goal_minutes = Column(Integer, default=60)
    onboarding_completed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    last_login_at = Column(DateTime, nullable=True)

    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences = relationship("UserPreference", back_populates="user", uselist=False, cascade="all, delete-orphan")
    sessions = relationship("UserSession", back_populates="user", cascade="all, delete-orphan")
    subjects = relationship("Subject", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("Conversation", back_populates="user", cascade="all, delete-orphan")
    quizzes = relationship("Quiz", back_populates="user", cascade="all, delete-orphan")
    flashcards = relationship("Flashcard", back_populates="user", cascade="all, delete-orphan")
    study_plans = relationship("StudyPlan", back_populates="user", cascade="all, delete-orphan")
    study_schedules = relationship("StudySchedule", back_populates="user", cascade="all, delete-orphan")
    study_tasks = relationship("StudyTask", back_populates="user", cascade="all, delete-orphan")
    progress_records = relationship("Progress", back_populates="user", cascade="all, delete-orphan")
    bookmarks = relationship("Bookmark", back_populates="user", cascade="all, delete-orphan")
    goals = relationship("LearningGoal", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("LearningMemory", back_populates="user", cascade="all, delete-orphan")
    assessments = relationship("AssessmentResult", back_populates="user", cascade="all, delete-orphan")
    coding_projects = relationship("CodingProject", back_populates="user", cascade="all, delete-orphan")
    interview_sessions = relationship("InterviewSession", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    bio = Column(Text, default="")
    institution = Column(String(200), default="")
    career_target = Column(String(200), default="Software Engineer")
    preferred_languages = Column(JSON, default=list)  # e.g. ["python", "cpp", "sql"]
    weekly_available_hours = Column(Float, default=14.0)
    strengths = Column(JSON, default=list)
    focus_areas = Column(JSON, default=list)
    resume_text = Column(Text, default="")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="profile")


class UserPreference(Base):
    __tablename__ = "user_preferences"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    default_teaching_mode = Column(String(50), default="beginner")
    learning_style = Column(String(50), default="visual_hands_on")  # visual, reading, hands_on, socratic, mixed
    preferred_pace = Column(String(30), default="moderate")  # relaxed, moderate, intensive
    daily_reminder_time = Column(String(16), default="19:00")
    voice_enabled = Column(Boolean, default=True)
    tts_rate = Column(Float, default=1.0)
    focus_pomodoro_minutes = Column(Integer, default=25)
    theme = Column(String(20), default="dark")
    email_notifications = Column(Boolean, default=True)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="preferences")


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    refresh_token_hash = Column(String(128), unique=True, index=True, nullable=False)
    user_agent = Column(String(255), default="Unknown Device")
    ip_address = Column(String(64), default="")
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    last_used_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="sessions")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)


# ---------------------------------------------------------------------------
# 2. Curriculum, Roadmap, Lessons, Knowledge Graph
# ---------------------------------------------------------------------------
class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    code = Column(String(50), nullable=True)
    color = Column(String(32), default="#6366F1")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="subjects")
    topics = relationship("Topic", back_populates="subject", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="subject")
    quizzes = relationship("Quiz", back_populates="subject")
    flashcards = relationship("Flashcard", back_populates="subject")


class Topic(Base):
    __tablename__ = "topics"

    id = Column(Integer, primary_key=True, index=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    order = Column(Integer, default=0)
    mastery_level = Column(Float, default=0.0)  # Computed transparently from persisted records
    is_weak = Column(Boolean, default=False, index=True)
    difficulty = Column(String(32), default="Medium")
    prerequisites = Column(JSON, default=list)  # list of topic titles/ids
    attempts_count = Column(Integer, default=0)
    correct_count = Column(Integer, default=0)
    last_practiced_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    subject = relationship("Subject", back_populates="topics")
    lessons = relationship("Lesson", back_populates="topic", cascade="all, delete-orphan")


class Lesson(Base):
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    summary = Column(Text, default="")
    content_markdown = Column(Text, default="")
    estimated_minutes = Column(Integer, default=20)
    order = Column(Integer, default=0)
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    topic = relationship("Topic", back_populates="lessons")


class KnowledgeEdge(Base):
    __tablename__ = "knowledge_edges"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="CASCADE"), index=True, nullable=True)
    source_topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    target_topic_id = Column(Integer, ForeignKey("topics.id", ondelete="CASCADE"), nullable=False)
    relation_type = Column(String(50), default="prerequisite")  # prerequisite, related, extends
    weight = Column(Float, default=1.0)


# ---------------------------------------------------------------------------
# 3. Goals, Progress & Long-Term AI Memory
# ---------------------------------------------------------------------------
class LearningGoal(Base):
    __tablename__ = "learning_goals"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    target_date = Column(String(32), nullable=True)
    priority = Column(String(20), default="medium")  # low, medium, high
    target_mastery = Column(Float, default=80.0)
    status = Column(String(30), default="active", index=True)  # active, completed, paused
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="goals")


class LearningMemory(Base):
    __tablename__ = "learning_memories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    memory_type = Column(String(50), index=True, nullable=False)
    # completed_topic, preference, misconception, assessment_insight, goal, weakness
    topic_name = Column(String(200), default="General")
    content = Column(Text, nullable=False)
    source = Column(String(60), default="chat")  # chat, quiz, coding, onboarding, manual
    importance = Column(Integer, default=3)  # 1-5
    occurrences = Column(Integer, default=1)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="memories")


class Progress(Base):
    __tablename__ = "progress"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_progress_user_date"),)

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    date = Column(String(16), nullable=False)  # YYYY-MM-DD
    study_minutes = Column(Integer, default=0)
    questions_solved = Column(Integer, default=0)
    quizzes_completed = Column(Integer, default=0)
    flashcards_reviewed = Column(Integer, default=0)
    focus_sessions = Column(Integer, default=0)
    streak_count = Column(Integer, default=1)

    user = relationship("User", back_populates="progress_records")


# ---------------------------------------------------------------------------
# 4. Documents & RAG Vector Chunks
# ---------------------------------------------------------------------------
class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_type = Column(String(20), default="pdf")
    file_size = Column(Integer, default=0)
    page_count = Column(Integer, default=1)
    word_count = Column(Integer, default=0)
    summary_short = Column(Text, nullable=True)
    summary_detailed = Column(Text, nullable=True)
    summary_exam = Column(Text, nullable=True)
    key_points = Column(JSON, nullable=True)
    podcast_script = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="documents")
    subject = relationship("Subject", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document", cascade="all, delete-orphan")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    page_number = Column(Integer, default=1)
    text = Column(Text, nullable=False)
    embedding_json = Column(JSON, nullable=True)

    document = relationship("Document", back_populates="chunks")


# ---------------------------------------------------------------------------
# 5. Conversations & Multi-Agent Messages
# ---------------------------------------------------------------------------
class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), default="Study Doubt Session")
    level = Column(String(40), default="beginner")
    # beginner, intermediate, advanced, socratic, interview, exam_prep, practical, revision
    active_agent = Column(String(40), default="tutor")
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id", ondelete="CASCADE"), index=True, nullable=False)
    sender = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    code_snippet = Column(Text, nullable=True)
    follow_ups = Column(JSON, nullable=True)
    practice_question = Column(Text, nullable=True)
    agent_used = Column(String(40), default="tutor")
    mode = Column(String(40), default="beginner")
    confidence_level = Column(String(40), default="structured_curriculum")
    citations = Column(JSON, nullable=True)
    provider = Column(String(30), default="local_engine")
    created_at = Column(DateTime, default=utcnow)

    conversation = relationship("Conversation", back_populates="messages")


# ---------------------------------------------------------------------------
# 6. Quizzes, Questions, Attempts & Unified Assessments
# ---------------------------------------------------------------------------
class Quiz(Base):
    __tablename__ = "quizzes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    difficulty = Column(String(32), default="Medium")
    time_limit_minutes = Column(Integer, default=15)
    quiz_mode = Column(String(32), default="standard")  # standard, adaptive, retest
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="quizzes")
    subject = relationship("Subject", back_populates="quizzes")
    questions = relationship("QuizQuestion", back_populates="quiz", cascade="all, delete-orphan")
    attempts = relationship("QuizAttempt", back_populates="quiz", cascade="all, delete-orphan")


class QuizQuestion(Base):
    __tablename__ = "quiz_questions"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), index=True, nullable=False)
    question_text = Column(Text, nullable=False)
    question_type = Column(String(32), default="mcq")  # mcq, descriptive, coding, true_false
    options = Column(JSON, nullable=True)
    correct_answer = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    topic_name = Column(String(150), default="General")
    difficulty = Column(String(32), default="Medium")

    quiz = relationship("Quiz", back_populates="questions")


class QuizAttempt(Base):
    __tablename__ = "quiz_attempts"

    id = Column(Integer, primary_key=True, index=True)
    quiz_id = Column(Integer, ForeignKey("quizzes.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    score = Column(Integer, nullable=False)
    total_questions = Column(Integer, nullable=False)
    accuracy_percentage = Column(Float, default=0.0)
    time_taken_seconds = Column(Integer, default=0)
    user_answers = Column(JSON, nullable=False)
    question_results = Column(JSON, default=list)
    weak_topics = Column(JSON, default=list)
    completed_at = Column(DateTime, default=utcnow)

    quiz = relationship("Quiz", back_populates="attempts")


class AssessmentResult(Base):
    __tablename__ = "assessment_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    assessment_type = Column(String(40), index=True, nullable=False)  # quiz, coding, interview
    reference_id = Column(Integer, nullable=True)
    topic_name = Column(String(200), default="General")
    score = Column(Float, nullable=False)
    max_score = Column(Float, nullable=False)
    percentage = Column(Float, nullable=False)
    difficulty = Column(String(32), default="Medium")
    feedback_summary = Column(Text, default="")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="assessments")


# ---------------------------------------------------------------------------
# 7. Spaced Repetition Flashcards
# ---------------------------------------------------------------------------
class Flashcard(Base):
    __tablename__ = "flashcards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    front = Column(Text, nullable=False)
    back = Column(Text, nullable=False)
    topic_name = Column(String(200), default="General")
    difficulty = Column(String(20), default="medium")
    is_bookmarked = Column(Boolean, default=False)
    # SM-2 spaced repetition state
    ease_factor = Column(Float, default=2.5)
    interval_days = Column(Integer, default=0)
    repetitions = Column(Integer, default=0)
    next_review_at = Column(DateTime, default=utcnow, index=True)
    last_reviewed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="flashcards")
    subject = relationship("Subject", back_populates="flashcards")


# ---------------------------------------------------------------------------
# 8. Study Schedules, Plans & Tasks
# ---------------------------------------------------------------------------
class StudyPlan(Base):
    __tablename__ = "study_plans"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    target_exam = Column(String(200), nullable=False)
    target_date = Column(String(32), nullable=False)
    daily_study_hours = Column(Float, default=2.0)
    daily_tasks = Column(JSON, nullable=False)
    status = Column(String(30), default="active")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="study_plans")


class StudySchedule(Base):
    __tablename__ = "study_schedules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    cadence = Column(String(24), default="weekly")  # daily, weekly, monthly
    start_date = Column(String(32), nullable=False)
    end_date = Column(String(32), nullable=False)
    daily_hours = Column(Float, default=2.0)
    priority = Column(String(20), default="high")
    status = Column(String(24), default="active")
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="study_schedules")
    tasks = relationship("StudyTask", back_populates="schedule", cascade="all, delete-orphan")


class StudyTask(Base):
    __tablename__ = "study_tasks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    schedule_id = Column(Integer, ForeignKey("study_schedules.id", ondelete="SET NULL"), nullable=True)
    subject_id = Column(Integer, ForeignKey("subjects.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, default="")
    task_type = Column(String(50), default="Concept Learning")
    due_date = Column(String(32), index=True, nullable=False)
    reminder_time = Column(String(16), nullable=True)
    estimated_minutes = Column(Integer, default=45)
    priority = Column(String(20), default="medium")
    is_completed = Column(Boolean, default=False, index=True)
    completed_at = Column(DateTime, nullable=True)
    reschedule_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="study_tasks")
    schedule = relationship("StudySchedule", back_populates="tasks")


# ---------------------------------------------------------------------------
# 9. Coding Lab (Problems, Saved Projects, Submissions)
# ---------------------------------------------------------------------------
class CodingProblem(Base):
    __tablename__ = "coding_problems"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    subject_name = Column(String(150), default="Data Structures & Algorithms")
    difficulty = Column(String(32), default="Easy", index=True)
    language = Column(String(32), default="python", index=True)
    statement = Column(Text, nullable=False)
    input_format = Column(Text, nullable=True)
    output_format = Column(Text, nullable=True)
    sample_input = Column(Text, nullable=True)
    sample_output = Column(Text, nullable=True)
    test_cases = Column(JSON, default=list)  # [{input, expected_output}]
    starter_code = Column(Text, nullable=False)
    solution_code = Column(Text, nullable=True)


class CodingProject(Base):
    __tablename__ = "coding_projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(200), nullable=False)
    language = Column(String(32), default="python")
    code = Column(Text, nullable=False)
    stdin_sample = Column(Text, default="")
    notes = Column(Text, default="")
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="coding_projects")


class CodingSubmission(Base):
    __tablename__ = "coding_submissions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    problem_id = Column(Integer, ForeignKey("coding_problems.id", ondelete="CASCADE"), index=True, nullable=False)
    code = Column(Text, nullable=False)
    language = Column(String(32), nullable=False)
    status = Column(String(40), default="Submitted")
    stdout = Column(Text, default="")
    stderr = Column(Text, default="")
    runtime_ms = Column(Float, default=0.0)
    time_complexity = Column(String(64), default="N/A")
    space_complexity = Column(String(64), default="N/A")
    ai_feedback = Column(Text, nullable=True)
    line_by_line = Column(JSON, nullable=True)
    test_results = Column(JSON, default=list)
    created_at = Column(DateTime, default=utcnow)


# ---------------------------------------------------------------------------
# 10. Placement Prep Interviews, Bookmarks & Audit Logs
# ---------------------------------------------------------------------------
class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    track = Column(String(60), index=True, nullable=False)  # dsa, sql, oop, os, dbms, cn, hr, resume
    title = Column(String(255), nullable=False)
    difficulty = Column(String(32), default="Medium")
    resume_context = Column(Text, default="")
    transcript = Column(JSON, default=list)  # [{role, content, feedback, score, timestamp}]
    overall_score = Column(Float, nullable=True)
    report_summary = Column(Text, default="")
    status = Column(String(24), default="active")  # active, completed
    created_at = Column(DateTime, default=utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="interview_sessions")


class Bookmark(Base):
    __tablename__ = "bookmarks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title = Column(String(255), nullable=False)
    category = Column(String(60), default="Note")
    content = Column(Text, nullable=False)
    reference_id = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="bookmarks")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    event_type = Column(String(80), index=True, nullable=False)
    detail = Column(Text, default="")
    ip_address = Column(String(64), default="")
    status_code = Column(Integer, default=200)
    created_at = Column(DateTime, default=utcnow, index=True)


# Helpful alias matching spec naming
UploadedDocument = Document
UserPreferences = UserPreference
LearningProgress = Progress

Index("ix_messages_conv_created", Message.conversation_id, Message.created_at)
Index("ix_audit_event_created", AuditLog.event_type, AuditLog.created_at)
