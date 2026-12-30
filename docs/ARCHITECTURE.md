# LEARNMATE AI — System Architecture & Technical Specification

> **Your Personal Intelligent Learning Ecosystem**

## 1. High-Level Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + Vite 8 + Dark Navy SaaS UI)"]
        Pages["15 Full-Featured Pages\n(Landing, Auth, Onboarding, Dashboard, Tutor,\nCoding Lab, Roadmap, Quizzes, Docs, Placement,\nPlanner, Analytics, Settings, Admin)"]
        Voice["Web Speech API\n(STT / TTS / Podcast)"]
        SVG["Interactive Charts, Knowledge Graph & Whiteboard"]
        Editor["Code Lab IDE\n(Python, JS, C, C++, Java, SQL)"]
    end

    subgraph Gateway["FastAPI Backend Gateway"]
        MW["Security Middleware\n(CORS, Security Headers, Rate Limiter, Audit Logger)"]
        Auth["Auth & RBAC\n(JWT Access + Rotating Refresh Sessions)"]
        REST["REST API v1 (/api/v1/*)"]
        WS["WebSocket (/api/v1/ws/tutor)"]
    end

    subgraph AI["Multi-Agent AI Orchestrator"]
        Orch["Intent Router & Shared Learning Context"]
        A1["Tutor Agent\n(8 Teaching Modes)"]
        A2["Coding Agent"]
        A3["Quiz Agent"]
        A4["Study Planner Agent"]
        A5["Memory Agent"]
        A6["Research Agent"]
        A7["Interview Agent"]
        A8["Analytics Agent"]
        A9["Document Agent"]
        A10["Revision Agent"]
    end

    subgraph Services["Core Engines"]
        RAG["Vector Store & RAG\n(Cosine Similarity + Page Citations)"]
        Sandbox["Isolated Code Sandbox\n(Timeout, Env Strip, Safety Check, SQLite In-Memory)"]
        SRS["SM-2 Spaced Repetition Engine"]
        Mastery["Transparent Mastery Scoring Engine"]
        LLM["LLM Provider Layer\n(OpenAI / Gemini / Honest Local Engine)"]
    end

    subgraph Data["Persistence & Caching"]
        DB["SQLAlchemy ORM\n(PostgreSQL + pgvector in Docker / SQLite Local)"]
        Redis["Redis Cache & Rate Limit Store\n(Optional with In-Memory Fallback)"]
        FS["Validated Upload Storage"]
    end

    Client -->|"HTTPS REST + JWT"| MW
    Client -->|"WebSocket"| WS
    MW --> Auth --> REST
    REST --> Orch
    WS --> Orch
    Orch --> A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9 & A10
    A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 & A9 & A10 --> LLM
    A9 --> RAG --> DB
    A2 --> Sandbox
    A10 --> SRS --> DB
    A8 --> Mastery --> DB
    REST --> DB
    MW --> Redis
    A9 --> FS
