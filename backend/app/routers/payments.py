import razorpay
from datetime import datetime, timezone
from fastapi import HTTPException, APIRouter, Depends
from requests.exceptions import RequestException
from sqlalchemy.exc import SQLAlchemyError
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

    try:
        existing_order = db.query(Order).filter(
            Order.razorpay_order_id == payment.razorpay_order_id
        ).first()

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=503,
            detail="Database temporarily unavailable"
        )

    if existing_order is None:
        raise HTTPException(
            status_code=404,
            detail="Order not found"
        )
    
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

    try:
        payment_details = fetch_payment(
            payment.razorpay_payment_id
        )

    except razorpay.errors.BadRequestError:
        raise HTTPException(
            status_code=400,
            detail="Unable to retrieve payment details"
        )

    except (
        razorpay.errors.ServerError,
        razorpay.errors.GatewayError,
        RequestException
    ):
        raise HTTPException(
            status_code=502,
            detail="Payment service temporarily unavailable"
        )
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

    try:
        existing_order = db.query(Order).filter(
            Order.razorpay_order_id == payment.razorpay_order_id
        ).populate_existing().with_for_update().first()

        if existing_order is None:
            raise HTTPException(
                status_code=404,
                detail="Order not found"
            )

        if existing_order.status == "paid":
            if existing_order.razorpay_payment_id == payment.razorpay_payment_id:
                db.rollback()

                return PaymentVerifyResponse(
                    success=True,
                    message="Payment already verified"
                )

            raise HTTPException(
                status_code=409,
                detail="Order already paid with a different payment"
            )

        existing_order.razorpay_payment_id = payment.razorpay_payment_id
        existing_order.status = "paid"
        existing_order.paid_at = datetime.now(timezone.utc)

        db.commit()

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Failed to update payment status"
        )
    # Step 8: Return successful response
    return PaymentVerifyResponse(
        success=True,
        message="Payment verified successfully"
    )
