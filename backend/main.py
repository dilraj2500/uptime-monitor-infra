from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from datetime import datetime
import asyncio

from database import engine, SessionLocal, Base
from models import URL as URLModel, HealthCheck
from schemas import URLCreate, URLResponse, HealthCheckResponse
from scheduler import start_scheduler

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Uptime Monitor API", version="1.0.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Dependency
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.on_event("startup")
def startup_event():
    """Start the background scheduler on app startup"""
    start_scheduler()
    print("✓ Background scheduler started")

@app.get("/")
def root():
    return {"message": "Uptime Monitor API is running", "docs": "/docs"}

@app.post("/api/urls", response_model=URLResponse)
def add_url(url: URLCreate, db: Session = Depends(get_db)):
    """Register a new URL for monitoring"""
    # Check if URL already exists
    existing = db.query(URLModel).filter(URLModel.url == url.url).first()
    if existing:
        raise HTTPException(status_code=400, detail="URL already registered")
    
    new_url = URLModel(
        url=url.url,
        created_at=datetime.utcnow()
    )
    db.add(new_url)
    db.commit()
    db.refresh(new_url)
    return new_url

@app.get("/api/urls", response_model=list)
def list_urls(db: Session = Depends(get_db)):
    """List all monitored URLs with latest health check"""
    urls = db.query(URLModel).all()
    
    result = []
    for url in urls:
        latest_check = db.query(HealthCheck).filter(
            HealthCheck.url_id == url.id
        ).order_by(HealthCheck.checked_at.desc()).first()
        
        result.append({
            "id": url.id,
            "url": url.url,
            "created_at": url.created_at,
            "status": latest_check.status if latest_check else "PENDING",
            "status_code": latest_check.status_code if latest_check else None,
            "response_time": latest_check.response_time if latest_check else None,
            "last_checked": latest_check.checked_at if latest_check else None,
            "error": latest_check.error if latest_check else None
        })
    
    return result

@app.get("/api/urls/{url_id}/history")
def get_health_history(url_id: int, limit: int = 50, db: Session = Depends(get_db)):
    """Get health check history for a specific URL"""
    url = db.query(URLModel).filter(URLModel.id == url_id).first()
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    checks = db.query(HealthCheck).filter(
        HealthCheck.url_id == url_id
    ).order_by(HealthCheck.checked_at.desc()).limit(limit).all()
    
    return [
        {
            "id": check.id,
            "status": check.status,
            "status_code": check.status_code,
            "response_time": check.response_time,
            "checked_at": check.checked_at,
            "error": check.error
        }
        for check in checks
    ]

@app.delete("/api/urls/{url_id}")
def delete_url(url_id: int, db: Session = Depends(get_db)):
    """Unregister a URL from monitoring"""
    url = db.query(URLModel).filter(URLModel.id == url_id).first()
    if not url:
        raise HTTPException(status_code=404, detail="URL not found")
    
    # Delete associated health checks
    db.query(HealthCheck).filter(HealthCheck.url_id == url_id).delete()
    db.delete(url)
    db.commit()
    
    return {"message": f"URL {url_id} deleted successfully"}

@app.get("/health")
def health_check():
    """Health check endpoint for Docker"""
    return {"status": "ok"}
