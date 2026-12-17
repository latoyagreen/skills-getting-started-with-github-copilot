from copy import deepcopy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture(autouse=True)
def restore_activities():
    original_activities = deepcopy(activities)
    yield
    activities.clear()
    activities.update(original_activities)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_root_redirects_to_activity_page(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_activity_data(client):
    response = client.get("/activities")

    assert response.status_code == 200
    assert "Chess Club" in response.json()
    assert response.json()["Chess Club"]["participants"] == [
        "michael@mergington.edu",
        "daniel@mergington.edu",
    ]


def test_signup_adds_participant(client):
    response = client.post(
        "/activities/Basketball Club/signup",
        params={"email": "student@example.edu"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up student@example.edu for Basketball Club"
    }
    assert "student@example.edu" in activities["Basketball Club"]["participants"]


def test_signup_rejects_duplicate_participant(client):
    signup_url = "/activities/Basketball Club/signup"
    params = {"email": "student@example.edu"}
    client.post(signup_url, params=params)

    response = client.post(signup_url, params=params)

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Student is already signed up for this activity"
    )
    assert activities["Basketball Club"]["participants"].count("student@example.edu") == 1


def test_unregister_removes_participant(client):
    email = "student@example.edu"
    client.post(
        "/activities/Basketball Club/signup",
        params={"email": email},
    )

    response = client.delete(
        "/activities/Basketball Club/participants",
        params={"email": email},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered student@example.edu from Basketball Club"
    }
    assert email not in activities["Basketball Club"]["participants"]


def test_unregister_rejects_unregistered_participant(client):
    response = client.delete(
        "/activities/Basketball Club/participants",
        params={"email": "student@example.edu"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("post", "/activities/Unknown/signup"),
        ("delete", "/activities/Unknown/participants"),
    ],
)
def test_registration_routes_reject_unknown_activity(client, method, path):
    response = client.request(method, path, params={"email": "student@example.edu"})

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"
