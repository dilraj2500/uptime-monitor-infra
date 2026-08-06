from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from database import Base
from datetime import datetime

class URL(Base):
    __tablename__ = "urls"
    
    id = Column(Integer, primary_key=True, index=True)
    url = Column(String, unique=True, index=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    health_checks = relationship("HealthCheck", back_populates="url", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<URL(id={self.id}, url={self.url})>"

class HealthCheck(Base):
    __tablename__ = "health_checks"
    
    id = Column(Integer, primary_key=True, index=True)
    url_id = Column(Integer, ForeignKey("urls.id"), nullable=False)
    status_code = Column(Integer, nullable=True)
    response_time = Column(Float, nullable=True)  # milliseconds
    checked_at = Column(DateTime, default=datetime.utcnow, index=True)
    status = Column(String, nullable=False)  # UP or DOWN
    error = Column(Text, nullable=True)
    
    # Relationship
    url = relationship("URL", back_populates="health_checks")
    
    def __repr__(self):
        return f"<HealthCheck(url_id={self.url_id}, status={self.status}, response_time={self.response_time}ms)>"
