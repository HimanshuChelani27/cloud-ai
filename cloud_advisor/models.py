"""Data models for Cloud Advisor Agent"""
from pydantic import BaseModel, Field
from typing import Optional, List, Literal


class MicroserviceInfo(BaseModel):
    """Information about a microservice"""
    name: str
    type: Literal["API", "Backend", "Frontend", "Worker", "Queue", "Other"]
    tech_stack: str
    containerized: bool = True


class DatabaseInfo(BaseModel):
    """Database information"""
    type: str
    size_gb: Optional[float] = None
    read_heavy: bool = False


class ProjectRequirements(BaseModel):
    """Complete project requirements"""
    microservices: List[MicroserviceInfo] = Field(default_factory=list)
    database: Optional[DatabaseInfo] = None
    traffic_rps: Optional[int] = None  # requests per second
    budget_monthly_usd: Optional[int] = None
    region: Optional[str] = None
    high_availability: bool = False
    

class CloudRecommendation(BaseModel):
    """Cloud service recommendation"""
    service_name: str
    cloud_provider: str
    for_component: str
    reason: str
    estimated_cost_monthly: Optional[float] = None


class AdvisorResponse(BaseModel):
    """Response from cloud advisor"""
    message: str
    recommendations: List[CloudRecommendation] = Field(default_factory=list)
    total_cost_estimate: Optional[dict] = None
    needs_more_info: bool = True
    next_question: Optional[str] = None

