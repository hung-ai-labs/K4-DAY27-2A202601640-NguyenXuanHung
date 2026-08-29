"""Data models shared by the workflow and the approval UI."""

from pydantic import BaseModel


class AuditEntry(BaseModel):
    timestamp: str
    customer_id: str
    agent_id: str
    action: str
    confidence: float
    reviewer_id: str
    decision: str

