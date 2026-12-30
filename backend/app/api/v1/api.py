from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    auth,
    bookmarks,
    chat,
    coding,
    dashboard,
    documents,
    flashcards,
    intelligence,
    placement,
    quizzes,
    search,
    study_plans,
    subjects,
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication & Sessions"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard Analytics"])
api_router.include_router(chat.router, prefix="/chat", tags=["AI Tutor & Multi-Agent"])
api_router.include_router(subjects.router, prefix="/subjects", tags=["Subjects, Roadmap & Topics"])
api_router.include_router(documents.router, prefix="/documents", tags=["Document Intelligence & RAG"])
api_router.include_router(quizzes.router, prefix="/quizzes", tags=["Quizzes & Assessments"])
api_router.include_router(flashcards.router, prefix="/flashcards", tags=["SM-2 Flashcards"])
api_router.include_router(study_plans.router, prefix="/study-plans", tags=["Study Planner & Tasks"])
api_router.include_router(coding.router, prefix="/coding", tags=["Coding Laboratory & Sandbox"])
api_router.include_router(placement.router, prefix="/placement", tags=["Placement Preparation"])
api_router.include_router(intelligence.router, prefix="/intelligence", tags=["Learning Intelligence & Advanced AI"])
api_router.include_router(bookmarks.router, prefix="/bookmarks", tags=["Bookmarks"])
api_router.include_router(search.router, prefix="/search", tags=["Global Search"])
api_router.include_router(admin.router, prefix="/admin", tags=["Administrator Console"])
