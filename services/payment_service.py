import uuid
import time
import random
from sqlalchemy.orm import Session
from models import Payment
from schemas import PaymentRequest

# Mock de la pasarela de pagos
def mock_payment_gateway(amount: float, currency: str):
    responses = [
        {"success": True, "reference": str(uuid.uuid4())},
        {"success": True, "reference": str(uuid.uuid4())},
        {"success": True, "reference": str(uuid.uuid4())},
        {"success": False, "error": "insufficient_funds"},
        {"success": False, "error": "network_error"},
    ]
    return random.choice(responses)

# Retry con backoff exponencial
def call_gateway_with_retry(amount: float, currency: str, max_retries: int = 3):
    for attempt in range(max_retries):
        result = mock_payment_gateway(amount, currency)
        
        if result["success"]:
            return result
        
        if result["error"] == "insufficient_funds":
            # Error de negocio — no reintentamos
            return result
        
        if result["error"] == "network_error" and attempt < max_retries - 1:
            wait = 2 ** attempt  # 1s, 2s, 4s
            print(f"Error de red, reintentando en {wait}s... (intento {attempt + 1})")
            time.sleep(wait)
    
    return {"success": False, "error": "max_retries_exceeded"}

# Servicio principal
def create_payment(db: Session, payment_data: PaymentRequest):
    # Idempotencia — si ya existe el key, devolvemos el pago existente
    existing = db.query(Payment).filter(
        Payment.idempotency_key == payment_data.idempotency_key
    ).first()
    
    if existing:
        return existing
    
    # Llamada a la pasarela con retry
    gateway_result = call_gateway_with_retry(payment_data.amount, payment_data.currency)
    
    # Determinamos el status
    if gateway_result["success"]:
        status = "completed"
        provider_reference = gateway_result["reference"]
    elif gateway_result["error"] == "insufficient_funds":
        status = "failed"
        provider_reference = None
    else:
        status = "failed"
        provider_reference = None
    
    # Guardamos en BD
    payment = Payment(
        amount=payment_data.amount,
        currency=payment_data.currency,
        idempotency_key=payment_data.idempotency_key,
        description=payment_data.description,
        status=status,
        provider_reference=provider_reference
    )
    
    db.add(payment)
    db.commit()
    db.refresh(payment)
    
    return payment