"""
Background task queue using threading.
Handles asynchronous PDF ingestion and other long-running operations.
"""

import json
import logging
import uuid
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from enum import Enum
from queue import Queue

from sqlalchemy import create_engine, Column, String, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from .config import DATA_DIR

logger = logging.getLogger(__name__)

JOBS_DB = DATA_DIR / "jobs.db"


class JobStatus(str, Enum):
    """Job status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


Base = declarative_base()


class JobResult(Base):
    """ORM model for storing job results."""
    __tablename__ = "job_results"
    
    job_id = Column(String(36), primary_key=True)
    status = Column(String(20), nullable=False, default=JobStatus.PENDING.value)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    job_type = Column(String(50), nullable=False)
    input_data = Column(Text, nullable=True)
    result = Column(Text, nullable=True)
    error = Column(Text, nullable=True)


class TaskQueue:
    """Background task queue manager using threading."""
    
    def __init__(self, num_workers: int = 4):
        self.engine = create_engine(f"sqlite:///{JOBS_DB}")
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)
        
        # Job queue and workers
        self.job_queue: Queue = Queue()
        self.num_workers = num_workers
        self.workers = []
        self.running = True
        
        # Start worker threads
        for i in range(num_workers):
            worker = threading.Thread(target=self._worker_loop, daemon=True, name=f"TaskWorker-{i}")
            worker.start()
            self.workers.append(worker)
        
        logger.info(f"Background task queue started with {num_workers} workers")
    
    def _worker_loop(self):
        """Main loop for worker threads."""
        from queue import Empty
        
        while self.running:
            try:
                # Get job from queue (timeout to allow shutdown)
                job_id, func = self.job_queue.get(timeout=1)
                
                # Execute the job
                self._execute_job(job_id, func)
                
            except Empty:
                # Queue timeout is expected, just continue
                pass
            except Exception as exc:
                # Other errors
                if self.running:
                    logger.error(f"Worker error: {exc}")
    
    def _execute_job(self, job_id: str, func: Callable):
        """Execute a job and update its status."""
        session = self.Session()
        job_result = None
        try:
            # Update status to running
            job_result = session.query(JobResult).filter_by(job_id=job_id).first()
            if job_result:
                job_result.status = JobStatus.RUNNING.value
                job_result.started_at = datetime.utcnow()
                session.commit()
                logger.info(f"Job {job_id} started")
            
            # Execute the function
            result = func()
            
            # Update with success
            if job_result:
                job_result.status = JobStatus.COMPLETED.value
                job_result.result = json.dumps(result) if result else None
                job_result.completed_at = datetime.utcnow()
                session.commit()
            logger.info(f"Job {job_id} completed successfully")
            
        except Exception as exc:
            logger.exception(f"Job {job_id} failed with error: {exc}")
            if job_result:
                job_result.status = JobStatus.FAILED.value
                job_result.error = str(exc)
                job_result.completed_at = datetime.utcnow()
                session.commit()
        finally:
            session.close()
    
    def submit_job(
        self,
        job_type: str,
        func: Callable,
        job_id: Optional[str] = None,
        input_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Submit a job to the queue.
        
        Args:
            job_type: Type of job (e.g., 'ingest_pdf')
            func: Callable to execute
            job_id: Optional job ID; generated if not provided
            input_data: Input parameters to store
        
        Returns:
            Job ID
        """
        if not job_id:
            job_id = str(uuid.uuid4())
        
        # Create job result record
        session = self.Session()
        try:
            job_result = JobResult(
                job_id=job_id,
                status=JobStatus.PENDING.value,
                job_type=job_type,
                input_data=json.dumps(input_data) if input_data else None,
            )
            session.add(job_result)
            session.commit()
            logger.info(f"Created job {job_id} of type {job_type}")
        finally:
            session.close()
        
        # Add to queue for processing
        self.job_queue.put((job_id, func))
        logger.info(f"Job {job_id} queued for processing")
        
        return job_id
    
    def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        Get the status of a job.
        
        Args:
            job_id: Job ID to check
        
        Returns:
            Job status dict or None if not found
        """
        session = self.Session()
        try:
            job_result = session.query(JobResult).filter_by(job_id=job_id).first()
            if not job_result:
                return None
            
            result_dict = {
                "job_id": job_result.job_id,
                "status": job_result.status,
                "job_type": job_result.job_type,
                "created_at": job_result.created_at.isoformat() if job_result.created_at else None,
                "started_at": job_result.started_at.isoformat() if job_result.started_at else None,
                "completed_at": job_result.completed_at.isoformat() if job_result.completed_at else None,
                "result": json.loads(job_result.result) if job_result.result else None,
                "error": job_result.error,
            }
            return result_dict
        finally:
            session.close()
    
    def get_job_result(self, job_id: str) -> Optional[Dict[str, Any]]:
        """Get the result of a completed job."""
        status = self.get_job_status(job_id)
        if not status:
            return None
        
        if status["status"] == JobStatus.COMPLETED.value:
            return status.get("result")
        elif status["status"] == JobStatus.FAILED.value:
            raise RuntimeError(f"Job failed: {status.get('error')}")
        else:
            raise RuntimeError(f"Job is still {status['status']}")
    
    def cancel_job(self, job_id: str) -> bool:
        """Cancel a pending job."""
        session = self.Session()
        try:
            job_result = session.query(JobResult).filter_by(job_id=job_id).first()
            if job_result and job_result.status == JobStatus.PENDING.value:
                job_result.status = JobStatus.FAILED.value
                job_result.error = "Cancelled by user"
                job_result.completed_at = datetime.utcnow()
                session.commit()
                logger.info(f"Job {job_id} cancelled")
                return True
        except Exception as exc:
            logger.error(f"Failed to cancel job {job_id}: {exc}")
        finally:
            session.close()
        
        return False
    
    def shutdown(self):
        """Gracefully shutdown the task queue."""
        logger.info("Shutting down task queue...")
        self.running = False
        
        # Wait for workers to finish
        for worker in self.workers:
            worker.join(timeout=5)
        
        logger.info("Task queue shut down")


# Global task queue instance
_task_queue: Optional[TaskQueue] = None


def get_task_queue() -> TaskQueue:
    """Get or create the global task queue instance."""
    global _task_queue
    if _task_queue is None:
        _task_queue = TaskQueue()
    return _task_queue
