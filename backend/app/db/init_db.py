from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.models import Base, User, UserRole
from app.db.session import engine


def init_db() -> None:
    Base.metadata.create_all(bind=engine)
    with Session(engine) as db:
        existing = db.scalar(select(User).limit(1))
        if existing is None:
            admin = User(
                username=settings.bootstrap_admin_username,
                hashed_password=hash_password(settings.bootstrap_admin_password),
                role=UserRole.admin,
            )
            db.add(admin)
            db.commit()
