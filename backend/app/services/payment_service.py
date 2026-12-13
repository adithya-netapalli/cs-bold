import razorpay
from app.config import settings

razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)
def create_order():
    order_data = {
        "amount": 900,
        "currency": "INR"
    }

    return razorpay_client.order.create(data=order_data)

def verify_payment_signature(
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str
) -> bool:

    payment_data = {
        "razorpay_order_id": razorpay_order_id,
        "razorpay_payment_id": razorpay_payment_id,
        "razorpay_signature": razorpay_signature
    }

    try:
        razorpay_client.utility.verify_payment_signature(payment_data)
        return True

    except razorpay.errors.SignatureVerificationError:
        return False
def fetch_payment(razorpay_payment_id:str)->dict:
    return razorpay_client.payment.fetch(razorpay_payment_id)

def validate_payment(
    payment_data: dict,
    razorpay_order_id: str,
    razorpay_payment_id: str
) -> bool:
    return (
        payment_data.get("id") == razorpay_payment_id
        and payment_data.get("order_id") == razorpay_order_id
        and payment_data.get("amount") == 900
        and payment_data.get("currency") == "INR"
        and payment_data.get("status") == "captured"
    )

