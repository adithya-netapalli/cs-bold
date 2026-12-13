from fastapi import HTTPException, APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Order
from app.schemas import OrderResponse
from app.services.payment_service import create_order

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




