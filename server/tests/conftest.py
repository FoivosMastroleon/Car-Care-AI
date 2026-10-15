import pytest
from uuid import UUID
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.main import app
from src.database import Base, get_db
from src.models.user import User, RoleEnum



@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def register_user(client, db_session):
    def _register_user(username="nikos", email=None, password="secret123", role=None):
        email = email or f"{username}@example.com"
        response = client.post("/api/auth/register", json={"username": username, "email": email, "password": password})
        assert response.status_code == 200

        if role is not None:
            user = db_session.get(User, UUID(response.json()["user"]["id"]))
            user.role = role
            db_session.commit()

        return {"Authorization": f"Bearer {response.json()['accessToken']}"}

    return _register_user


@pytest.fixture
def auth_headers(register_user):
    return register_user()


@pytest.fixture
def admin_headers(register_user):
    return register_user(username="admin", role=RoleEnum.admin)


@pytest.fixture
def vehicle(client, auth_headers):
    response = client.post("/api/vehicles", json={
        "make": "Toyota",
        "model": "Yaris",
        "year": 2018,
        "fuelType": "petrol",
        "licensePlate": "ABC-1234",
        "vin": "JTDKB20U793456789",
        "mileage": 85000,
    }, headers=auth_headers)
    assert response.status_code == 200
    return response.json()
