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
