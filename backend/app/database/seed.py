from sqlalchemy import select, text

from app.database.session import Base, SessionLocal, engine
from app.models.schema import Department, User


def init_db_and_seed() -> None:
    """Create tables (with pgvector extension) and seed two departments & users."""
    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        it_dept = db.scalar(select(Department).where(Department.name == "IT"))
        if it_dept is None:
            it_dept = Department(name="IT")
            db.add(it_dept)
            db.flush()

        hr_dept = db.scalar(select(Department).where(Department.name == "HR"))
        if hr_dept is None:
            hr_dept = Department(name="HR")
            db.add(hr_dept)
            db.flush()

        if db.scalar(select(User).where(User.email == "it.engineer@helpdesk.local")) is None:
            db.add(
                User(
                    department_id=it_dept.id,
                    name="IT Engineer",
                    email="it.engineer@helpdesk.local",
                    password_hash="dev-only-not-hashed-yet",
                    role="it_engineer",
                )
            )

        if db.scalar(select(User).where(User.email == "hr.user@helpdesk.local")) is None:
            db.add(
                User(
                    department_id=hr_dept.id,
                    name="HR User",
                    email="hr.user@helpdesk.local",
                    password_hash="dev-only-not-hashed-yet",
                    role="employee",
                )
            )

        db.commit()
    print("Database schema created and seeded (IT & HR departments + 2 users).")


if __name__ == "__main__":
    init_db_and_seed()
