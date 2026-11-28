from pydantic import BaseModel

from agentic_patterns.core.contracts import AnalysisReport, Source


class Question(BaseModel):
    id: str
    text: str


class BriefRequest(BaseModel):
    request_id: str
    topic: str
    questions: list[Question]


class Bundle(BaseModel):
    request: BriefRequest
    sources: list[Source]


class Analysed(BaseModel):
    request: BriefRequest
    sources: list[Source]
    report: AnalysisReport
