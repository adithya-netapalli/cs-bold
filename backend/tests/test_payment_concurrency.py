from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app
from app.database import SessionLocal
from app.models import Order


def test_concurrent_payment_verification():

    order_id = f"order_test_{uuid4().hex[:12]}"
    payment_id = f"pay_test_{uuid4().hex[:12]}"

    # Create an isolated test order
    with SessionLocal() as db:
        order = Order(
            razorpay_order_id=order_id,
            amount=900,
            currency="INR",
            status="created"
        )

        db.add(order)
        db.commit()

    payment_data = {
        "razorpay_order_id": order_id,
        "razorpay_payment_id": payment_id,
        "razorpay_signature": "test_signature"
    }

    barrier = Barrier(2)

    def mock_fetch_payment(_payment_id):
        barrier.wait(timeout=10)

        return {
            "id": payment_id,
            "order_id": order_id,
            "amount": 900,
            "currency": "INR",
            "status": "captured"
        }

    def verify():
        with TestClient(app) as client:
            return client.post(
                "/payments/verify-payment",
                json=payment_data
            )

    try:
        with patch(
            "app.routers.payments.verify_payment_signature",
            return_value=True
        ), patch(
            "app.routers.payments.fetch_payment",
            side_effect=mock_fetch_payment
        ):
            with ThreadPoolExecutor(max_workers=2) as executor:
                first = executor.submit(verify)
                second = executor.submit(verify)

                responses = [
                    first.result(timeout=30),
                    second.result(timeout=30)
                ]

        assert all(
            response.status_code == 200
            for response in responses
        )

        messages = [
            response.json()["message"]
            for response in responses
        ]

        assert messages.count(
            "Payment verified successfully"
        ) == 1

        assert messages.count(
            "Payment already verified"
        ) == 1

        with SessionLocal() as db:
            order = db.query(Order).filter(
                Order.razorpay_order_id == order_id
            ).one()

            assert order.status == "paid"
            assert order.razorpay_payment_id == payment_id
            assert order.paid_at is not None

    finally:
        # Remove only the isolated test order
        with SessionLocal() as db:
            db.query(Order).filter(
                Order.razorpay_order_id == order_id
            ).delete()

            db.commit()