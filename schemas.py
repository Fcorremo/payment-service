from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class PaymentRequest(BaseModel):
    amount: float
    currency: str
    idempotency_key: str
    description: Optional[str] = None

class PaymentResponse(BaseModel):
    id: str
    amount: float
    currency: str
    status: str
    idempotency_key: str
    provider_reference: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True