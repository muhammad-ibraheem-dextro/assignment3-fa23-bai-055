import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    storage_file = tmp_path / "test_submissions.json"
    app = create_app(storage_path=str(storage_file))
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_complete_details_and_valid_url_saved(client):
    """Test Case 1: Complete details and valid submission URL -> Submission is saved successfully."""
    response = client.post(
        "/submit",
        json={
            "student_name": "Muhammad Ibraheem",
            "reg_number": "FA23-BAI-055",
            "assignment_title": "CSC418 Assignment 3",
            "submission_url": "https://github.com/muhammad-ibraheem-dextro/assignment3-fa23-bai-055",
        },
    )
    assert response.status_code == 201
    data = response.get_json()
    assert data["status"] == "saved"
    assert data["submission"]["reg_number"] == "FA23-BAI-055"

    # Confirm the submission is persisted and displayed
    list_resp = client.get("/api/submissions")
    assert list_resp.status_code == 200
    saved = list_resp.get_json()["submissions"]
    assert len(saved) == 1
    assert saved[0]["student_name"] == "Muhammad Ibraheem"

    page_resp = client.get("/")
    assert page_resp.status_code == 200
    assert b"FA23-BAI-055" in page_resp.data


def test_missing_registration_number_rejected(client):
    """Test Case 2: Missing registration number -> Submission is rejected."""
    response = client.post(
        "/submit",
        json={
            "student_name": "Muhammad Ibraheem",
            "reg_number": "",
            "assignment_title": "CSC418 Assignment 3",
            "submission_url": "https://github.com/muhammad-ibraheem-dextro/assignment3-fa23-bai-055",
        },
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["status"] == "rejected"
    assert any("registration number" in err.lower() for err in data["errors"])

    list_resp = client.get("/api/submissions")
    assert len(list_resp.get_json()["submissions"]) == 0


def test_invalid_submission_url_rejected_and_not_saved(client):
    """Test Case 3: Invalid submission URL -> Submission is rejected and not saved."""
    response = client.post(
        "/submit",
        json={
            "student_name": "Muhammad Ibraheem",
            "reg_number": "FA23-BAI-055",
            "assignment_title": "CSC418 Assignment 3",
            "submission_url": "not-a-valid-url",
        },
    )
    assert response.status_code == 400
    data = response.get_json()
    assert data["status"] == "rejected"
    assert any("url" in err.lower() for err in data["errors"])

    list_resp = client.get("/api/submissions")
    assert len(list_resp.get_json()["submissions"]) == 0
