import logging
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import settings

logger = logging.getLogger("database")

_db_url = settings.DATABASE_URL
# SQLAlchemy 2.1+ defaults `postgresql://` to psycopg v3 (`psycopg`), while Render supplies `postgres://`
# or `postgresql://` and we ship `psycopg2-binary`. Pin the explicit psycopg2 driver unless one is set.
if _db_url.startswith("postgres://"):
    _db_url = "postgresql+psycopg2://" + _db_url[len("postgres://") :]
elif _db_url.startswith("postgresql://"):
    _db_url = "postgresql+psycopg2://" + _db_url[len("postgresql://") :]

connect_args = {"check_same_thread": False} if _db_url.startswith("sqlite") else {}

engine = create_engine(
    _db_url,
    connect_args=connect_args,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema_columns(target_engine=engine) -> None:
    """Safely adds newly introduced columns to existing SQLite tables for zero-friction upgrades."""
    if not str(target_engine.url).startswith("sqlite"):
        return
    migrations = {
        "users": [
            ("is_active", "BOOLEAN DEFAULT 1"),
            ("onboarding_completed", "BOOLEAN DEFAULT 0"),
            ("last_login_at", "DATETIME"),
        ],
        "topics": [
            ("difficulty", "VARCHAR(32) DEFAULT 'Medium'"),
            ("prerequisites", "JSON DEFAULT '[]'"),
            ("attempts_count", "INTEGER DEFAULT 0"),
            ("correct_count", "INTEGER DEFAULT 0"),
            ("last_practiced_at", "DATETIME"),
        ],
        "documents": [
            ("page_count", "INTEGER DEFAULT 1"),
            ("word_count", "INTEGER DEFAULT 0"),
            ("podcast_script", "TEXT"),
        ],
        "document_chunks": [
            ("page_number", "INTEGER DEFAULT 1"),
        ],
        "conversations": [
            ("active_agent", "VARCHAR(40) DEFAULT 'tutor'"),
        ],
        "messages": [
            ("agent_used", "VARCHAR(40) DEFAULT 'tutor'"),
            ("mode", "VARCHAR(40) DEFAULT 'beginner'"),
            ("confidence_level", "VARCHAR(40) DEFAULT 'structured_curriculum'"),
            ("citations", "JSON"),
            ("provider", "VARCHAR(30) DEFAULT 'local_engine'"),
        ],
        "quizzes": [
            ("time_limit_minutes", "INTEGER DEFAULT 15"),
            ("quiz_mode", "VARCHAR(32) DEFAULT 'standard'"),
        ],
        "quiz_questions": [
            ("difficulty", "VARCHAR(32) DEFAULT 'Medium'"),
        ],
        "quiz_attempts": [
            ("accuracy_percentage", "FLOAT DEFAULT 0.0"),
            ("time_taken_seconds", "INTEGER DEFAULT 0"),
            ("question_results", "JSON DEFAULT '[]'"),
        ],
        "flashcards": [
            ("ease_factor", "FLOAT DEFAULT 2.5"),
            ("interval_days", "INTEGER DEFAULT 0"),
            ("repetitions", "INTEGER DEFAULT 0"),
            ("next_review_at", "DATETIME"),
            ("last_reviewed_at", "DATETIME"),
        ],
        "progress": [
            ("flashcards_reviewed", "INTEGER DEFAULT 0"),
            ("focus_sessions", "INTEGER DEFAULT 0"),
        ],
        "coding_problems": [
            ("test_cases", "JSON DEFAULT '[]'"),
        ],
        "coding_submissions": [
            ("stdout", "TEXT DEFAULT ''"),
            ("stderr", "TEXT DEFAULT ''"),
            ("runtime_ms", "FLOAT DEFAULT 0.0"),
            ("time_complexity", "VARCHAR(64) DEFAULT 'N/A'"),
            ("space_complexity", "VARCHAR(64) DEFAULT 'N/A'"),
            ("test_results", "JSON DEFAULT '[]'"),
        ],
    }

    try:
        inspector = inspect(target_engine)
        existing_tables = set(inspector.get_table_names())
        with target_engine.begin() as conn:
            for table, cols in migrations.items():
                if table not in existing_tables:
                    continue
                existing_cols = {c["name"] for c in inspector.get_columns(table)}
                for col_name, col_ddl in cols:
                    if col_name not in existing_cols:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"))
                        logger.info("Schema migration: added %s.%s", table, col_name)
    except Exception as exc:
        logger.warning("Schema auto-upgrade skipped/failed: %s", exc)
