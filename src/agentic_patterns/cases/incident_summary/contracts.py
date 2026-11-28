from datetime import datetime

from pydantic import BaseModel

from agentic_patterns.core.contracts import AnalysisReport, Source


class IncidentRequest(BaseModel):
    request_id: str
    service: str
    start: datetime
    end: datetime


class Bundle(BaseModel):
    request: IncidentRequest
    sources: list[Source]


class Analysed(BaseModel):
    request: IncidentRequest
    sources: list[Source]
    report: AnalysisReport