```

---

## 2. Database Schema (Normalized SQLAlchemy Models)

| Table | Purpose | Key Indexes / Constraints |
|---|---|---|
| `users` | Account identity, PBKDF2-HMAC-SHA256 hash, role (`student` / `admin`), active status | Unique `email`, index `role` |
| `user_profiles` | Extended academic profile, bio, avatar, onboarding state, career target | Unique `user_id` FK |
| `user_preferences` | Teaching mode default, learning style, daily goal, voice/theme/notifications | Unique `user_id` FK |
| `user_sessions` | Refresh token hashes, device/user-agent, expiry, revocation status | Unique `token_hash`, index `user_id` |
| `password_reset_tokens` | Hashed one-time reset tokens with expiry and used timestamp | Unique `token_hash`, index `user_id` |
| `learning_goals` | User learning targets with deadline, priority, target mastery, status | Index `user_id`, `status` |
| `subjects` | Curriculum subjects owned per user | Index `user_id` |
| `topics` | Ordered topics with transparent mastery score, weak flag, prerequisites | Index `subject_id`, `is_weak` |
| `lessons` | Structured lessons linked to topics with completion state & duration | Index `topic_id` |
| `knowledge_edges` | Directed prerequisite / related concept links for AI Knowledge Graph | Index `subject_id`, `source_topic_id`, `target_topic_id` |
| `learning_progress` | Daily study minutes, questions solved, quizzes completed, streak | Unique `(user_id, date)` |
| `learning_memories` | Long-term memory (completed topics, preferences, misconceptions, goals, assessments) | Index `user_id`, `memory_type` |
| `conversations` | Tutor & multi-agent threads with mode, subject, timestamps | Index `user_id`, `updated_at` |
| `messages` | Turn history with `agent_used`, `mode`, `confidence_level`, `citations`, `follow_ups` | Index `conversation_id` |
| `quizzes` | Generated quizzes (MCQ, descriptive, coding, adaptive difficulty) | Index `user_id`, `subject_id` |
| `quiz_questions` | Questions with options, correct answer, explanation, difficulty, topic | Index `quiz_id` |
| `quiz_attempts` | Submitted quiz attempts, scores, timing, weak topics, per-question breakdown | Index `user_id`, `quiz_id` |
| `assessment_results` | Unified assessment log across quizzes, coding, and mock interviews | Index `user_id`, `assessment_type` |
| `study_schedules` | Daily/weekly/monthly schedule containers with availability & deadlines | Index `user_id`, `cadence` |
| `study_plans` | Multi-day structured study plans (legacy compatible) | Index `user_id` |
| `study_tasks` | Actionable tasks with due date, reminder time, priority, reschedule count | Index `user_id`, `due_date`, `is_completed` |
| `flashcards` | Active recall cards with SM-2 fields (`ease_factor`, `interval_days`, `repetitions`, `next_review_at`) | Index `user_id`, `next_review_at` |
| `documents` | Uploaded PDF/DOCX/PPTX/TXT metadata, extracted summaries, key points, page count | Index `user_id` |
| `document_chunks` | Chunked text with `page_number` and dense vector `embedding_json` | Index `document_id` |
| `coding_projects` | Saved user coding playground files across C, C++, Java, Python, JS, SQL | Index `user_id` |
| `coding_problems` | Practice coding problem catalog with test cases | Index `difficulty`, `language` |
| `coding_submissions` | Submissions with sandbox stdout/stderr, runtime ms, complexity, review, test results | Index `user_id`, `problem_id` |
| `interview_sessions` | Placement mock interview sessions (DSA, OOP, OS, DBMS, CN, SQL, HR, Resume) | Index `user_id`, `track` |
| `bookmarks` | Saved notes, AI responses, flashcards, questions | Index `user_id` |
| `audit_logs` | Security & admin monitoring events (auth, uploads, code exec, admin actions) | Index `event_type`, `created_at` |

---

## 3. Multi-Agent Architecture

All user interactions pass through `AgentOrchestrator`:
1. Loads shared `LearningContext` (user profile, preferences, memories, weak topics, recent assessments, active goals).
2. Classifies user intent into one of 10 specialized agents (explicit override supported):
   - `tutor` — 8 modes: `beginner`, `intermediate`, `advanced`, `socratic`, `interview`, `exam_prep`, `practical`, `revision`
   - `coding` — debugging, explanation, review, complexity analysis, test-case generation, optimization
   - `quiz` — adaptive MCQ/descriptive/coding generation & evaluation
   - `study_planner` — schedule generation, deadline balancing, auto-rescheduling
   - `memory` — extracts & recalls preferences, misconceptions, completed topics, goals
   - `research` — structured academic synthesis separating verified facts from uncertain notes
   - `interview` — technical/HR/resume mock interview questioning & rubric feedback
   - `analytics` — transparent mastery scoring formula breakdown & Learning DNA insights
   - `document` — RAG Q&A with chunk page citations & summaries
   - `revision` — SM-2 spaced repetition review, whiteboard Mermaid diagrams, podcast scripts
3. Persists new insights back to `learning_memories` automatically (e.g., detected misconceptions, mastered concepts, stated goals).
4. **Honesty guarantee**: Every response includes `provider` (`openai` | `gemini` | `local_engine`), `llm_configured` boolean, and `confidence_level` (`verified_from_context` | `structured_curriculum` | `uncertain_verify`).

---

## 4. API Surface Summary (`/api/v1`)

- `/auth/*` — register, signup, login, refresh, logout, forgot-password, reset-password, me, profile, preferences, sessions (list/revoke), onboarding
- `/dashboard/overview` — 100% persisted metrics + transparent mastery formula breakdown
- `/chat/*` & `WS /ws/tutor` — multi-agent tutor chat, conversation CRUD, streaming responses, agent status
- `/agents/*` — list agents, direct route, orchestrator health & LLM provider status
- `/subjects/*` — subjects, topics, lessons, completion toggles, knowledge graph nodes/edges, prerequisite recommendations
- `/intelligence/*` — learning goals, learning memories, Learning DNA, transparent mastery breakdown, whiteboard generator, podcast script generator, focus session logger, research assistant
- `/coding/*` — problems, saved projects CRUD, sandboxed execute (C/C++/Java/Python/JS/SQL), AI debug/explain/review/complexity/tests/optimize, submission history
- `/quizzes/*` — generate (adaptive MCQ/descriptive/coding), list, submit & auto-grade, personalized retest, performance report
- `/flashcards/*` — generate, list, due queue (SM-2), review (`again`/`hard`/`good`/`easy`), create/delete/bookmark
- `/documents/*` — secure upload (PDF/DOCX/PPTX/TXT), list, detail, RAG Q&A with citations, summarize, generate flashcards/quiz/podcast, delete
- `/study-plans/*` — plans & schedules (daily/weekly/monthly), tasks CRUD, toggle complete, auto-reschedule overdue tasks
- `/placement/*` — DSA roadmap, track questions (SQL/OOP/OS/DBMS/CN/HR), start/answer/finish mock interviews (including resume-based), placement readiness report
- `/bookmarks/*`, `/search/` — bookmarks CRUD & global search across persisted records
- `/admin/*` — RBAC (`admin` only) platform stats, user management, role updates, audit logs, AI usage & system health

---

## 5. Frontend Page Map (15 Pages)

1. Landing Page (`landing`)
2. Registration (`register`)
3. Login & Forgot Password (`login`)
4. Onboarding (`onboarding`)
5. Main Dashboard (`dashboard`)
6. AI Tutor & Multi-Agent Room (`chat`)
7. Coding Laboratory (`coding`)
8. Learning Roadmap & Knowledge Graph (`roadmap`)
9. Quiz & Assessment Centre (`quizzes`)
10. Document Intelligence Library (`documents`)
11. Placement Preparation (`placement`)
12. Study Planner & Focus Mode (`planner`)
13. Learning Analytics & Learning DNA (`analytics`)
14. Profile Settings & Sessions (`settings`)
15. Administrator Dashboard (`admin`)

---

## 6. Deployment Stack Compatibility

- **Local Development**: FastAPI + SQLite + Vite React + local compilers (`python`, `node`, `gcc`, `g++`, `javac`/`java`, in-memory `sqlite3`).
- **Docker Production**: `docker-compose.yml` defines PostgreSQL (`pgvector/pgvector:pg16`), Redis (`redis:7-alpine`), FastAPI Backend, and Nginx-served Frontend.
- **Note on External AI Keys**: Set `OPENAI_API_KEY` or `GEMINI_API_KEY` in `.env` to enable live cloud LLM generation & embeddings. Without keys, the platform runs transparently in `local_engine` mode using real vector cosine similarity, real sandboxed execution, real SM-2 scheduling, and real database-persisted analytics.
