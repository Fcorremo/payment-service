import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from database import Base, get_db
from main import app

engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def client():
    return TestClient(app)

def test_create_payment(client):
    response = client.post("/payments", json={
        "amount": 50000,
        "currency": "COP",
        "idempotency_key": "test-001",
        "description": "Test pago"
    })
    assert response.status_code == 200
    data = response.json()
    assert data["amount"] == 50000
    assert data["currency"] == "COP"
    assert data["status"] in ["completed", "failed"]

def test_idempotency(client):
    payload = {
        "amount": 50000,
        "currency": "COP",
        "idempotency_key": "test-002"
    }
    response1 = client.post("/payments", json=payload)
    response2 = client.post("/payments", json=payload)
    assert response1.status_code == 200
    assert response2.status_code == 200
    assert response1.json()["id"] == response2.json()["id"]

def test_get_payment_not_found(client):
    response = client.get("/payments/id-que-no-existe")
    assert response.status_code == 404

def test_refund_failed_payment(client):
    response = client.post("/payments", json={
        "amount": 50000,
        "currency": "COP",
        "idempotency_key": "test-003"
    })
    payment = response.json()
    if payment["status"] == "failed":
        refund = client.post(f"/payments/{payment['id']}/refund")
        assert refund.status_code == 400

from unittest.mock import patch

def test_retry_on_network_error(client):
    # Forzamos que la pasarela siempre responda network_error
    with patch("services.payment_service.mock_payment_gateway") as mock:
        mock.return_value = {"success": False, "error": "network_error"}
        
        response = client.post("/payments", json={
            "amount": 50000,
            "currency": "COP",
            "idempotency_key": "test-retry-001"
        })
        
        assert response.status_code == 200
        assert response.json()["status"] == "failed"
        # Verificamos que intentó 3 veces
        assert mock.call_count == 3