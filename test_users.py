import pytest


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "A", "email": "a@test.com", "age": 18},
        {"name": "Test User", "email": "test1@test.com", "age": 30},
        {"name": "Z" * 50, "email": "maxlen@test.com", "age": 99},
    ]
)
def test_create_user_positive(api_session, base_url, db_cursor, clean_users_table, payload):
    response = api_session.post(f"{base_url}/users", json=payload)

    assert response.status_code in (200, 201)

    response_json = response.json()
    assert "id" in response_json
    assert response_json["name"] == payload["name"]
    assert response_json["email"] == payload["email"]
    assert response_json["age"] == payload["age"]

    user_id = response_json["id"]

    db_cursor.execute(
        "SELECT id, name, email, age FROM users WHERE id = %s;",
        (user_id,)
    )
    user_from_db = db_cursor.fetchone()

    assert user_from_db is not None
    assert user_from_db["id"] == user_id
    assert user_from_db["name"] == payload["name"]
    assert user_from_db["email"] == payload["email"]
    assert user_from_db["age"] == payload["age"]


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "bad@test.com", "age": 25},
        {"name": "User", "email": "not-email", "age": 25},
        {"name": "User", "email": "bad@test.com", "age": 17},
        {"name": "User", "email": "bad@test.com", "age": 100},
        {"name": "U" * 51, "email": "bad@test.com", "age": 25},
    ]
)
def test_create_user_negative(api_session, base_url, db_cursor, clean_users_table, payload):
    response = api_session.post(f"{base_url}/users", json=payload)

    assert response.status_code in (400, 422)

    response_json = response.json()
    assert "error" in response_json or "message" in response_json

    db_cursor.execute(
        "SELECT id FROM users WHERE email = %s;",
        (payload["email"],)
    )
    user_from_db = db_cursor.fetchone()

    assert user_from_db is None


def test_get_user_by_id_positive(api_session, base_url, db_cursor, clean_users_table):
    db_cursor.execute(
        """
        INSERT INTO users (name, email, age)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        ("Ivan", "ivan@test.com", 25)
    )
    user_id = db_cursor.fetchone()["id"]

    response = api_session.get(f"{base_url}/users/{user_id}")

    assert response.status_code == 200

    response_json = response.json()
    assert response_json["id"] == user_id
    assert response_json["name"] == "Ivan"
    assert response_json["email"] == "ivan@test.com"
    assert response_json["age"] == 25


def test_get_user_by_id_negative(api_session, base_url, clean_users_table):
    response = api_session.get(f"{base_url}/users/999999")

    assert response.status_code in (404, 400)

    response_json = response.json()
    assert "error" in response_json or "message" in response_json


def test_get_all_users(api_session, base_url, db_cursor, clean_users_table):
    db_cursor.execute(
        """
        INSERT INTO users (name, email, age)
        VALUES
        (%s, %s, %s),
        (%s, %s, %s);
        """,
        ("User1", "user1@test.com", 21, "User2", "user2@test.com", 22)
    )

    response = api_session.get(f"{base_url}/users")

    assert response.status_code == 200

    response_json = response.json()
    assert isinstance(response_json, list)
    assert len(response_json) >= 2

    emails = [user["email"] for user in response_json]
    assert "user1@test.com" in emails
    assert "user2@test.com" in emails


def test_update_user_positive(api_session, base_url, db_cursor, clean_users_table):
    db_cursor.execute(
        """
        INSERT INTO users (name, email, age)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        ("Old Name", "old@test.com", 20)
    )
    user_id = db_cursor.fetchone()["id"]

    update_payload = {
        "name": "New Name",
        "email": "new@test.com",
        "age": 35
    }

    response = api_session.put(f"{base_url}/users/{user_id}", json=update_payload)

    assert response.status_code == 200

    response_json = response.json()
    assert response_json["id"] == user_id
    assert response_json["name"] == update_payload["name"]
    assert response_json["email"] == update_payload["email"]
    assert response_json["age"] == update_payload["age"]

    db_cursor.execute(
        "SELECT id, name, email, age FROM users WHERE id = %s;",
        (user_id,)
    )
    user_from_db = db_cursor.fetchone()

    assert user_from_db is not None
    assert user_from_db["id"] == user_id
    assert user_from_db["name"] == update_payload["name"]
    assert user_from_db["email"] == update_payload["email"]
    assert user_from_db["age"] == update_payload["age"]


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "email": "new@test.com", "age": 30},
        {"name": "User", "email": "wrong_email", "age": 30},
        {"name": "User", "email": "new@test.com", "age": -1},
    ]
)
def test_update_user_negative(api_session, base_url, db_cursor, clean_users_table, payload):
    db_cursor.execute(
        """
        INSERT INTO users (name, email, age)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        ("Old Name", "old@test.com", 20)
    )
    user_id = db_cursor.fetchone()["id"]

    response = api_session.put(f"{base_url}/users/{user_id}", json=payload)

    assert response.status_code in (400, 422)

    response_json = response.json()
    assert "error" in response_json or "message" in response_json

    db_cursor.execute(
        "SELECT name, email, age FROM users WHERE id = %s;",
        (user_id,)
    )
    user_from_db = db_cursor.fetchone()

    assert user_from_db["name"] == "Old Name"
    assert user_from_db["email"] == "old@test.com"
    assert user_from_db["age"] == 20


def test_delete_user_positive(api_session, base_url, db_cursor, clean_users_table):
    db_cursor.execute(
        """
        INSERT INTO users (name, email, age)
        VALUES (%s, %s, %s)
        RETURNING id;
        """,
        ("Delete Me", "delete@test.com", 40)
    )
    user_id = db_cursor.fetchone()["id"]

    response = api_session.delete(f"{base_url}/users/{user_id}")

    assert response.status_code in (200, 204)

    if response.status_code == 200:
        response_json = response.json()
        assert "message" in response_json or response_json.get("deleted") is True

    db_cursor.execute(
        "SELECT id FROM users WHERE id = %s;",
        (user_id,)
    )
    user_from_db = db_cursor.fetchone()

    assert user_from_db is None


def test_delete_user_negative(api_session, base_url, clean_users_table):
    response = api_session.delete(f"{base_url}/users/999999")

    assert response.status_code in (404, 400)

    response_json = response.json()
    assert "error" in response_json or "message" in response_json
