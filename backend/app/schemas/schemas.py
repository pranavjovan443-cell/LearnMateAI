from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional, List, Any, Dict
from datetime import datetime

# Token
class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

# User
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    education_level: Optional[str] = "Undergraduate"
    course: Optional[str] = "Computer Science"
    semester: Optional[str] = "Semester 4"
    target_exam: Optional[str] = "End Term Exams"

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    education_level: str
    course: str
    semester: str
    target_exam: str
    daily_goal_minutes: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    education_level: Optional[str] = None
    course: Optional[str] = None
    semester: Optional[str] = None
    target_exam: Optional[str] = None
    daily_goal_minutes: Optional[int] = None

# Subject
class SubjectCreate(BaseModel):
    title: str
    description: Optional[str] = None
    code: Optional[str] = None
    color: Optional[str] = "#4F46E5"

class SubjectResponse(BaseModel):
    id: int
    user_id: int
    title: str
    description: Optional[str] = None
    code: Optional[str] = None
    color: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Topic
class TopicCreate(BaseModel):
    subject_id: int
    title: str
    description: Optional[str] = None
    order: Optional[int] = 0

class TopicResponse(BaseModel):
    id: int
    subject_id: int
    title: str
    description: Optional[str] = None
    order: int
    mastery_level: float
    is_weak: bool

    model_config = ConfigDict(from_attributes=True)

# Document
class DocumentResponse(BaseModel):
    id: int
    user_id: int
    subject_id: Optional[int] = None
    title: str
    file_type: str
    file_size: int
    summary_short: Optional[str] = None
    summary_detailed: Optional[str] = None
    summary_exam: Optional[str] = None
    key_points: Optional[List[str]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Chat / AI Tutor
class ChatQuery(BaseModel):
    conversation_id: Optional[int] = None
    subject_id: Optional[int] = None
    prompt: str
    level: Optional[str] = "beginner"  # beginner, intermediate, advanced

class MessageResponse(BaseModel):
    id: int
    sender: str
    content: str
    code_snippet: Optional[str] = None
    follow_ups: Optional[List[str]] = None
    practice_question: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ConversationResponse(BaseModel):
    id: int
    title: str
    level: str
    subject_id: Optional[int] = None
    created_at: datetime
    messages: List[MessageResponse] = []

    model_config = ConfigDict(from_attributes=True)

# Quiz
class QuizCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    topic: Optional[str] = "General"
    num_questions: Optional[int] = 5
    difficulty: Optional[str] = "Medium"  # Easy, Medium, Hard

class QuizQuestionResponse(BaseModel):
    id: int
    question_text: str
    question_type: str
    options: Optional[List[str]] = None
    correct_answer: str
    explanation: str
    topic_name: str

    model_config = ConfigDict(from_attributes=True)

class QuizResponse(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    difficulty: str
    created_at: datetime
    questions: List[QuizQuestionResponse] = []

    model_config = ConfigDict(from_attributes=True)

class QuizSubmitRequest(BaseModel):
    answers: Dict[int, str]  # question_id -> user choice

class QuizAttemptResponse(BaseModel):
    id: int
    quiz_id: int
    score: int
    total_questions: int
    accuracy_percentage: float
    weak_topics: List[str] = []
    completed_at: datetime

# Flashcard
class FlashcardCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    document_id: Optional[int] = None
    topic: Optional[str] = "General"
    count: Optional[int] = 5

class FlashcardResponse(BaseModel):
    id: int
    front: str
    back: str
    topic_name: str
    difficulty: str
    is_bookmarked: bool

    model_config = ConfigDict(from_attributes=True)

# Study Plan
class StudyPlanCreateRequest(BaseModel):
    subject_id: Optional[int] = None
    title: str
    target_exam: str
    target_date: str
    daily_study_hours: float = 2.0

class StudyPlanResponse(BaseModel):
    id: int
    title: str
    target_exam: str
    target_date: str
    daily_study_hours: float
    daily_tasks: List[Dict[str, Any]]
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Coding Problem & Submission
class CodingProblemResponse(BaseModel):
    id: int
    title: str
    subject_name: str
    difficulty: str
    language: str
    statement: str
    input_format: Optional[str] = None
    output_format: Optional[str] = None
    sample_input: Optional[str] = None
    sample_output: Optional[str] = None
    starter_code: str

    model_config = ConfigDict(from_attributes=True)

class CodingSubmitRequest(BaseModel):
    problem_id: int
    code: str
    language: str

class CodingSubmissionResponse(BaseModel):
    id: int
    problem_id: int
    code: str
    language: str
    status: str
    ai_feedback: str
    line_by_line: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Bookmark
class BookmarkCreate(BaseModel):
    title: str
    category: str
    content: str
    reference_id: Optional[str] = None

class BookmarkResponse(BaseModel):
    id: int
    title: str
    category: str
    content: str
    reference_id: Optional[str] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Dashboard
class DashboardOverviewResponse(BaseModel):
    greeting: str
    user_name: str
    today_study_minutes: int
    streak_days: int
    questions_solved: int
    quizzes_completed: int
    overall_accuracy: float
    continue_learning: Optional[Dict[str, Any]] = None
    upcoming_tasks: List[Dict[str, Any]] = []
    weak_topics: List[Dict[str, Any]] = []
    subject_progress: List[Dict[str, Any]] = []
