# Payment Service

Microservicio de integración con pasarela de pagos construido con Python y FastAPI.

## Stack

- **FastAPI** — framework web y API REST
- **SQLAlchemy** — ORM para base de datos
- **SQLite** — base de datos local
- **Pydantic** — validación de datos
- **pytest** — tests automatizados

## Endpoints

| Método | Ruta | Descripción |
|--------|------|-------------|
| POST | `/payments` | Iniciar un pago |
| GET | `/payments/{id}` | Consultar estado de un pago |
| POST | `/payments/{id}/refund` | Solicitar reembolso |

## Decisiones de diseño

- **Idempotencia**: si se recibe el mismo `idempotency_key` dos veces, se devuelve el pago existente sin generar un cobro duplicado.
- **Retry con backoff exponencial**: los errores de red se reintentan hasta 3 veces con esperas de 1s, 2s y 4s. Los errores de negocio (fondos insuficientes) no se reintentan.
- **Mock de pasarela**: simula respuestas reales (éxito, fondos insuficientes, error de red) para pruebas sin depender de Stripe o MercadoPago.
- **SQLite**: elegido por simplicidad. En producción se reemplazaría por PostgreSQL cambiando solo el `DATABASE_URL`.

## Cómo correrlo localmente

### 1. Clonar el repositorio

```bash
git clone https://github.com/TU_USUARIO/payment-service.git
cd payment-service
```

### 2. Instalar dependencias

```bash
pip install fastapi uvicorn sqlalchemy pytest httpx tenacity
```

### 3. Correr el servidor

```bash
python -m uvicorn main:app --reload
```

### 4. Abrir la documentación

http://localhost:8000/docs

### 5. Correr los tests

```bash
python -m pytest tests/ -v
```