import secrets
import string

from sqlalchemy.orm import Session

from app.models.url import URL


def generate_short_code(length: int = 6) -> str:
    alphabet = string.ascii_letters + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


def create_url(db: Session, original_url: str) -> URL:
    short_code = generate_short_code()
    while get_url_by_code(db, short_code) is not None:
        short_code = generate_short_code()

    db_url = URL(short_code=short_code, original_url=original_url)
    db.add(db_url)
    db.commit()
    db.refresh(db_url)
    return db_url


def get_url_by_code(db: Session, short_code: str) -> URL | None:
    return db.query(URL).filter(URL.short_code == short_code).first()


def increment_click_count(db: Session, db_url: URL) -> URL:
    db_url.click_count += 1
    db.commit()
    db.refresh(db_url)
    return db_url
