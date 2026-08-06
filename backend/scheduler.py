from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
import httpx
import time
from datetime import datetime
import logging

from database import SessionLocal
from models import URL as URLModel, HealthCheck

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

scheduler = None

def health_check_job():
    """
    Background job that pings all registered URLs every 60 seconds
    and stores the health check results in the database.
    """
    db = SessionLocal()
    try:
        urls = db.query(URLModel).all()
        
        if not urls:
            logger.info("No URLs to check")
            return
        
        logger.info(f"Starting health checks for {len(urls)} URLs")
        
        for url_obj in urls:
            try:
                start_time = time.time()
                
                # Perform HTTP request with timeout
                with httpx.Client(timeout=10.0) as client:
                    response = client.get(url_obj.url, follow_redirects=True)
                
                elapsed_time = (time.time() - start_time) * 1000  # Convert to milliseconds
                
                # Determine status based on HTTP status code
                if response.status_code < 400:
                    status = "UP"
                else:
                    status = "DOWN"
                
                logger.info(f"✓ {url_obj.url} - {status} ({response.status_code}) - {elapsed_time:.2f}ms")
                
                # Create health check record
                health_check = HealthCheck(
                    url_id=url_obj.id,
                    status_code=response.status_code,
                    response_time=elapsed_time,
                    checked_at=datetime.utcnow(),
                    status=status,
                    error=None
                )
                
            except httpx.ConnectError as e:
                logger.error(f"✗ {url_obj.url} - Connection Error: {str(e)}")
                health_check = HealthCheck(
                    url_id=url_obj.id,
                    status_code=0,
                    response_time=0,
                    checked_at=datetime.utcnow(),
                    status="DOWN",
                    error=f"Connection Error: {str(e)[:100]}"
                )
                
            except httpx.TimeoutException as e:
                logger.error(f"✗ {url_obj.url} - Timeout Error: {str(e)}")
                health_check = HealthCheck(
                    url_id=url_obj.id,
                    status_code=0,
                    response_time=10000,
                    checked_at=datetime.utcnow(),
                    status="DOWN",
                    error=f"Timeout: Request took too long"
                )
                
            except Exception as e:
                logger.error(f"✗ {url_obj.url} - Error: {str(e)}")
                health_check = HealthCheck(
                    url_id=url_obj.id,
                    status_code=0,
                    response_time=0,
                    checked_at=datetime.utcnow(),
                    status="DOWN",
                    error=f"Error: {str(e)[:100]}"
                )
            
            # Save to database
            db.add(health_check)
        
        db.commit()
        logger.info("Health checks completed and saved")
        
    except Exception as e:
        logger.error(f"Health check job failed: {str(e)}")
        db.rollback()
    finally:
        db.close()

def start_scheduler():
    """Start the background scheduler"""
    global scheduler
    
    if scheduler is not None:
        return  # Already running
    
    scheduler = BackgroundScheduler(daemon=True)
    
    # Add job to run every 60 seconds
    scheduler.add_job(
        health_check_job,
        trigger=IntervalTrigger(seconds=60),
        id="health_check_job",
        name="URL Health Check Job",
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Scheduler started - health checks will run every 60 seconds")

def stop_scheduler():
    """Stop the background scheduler"""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        scheduler = None
        logger.info("Scheduler stopped")
