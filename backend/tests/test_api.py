import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def get_auth_token(email="student@example.com", password="password123"):
    resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    if resp.status_code != 200:
        client.post("/api/v1/auth/signup", json={
            "email": email,
            "password": password,
            "full_name": "Demo Student",
            "course": "Computer Science"
        })
        resp = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    return resp.json()["access_token"]

def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    json_data = response.json()
    assert json_data["status"] == "ok"
    assert "AI Learning Assistant" in json_data["project"]

def test_auth_flow():
    email = "testuser@example.com"
    signup_payload = {
        "email": email,
        "password": "Password123!",
        "full_name": "Test Student",
        "education_level": "Undergraduate",
        "course": "Computer Science",
        "semester": "Semester 4",
        "target_exam": "Final Exams"
    }
    resp = client.post("/api/v1/auth/signup", json=signup_payload)
    if resp.status_code == 400:
        login_resp = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
        assert login_resp.status_code == 200
        token = login_resp.json()["access_token"]
    else:
        assert resp.status_code == 201
        token = resp.json()["access_token"]

    headers = {"Authorization": f"Bearer {token}"}
    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == email

def test_subjects_and_topics():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    sub_resp = client.get("/api/v1/subjects/", headers=headers)
    assert sub_resp.status_code == 200
    subjects = sub_resp.json()
    assert len(subjects) >= 1

    new_sub = {
        "title": "Machine Learning Foundations",
        "description": "Linear Regression, Decision Trees, Neural Networks",
        "code": "CS401",
        "color": "#10B981"
    }
    create_resp = client.post("/api/v1/subjects/", json=new_sub, headers=headers)
    assert create_resp.status_code == 201
    created_id = create_resp.json()["id"]

    topic_payload = {"subject_id": created_id, "title": "Supervised Learning Models", "order": 1}
    top_resp = client.post(f"/api/v1/subjects/{created_id}/topics", json=topic_payload, headers=headers)
    assert top_resp.status_code == 201
    assert top_resp.json()["title"] == "Supervised Learning Models"

def test_ai_chat_query():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    query_payload = {
        "prompt": "How does binary search work?",
        "level": "beginner"
    }
    resp = client.post("/api/v1/chat/query", json=query_payload, headers=headers)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["messages"]) >= 2

def test_quiz_generation_and_submission():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    gen_payload = {
        "topic": "Binary Search Trees",
        "num_questions": 3,
        "difficulty": "Medium"
    }
    q_resp = client.post("/api/v1/quizzes/generate", json=gen_payload, headers=headers)
    assert q_resp.status_code == 201
    quiz_data = q_resp.json()
    assert len(quiz_data["questions"]) == 3
    quiz_id = quiz_data["id"]

    answers_dict = {q["id"]: q["correct_answer"] for q in quiz_data["questions"]}
    sub_resp = client.post(f"/api/v1/quizzes/{quiz_id}/submit", json={"answers": answers_dict}, headers=headers)
    assert sub_resp.status_code == 200
    result = sub_resp.json()
    assert result["score"] == 3
    assert result["accuracy_percentage"] == 100.0

def test_flashcard_generation():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    card_req = {"topic": "Object Oriented Programming", "count": 3}
    resp = client.post("/api/v1/flashcards/generate", json=card_req, headers=headers)
    assert resp.status_code == 201
    cards = resp.json()
    assert len(cards) == 3
    assert cards[0]["front"] is not None

def test_study_plan_generation():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    plan_req = {
        "title": "DBMS Final Exam Crash Course",
        "target_exam": "Mid-Term",
        "target_date": "2026-09-15",
        "daily_study_hours": 2.5
    }
    resp = client.post("/api/v1/study-plans/generate", json=plan_req, headers=headers)
    assert resp.status_code == 201
    plan = resp.json()
    assert len(plan["daily_tasks"]) == 5

def test_coding_submission():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    p_resp = client.get("/api/v1/coding/problems", headers=headers)
    assert p_resp.status_code == 200
    probs = p_resp.json()
    assert len(probs) >= 1
    problem_id = probs[0]["id"]

    submit_req = {
        "problem_id": problem_id,
        "code": "def two_sum(nums, target):\n    return [0, 1]",
        "language": "python"
    }
    sub_resp = client.post("/api/v1/coding/submit", json=submit_req, headers=headers)
    assert sub_resp.status_code == 201
    res = sub_resp.json()
    assert res["status"] in ["Passed", "Logic Error", "Syntax Error"]

def test_dashboard_overview():
    token = get_auth_token()
    headers = {"Authorization": f"Bearer {token}"}

    dash_resp = client.get("/api/v1/dashboard/overview", headers=headers)
    assert dash_resp.status_code == 200
    dash_data = dash_resp.json()
    assert "user_name" in dash_data
    assert dash_data["today_study_minutes"] >= 0
