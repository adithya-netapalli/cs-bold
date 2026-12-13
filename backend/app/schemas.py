from pydantic import BaseModel
class OrderResponse(BaseModel):
    razorpay_order_id: str
    amount: int
    currency: str

class PaymentVerifyRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str

class PaymentVerifyResponse(BaseModel):
    success: bool
    message: str
