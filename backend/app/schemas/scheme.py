from typing import List, Optional

from pydantic import BaseModel, Field


class SchemeOption(BaseModel):
    id: str
    name: str
    category: str
    benefit: str
    eligibility: str
    documents: str
    deadline: str
    url: str


class SchemeRecommendationRequest(BaseModel):
    farmer_profile: str = Field(..., min_length=5, max_length=5000)
    language: str = Field(default="en-IN", max_length=16)
    schemes: List[SchemeOption] = Field(default_factory=list, max_length=50)


class RecommendedScheme(BaseModel):
    scheme_id: str
    reason: str
    eligibility_notes: str
    next_step: str


class SchemeRecommendationResponse(BaseModel):
    recommendations: List[RecommendedScheme]
    follow_up_questions: List[str] = Field(default_factory=list)
    disclaimer: str
    model_used: str
