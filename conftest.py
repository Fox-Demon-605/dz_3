import pytest
import requests
import psycopg2
from psycopg2.extras import RealDictCursor


def pytest_addoption(parser):
    parser.addoption(
        "--db-url",
        action="store",
        default="dbname=test_db user=postgres password=postgres host=localhost port=5432",
    )
    parser.addoption(
        "--base-url",
        action="store",
        default="http://localhost:8000",
        help="Базовый URL API"
    )


@pytest.fixture(scope="session")
def base_url(request):
    return request.config.getoption("--base-url")


@pytest.fixture(scope="session")
def db_connection(request):
    db_url = request.config.getoption("--db-url")
    connection = psycopg2.connect(db_url, cursor_factory=RealDictCursor)
    yield connection
    connection.close()


@pytest.fixture()
def db_cursor(db_connection):
    cursor = db_connection.cursor()
    yield cursor
    db_connection.commit()
    cursor.close()


@pytest.fixture()
def api_session():
    session = requests.Session()
    yield session
    session.close()


@pytest.fixture()
def clean_users_table(db_cursor):
    db_cursor.execute("DELETE FROM users;")