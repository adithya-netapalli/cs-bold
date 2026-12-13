
from datetime import datetime, timezone

from fastapi import HTTPException, APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Order
from app.schemas import (
    OrderResponse,
    PaymentVerifyRequest,
    PaymentVerifyResponse
)
from app.services.payment_service import (
    create_order,
    verify_payment_signature,
    fetch_payment,
    validate_payment
)

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/create-order", response_model=OrderResponse)
def create_payment_order(db: Session = Depends(get_db)):
    try:
        razorpay_order = create_order()

        new_order = Order(
            razorpay_order_id=razorpay_order["id"],
            amount=razorpay_order["amount"],
            currency=razorpay_order["currency"],
            status="created"
        )

        db.add(new_order)
        db.commit()
        db.refresh(new_order)

        return OrderResponse(
            razorpay_order_id=new_order.razorpay_order_id,
            amount=new_order.amount,
            currency=new_order.currency
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create payment order"
        )


@router.post("/verify-payment", response_model=PaymentVerifyResponse)
def verify_payment(
    payment: PaymentVerifyRequest,
    db: Session = Depends(get_db)
):

    # Step 1: Find the existing order
    existing_order = db.query(Order).filter(
        Order.razorpay_order_id == payment.razorpay_order_id
    ).first()

    # Step 2: Check whether the order exists
    if existing_order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )

    # Step 3: Verify payment signature
    is_valid_signature = verify_payment_signature(
        existing_order.razorpay_order_id,
        payment.razorpay_payment_id,
        payment.razorpay_signature
    )

    if not is_valid_signature:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment signature"
        )

    # Step 4: Fetch actual payment details
    payment_details = fetch_payment(
        payment.razorpay_payment_id
    )

    # Step 5: Validate payment details
    is_valid_payment = validate_payment(
        payment_details,
        existing_order.razorpay_order_id,
        payment.razorpay_payment_id
    )

    if not is_valid_payment:
        raise HTTPException(
            status_code=400,
            detail="Invalid payment details"
        )

    # Step 6: Handle duplicate payment requests
    if existing_order.status == "paid":
        if existing_order.razorpay_payment_id == payment.razorpay_payment_id:
            return PaymentVerifyResponse(
                success=True,
                message="Payment already verified"
            )

        raise HTTPException(
            status_code=409,
            detail="Order already paid with a different payment"
        )

    # Step 7: Update PostgreSQL
    existing_order.razorpay_payment_id = payment.razorpay_payment_id
    existing_order.status = "paid"
    existing_order.paid_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(existing_order)

    # Step 8: Return successful response
    return PaymentVerifyResponse(
        success=True,
        message="Payment verified successfully"
    )
