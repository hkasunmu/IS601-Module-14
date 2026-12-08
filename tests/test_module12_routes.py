
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.users import get_engine, get_session


@pytest.fixture
def client():

    engine = get_engine()

    with engine.connect() as connection:

        outer_transaction = connection.begin()

        try:

            def testing_session():

                with Session(
                    bind=connection,
                    join_transaction_mode="create_savepoint",
                ) as session:
                    yield session

            app.dependency_overrides[get_session] = testing_session

            with TestClient(app) as client:
                yield client

        finally:

            app.dependency_overrides.pop(get_session, None)
            outer_transaction.rollback()


def create_authenticated_user(client):

    username = "module14_" + uuid4().hex[:12]

    payload = {
        "username": username,
        "email": username + "@example.com",
        "password": "SafePassword123!",
    }

    registered = client.post(
        "/register",
        json=payload,
    )

    assert registered.status_code == 201

    logged_in = client.post(
        "/login",
        json={
            "email": payload["email"],
            "password": payload["password"],
        },
    )

    assert logged_in.status_code == 200

    token = logged_in.json()["access_token"]

    return {"Authorization": "Bearer " + token}


def test_register_login_password_security_and_conflict(client):

    username = "module14_" + uuid4().hex[:12]

    payload = {
        "username": username,
        "email": username + "@example.com",
        "password": "SafePassword123!",
    }

    registered = client.post(
        "/users/register",
        json=payload,
    )

    assert registered.status_code == 201

    data = registered.json()

    assert data["username"] == username
    assert "password" not in data
    assert "password_hash" not in data

    logged_in = client.post(
        "/users/login",
        json={
            "username": username,
            "password": payload["password"],
        },
    )

    assert logged_in.status_code == 200
    assert logged_in.json()["id"] == data["id"]
    assert "password_hash" not in logged_in.json()

    assert client.post(
        "/users/login",
        json={
            "username": username,
            "password": "bad-password",
        },
    ).status_code == 401

    assert client.post(
        "/users/login",
        json={
            "username": "no_such_user",
            "password": "bad",
        },
    ).status_code == 401

    assert client.post(
        "/users/register",
        json=payload,
    ).status_code == 409

    assert client.get(
        f"/users/{data['id']}"
    ).status_code == 200


def test_registration_validation(client):

    invalid = client.post(
        "/users/register",
        json={
            "username": "a",
            "email": "nope",
            "password": "123",
        },
    )

    assert invalid.status_code == 422


def test_calculation_bread_lifecycle(client):

    headers = create_authenticated_user(client)

    # BROWSE
    initial = client.get(
        "/calculations",
        headers=headers,
    )

    assert initial.status_code == 200
    assert initial.json() == []

    # ADD
    created = client.post(
        "/calculations",
        headers=headers,
        json={"a": 10, "b": 5, "type": "Add"},
    )

    assert created.status_code == 201

    item = created.json()

    assert item["result"] == 15

    calc_id = item["id"]

    listed = client.get(
        "/calculations",
        headers=headers,
    )

    assert listed.status_code == 200

    assert any(
        item["id"] == calc_id
        for item in listed.json()
    )

    # READ
    fetched = client.get(
        f"/calculations/{calc_id}",
        headers=headers,
    )

    assert fetched.status_code == 200
    assert fetched.json()["type"] == "Add"

    # EDIT
    updated = client.put(
        f"/calculations/{calc_id}",
        headers=headers,
        json={"a": 20, "b": 4, "type": "Divide"},
    )

    assert updated.status_code == 200
    assert updated.json()["result"] == 5

    saved = client.get(
        f"/calculations/{calc_id}",
        headers=headers,
    )

    assert saved.json()["result"] == 5

    # DELETE
    deleted = client.delete(
        f"/calculations/{calc_id}",
        headers=headers,
    )

    assert deleted.status_code == 204

    assert client.get(
        f"/calculations/{calc_id}",
        headers=headers,
    ).status_code == 404


def test_calculation_validation_and_missing_records(client):

    headers = create_authenticated_user(client)

    invalid_inputs = [
        {"a": 10, "b": 0, "type": "Divide"},
        {"a": 1, "b": 2, "type": "Power"},
        {"a": "abc", "b": 2, "type": "Add"},
    ]

    for payload in invalid_inputs:

        assert client.post(
            "/calculations",
            headers=headers,
            json=payload,
        ).status_code == 422

    assert client.get(
        "/calculations/999999999",
        headers=headers,
    ).status_code == 404

    assert client.put(
        "/calculations/999999999",
        headers=headers,
        json={"a": 1, "b": 2, "type": "Add"},
    ).status_code == 404

    assert client.delete(
        "/calculations/999999999",
        headers=headers,
    ).status_code == 404


def test_unauthorized_access(client):

    payload = {
        "a": 10,
        "b": 5,
        "type": "Add",
    }

    assert client.get(
        "/calculations"
    ).status_code == 401

    assert client.post(
        "/calculations",
        json=payload,
    ).status_code == 401

    assert client.get(
        "/calculations/1"
    ).status_code == 401

    assert client.put(
        "/calculations/1",
        json=payload,
    ).status_code == 401

    assert client.delete(
        "/calculations/1"
    ).status_code == 401

    assert client.get(
        "/calculations",
        headers={"Authorization": "Bearer invalid-token"},
    ).status_code == 401


def test_user_calculation_isolation(client):

    owner_headers = create_authenticated_user(client)
    other_headers = create_authenticated_user(client)

    created = client.post(
        "/calculations",
        headers=owner_headers,
        json={"a": 20, "b": 5, "type": "Add"},
    )

    assert created.status_code == 201

    calc_id = created.json()["id"]

    other_list = client.get(
        "/calculations",
        headers=other_headers,
    )

    assert other_list.status_code == 200
    assert other_list.json() == []

    assert client.get(
        f"/calculations/{calc_id}",
        headers=other_headers,
    ).status_code == 404

    assert client.put(
        f"/calculations/{calc_id}",
        headers=other_headers,
        json={"a": 100, "b": 5, "type": "Add"},
    ).status_code == 404

    assert client.delete(
        f"/calculations/{calc_id}",
        headers=other_headers,
    ).status_code == 404

    original = client.get(
        f"/calculations/{calc_id}",
        headers=owner_headers,
    )

    assert original.status_code == 200
    assert original.json()["result"] == 25
