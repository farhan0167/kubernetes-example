from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.crud.url import create_url, get_url_by_code, increment_click_count
from app.schemas.url import URLCreate, URLResponse, URLStats

router = APIRouter()


@router.post("/shorten", response_model=URLResponse)
def shorten_url(url_data: URLCreate, request: Request, db: Session = Depends(get_db)):
    db_url = create_url(db, str(url_data.url))
    base_url = str(request.base_url).rstrip("/")
    return URLResponse(
        short_code=db_url.short_code,
        short_url=f"{base_url}/{db_url.short_code}",
    )


@router.get("/stats/{short_code}", response_model=URLStats)
def get_stats(short_code: str, db: Session = Depends(get_db)):
    db_url = get_url_by_code(db, short_code)
    if db_url is None:
        raise HTTPException(status_code=404, detail="URL not found")
    return URLStats(
        short_code=db_url.short_code,
        original_url=db_url.original_url,
        created_at=db_url.created_at,
        click_count=db_url.click_count,
    )


@router.get("/health")
def health_check():
    return {"status": "healthy"}


@router.get("/{short_code}")
def redirect_to_url(short_code: str, db: Session = Depends(get_db)):
    db_url = get_url_by_code(db, short_code)
    if db_url is None:
        raise HTTPException(status_code=404, detail="URL not found")
    increment_click_count(db, db_url)
    return RedirectResponse(url=db_url.original_url, status_code=307)
