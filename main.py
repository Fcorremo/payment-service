from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import engine, get_db, Base
from models import Payment
from schemas import PaymentRequest, PaymentResponse
from services.payment_service import create_payment as process_payment

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Payment Service")

@app.get("/")
def hello():
    return {"message": "Payment Service activo"}

@app.post("/payments", response_model=PaymentResponse)
def create_payment(payment: PaymentRequest, db: Session = Depends(get_db)):
    return process_payment(db, payment)

@app.get("/payments/{payment_id}", response_model=PaymentResponse)
def get_payment(payment_id: str, db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    return payment

@app.post("/payments/{payment_id}/refund", response_model=PaymentResponse)
def refund_payment(payment_id: str, db: Session = Depends(get_db)):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Pago no encontrado")
    if payment.status != "completed":
        raise HTTPException(status_code=400, detail="Solo se pueden reembolsar pagos completados")
    payment.status = "refunded"
    db.commit()
    db.refresh(payment)
    return payment