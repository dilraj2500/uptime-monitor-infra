from pydantic import BaseModel, HttpUrl
from datetime import datetime
from typing import Optional

class URLCreate(BaseModel):
    url: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "url": "https://example.com"
            }
        }

class URLResponse(BaseModel):
    id: int
    url: str
    created_at: datetime
    
    class Config:
        from_attributes = True

class HealthCheckResponse(BaseModel):
    id: int
    url_id: int
    status_code: Optional[int] = None
    response_time: Optional[float] = None
    checked_at: datetime
    status: str
    error: Optional[str] = None
    
    class Config:
        from_attributes = True

class URLStatusResponse(BaseModel):
    id: int
    url: str
    created_at: datetime
    status: str
    status_code: Optional[int] = None
    response_time: Optional[float] = None
    last_checked: Optional[datetime] = None
    error: Optional[str] = None
    
    class Config:
        from_attributes = True
