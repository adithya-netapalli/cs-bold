import pytest
import razorpay

from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient
from requests.exceptions import ConnectionError
from sqlalchemy.exc import SQLAlchemyError

from app.main import app
from app.database import get_db


client = TestClient(app)

PAYMENT_DATA = {
    "razorpay_order_id": "order_test123",
    "razorpay_payment_id": "pay_test123",
    "razorpay_signature": "test_signature"
}


@pytest.fixture
def mock_db():
    db = MagicMock()

    order = MagicMock()
    order.razorpay_order_id = "order_test123"
    order.razorpay_payment_id = None
    order.status = "created"

    query = db.query.return_value.filter.return_value

    query.first.return_value = order

    query.populate_existing.return_value \
        .with_for_update.return_value \
        .first.return_value = order

    app.dependency_overrides[get_db] = lambda: db

    yield db

    app.dependency_overrides.pop(get_db, None)


# Test 1: Razorpay rejects payment ID
def test_razorpay_bad_request(mock_db):

    with patch(
        "app.routers.payments.verify_payment_signature",
        return_value=True
    ), patch(
        "app.routers.payments.fetch_payment",
        side_effect=razorpay.errors.BadRequestError(
            "Invalid payment"
        )
    ):
        response = client.post(
            "/payments/verify-payment",
            json=PAYMENT_DATA
        )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Unable to retrieve payment details"
    )

    mock_db.commit.assert_not_called()


# Test 2: Razorpay server failure
def test_razorpay_server_error(mock_db):

    with patch(
        "app.routers.payments.verify_payment_signature",
        return_value=True
    ), patch(
        "app.routers.payments.fetch_payment",
        side_effect=razorpay.errors.ServerError(
            "Server unavailable"
        )
    ):
        response = client.post(
            "/payments/verify-payment",
            json=PAYMENT_DATA
        )

    assert response.status_code == 502
    assert response.json()["detail"] == (
        "Payment service temporarily unavailable"
    )

    mock_db.commit.assert_not_called()


# Test 3: Network connection failure
def test_network_failure(mock_db):

    with patch(
        "app.routers.payments.verify_payment_signature",
        return_value=True
    ), patch(
        "app.routers.payments.fetch_payment",
        side_effect=ConnectionError("Network failure")
    ):
        response = client.post(
            "/payments/verify-payment",
            json=PAYMENT_DATA
        )

    assert response.status_code == 502

    mock_db.commit.assert_not_called()


# Test 4: Database lookup failure
def test_database_lookup_failure(mock_db):

    mock_db.query.side_effect = SQLAlchemyError(
        "Database unavailable"
    )

    response = client.post(
        "/payments/verify-payment",
        json=PAYMENT_DATA
    )

    assert response.status_code == 503
    assert response.json()["detail"] == (
        "Database temporarily unavailable"
    )

    mock_db.rollback.assert_called_once()
    mock_db.commit.assert_not_called()


# Test 5: Database commit failure
def test_database_commit_failure(mock_db):

    mock_db.commit.side_effect = SQLAlchemyError(
        "Commit failed"
    )

    with patch(
        "app.routers.payments.verify_payment_signature",
        return_value=True
    ), patch(
        "app.routers.payments.fetch_payment",
        return_value={}
    ), patch(
        "app.routers.payments.validate_payment",
        return_value=True
    ):
        response = client.post(
            "/payments/verify-payment",
            json=PAYMENT_DATA
        )

    assert response.status_code == 500
    assert response.json()["detail"] == (
        "Failed to update payment status"
    )

    mock_db.commit.assert_called_once()
    mock_db.rollback.assert_called_once()