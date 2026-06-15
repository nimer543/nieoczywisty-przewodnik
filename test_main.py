import pytest
import os
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base, get_db
from main import app
import models

# Use a temporary test database file
TEST_DATABASE_URL = "sqlite:///./test_temp.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    # Create tables
    Base.metadata.create_all(bind=engine)
    yield
    # Drop tables after tests finish
    Base.metadata.drop_all(bind=engine)
    # Delete file if exists
    if os.path.exists("test_temp.db"):
        try:
            os.remove("test_temp.db")
        except Exception:
            pass

@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)
    
    # Seed admins to test admin routes
    admin_user = models.User(
        username="artem_admin",
        email="artem@admin.com",
        hashed_password="hashed_placeholder",
        role="admin"
    )
    session.add(admin_user)
    session.commit()
    
    yield session
    
    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()



def test_register_and_login(client):
    # 1. Test Registration
    reg_response = client.post("/register", json={
        "username": "tester",
        "email": "tester@example.com",
        "password": "testerpassword"
    })
    assert reg_response.status_code == 201
    assert reg_response.json()["username"] == "tester"
    
    # 2. Test Double Registration (should fail)
    reg_dup = client.post("/register", json={
        "username": "tester",
        "email": "tester2@example.com",
        "password": "testerpassword"
    })
    assert reg_dup.status_code == 400

    # 3. Test Login failure
    login_fail = client.post("/token", data={
        "username": "tester",
        "password": "wrongpassword"
    })
    assert login_fail.status_code == 401

    # 4. Test Login success
    login_ok = client.post("/token", data={
        "username": "tester",
        "password": "testerpassword"
    })
    assert login_ok.status_code == 200
    assert "access_token" in login_ok.json()


def test_create_auction_validation(client):
    # Login to get token
    client.post("/register", json={
        "username": "owner",
        "email": "owner@example.com",
        "password": "password"
    })
    login_res = client.post("/token", data={"username": "owner", "password": "password"})
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Try adding commercial brand (should fail due to blacklist)
    response_brand = client.post("/auctions", headers=headers, data={
        "title": "Super McDonalds secret room",
        "description": "Hidden gem in the back of a fast food store.",
        "category": "Przygoda",
        "starting_price": 50.0,
        "start_date": datetime.utcnow().isoformat(),
        "end_date": (datetime.utcnow() + timedelta(days=2)).isoformat(),
        "latitude": 52.2,
        "longitude": 21.0
    }, files={"file": ("test.jpg", b"dummy_content", "image/jpeg")})
    assert response_brand.status_code == 400
    assert "Wykrzyto" in response_brand.json()["detail"] or "komercyjną" in response_brand.json()["detail"]

    # 2. Add valid Hidden Gem
    response_valid = client.post("/auctions", headers=headers, data={
        "title": "Secret Garden Courtyard",
        "description": "Beautiful authentic local garden path hidden from public streets.",
        "category": "Spokój",
        "starting_price": 25.0,
        "start_date": datetime.utcnow().isoformat(),
        "end_date": (datetime.utcnow() + timedelta(days=2)).isoformat(),
        "latitude": 52.25,
        "longitude": 21.05
    }, files={"file": ("test.jpg", b"dummy_content", "image/jpeg")})
    assert response_valid.status_code == 201
    assert response_valid.json()["verification_status"] == "pending" # starts as pending


#
