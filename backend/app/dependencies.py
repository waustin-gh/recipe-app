from __future__ import annotations
from collections.abc import Generator
from app.database import SessionLocal, Session

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
