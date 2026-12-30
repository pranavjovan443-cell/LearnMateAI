import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base
from app.api.deps import get_db
from app.models.models import CodingProblem

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_learning_assistant.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture
def auth_headers():
    db = TestingSessionLocal()
    # Seed test coding problem if missing
    if db.query(CodingProblem).count() == 0:
        p = CodingProblem(
            id=1,
            title="Two Sum Problem",
            subject_name="Data Structures",
            difficulty="Easy",
            language="python",
            statement="Given an array of integers, return indices of the two numbers such that they add up to target.",
            starter_code="def two_sum(nums, target):\n    pass"
        )
        db.add(p)
        db.commit()
    db.close()

    email = "teststudent@example.com"
    pwd = "password123"
    client.post("/api/v1/auth/signup", json={
        "email": email,
        "password": pwd,
        "full_name": "Test Student",
        "course": "Computer Science"
    })
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": pwd})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_auth_signup_login_profile(auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "teststudent@example.com"

    update_resp = client.put("/api/v1/auth/profile", headers=auth_headers, json={
        "full_name": "Test Student Updated",
        "semester": "Semester 5"
    })
    assert update_resp.status_code == 200
    assert update_resp.json()["full_name"] == "Test Student Updated"

def test_dashboard_overview(auth_headers):
    resp = client.get("/api/v1/dashboard/overview", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "greeting" in data
    assert "streak_days" in data

def test_ai_chat(auth_headers):
    resp = client.post("/api/v1/chat/query", headers=auth_headers, json={
        "prompt": "Explain Binary Search Trees",
        "level": "intermediate"
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["messages"]) >= 2

def test_quiz_generation_and_submission(auth_headers):
    gen_resp = client.post("/api/v1/quizzes/generate", headers=auth_headers, json={
        "topic": "Data Structures",
        "num_questions": 3,
        "difficulty": "Easy"
    })
    assert gen_resp.status_code in (200, 201)
    quiz_data = gen_resp.json()
    assert len(quiz_data["questions"]) == 3

    sub_resp = client.post(f"/api/v1/quizzes/{quiz_data['id']}/submit", headers=auth_headers, json={
        "answers": {str(quiz_data["questions"][0]["id"]): quiz_data["questions"][0]["correct_answer"]}
    })
    assert sub_resp.status_code in (200, 201)
    assert sub_resp.json()["score"] >= 1

def test_flashcard_generation(auth_headers):
    resp = client.post("/api/v1/flashcards/generate", headers=auth_headers, json={
        "topic": "Operating Systems",
        "count": 3
    })
    assert resp.status_code in (200, 201)
    assert len(resp.json()) == 3

def test_coding_submission(auth_headers):
    resp = client.post("/api/v1/coding/submit", headers=auth_headers, json={
        "problem_id": 1,
        "code": "def two_sum(nums, target):\n    return [0, 1]",
        "language": "python"
    })
    assert resp.status_code in (200, 201)
    assert resp.json()["status"] == "Passed"

def test_global_search(auth_headers):
    resp = client.get("/api/v1/search/?q=Binary", headers=auth_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert "documents" in data
    assert "messages" in data
