from pydantic import BaseModel
from typing import Optional


class Job(BaseModel):
    id: Optional[int] = None
    title: str
    company: str
    location: Optional[str] = None
    url: str
    source: Optional[str] = None
    salary: Optional[str] = None
    description: Optional[str] = None
    posted_date: Optional[str] = None
    visa_sponsor: bool = False
    fetched_at: Optional[str] = None
    is_new: bool = True


class ApplicationCreate(BaseModel):
    job_id: Optional[int] = None
    company: str
    title: str
    location: Optional[str] = None
    url: Optional[str] = None
    status: str = "Interested"
    resume_version: Optional[str] = None
    notes: Optional[str] = None
    applied_date: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    resume_version: Optional[str] = None
    notes: Optional[str] = None
    applied_date: Optional[str] = None


class Application(ApplicationCreate):
    id: int
    last_updated: Optional[str] = None
