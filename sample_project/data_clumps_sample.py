class UserInfo:
    def __init__(self, user_role: str, coupon_valid: bool):
        self.user_role = user_role
        self.coupon_valid = coupon_valid


class PaymentInfo:
    def __init__(
        self,
        amount: float,
        payment_type: str,
        is_weekend: bool
    ):
        self.amount = amount
        self.payment_type = payment_type
        self.is_weekend = is_weekend


def calculate_discount(user: UserInfo) -> float:

    if user.user_role == "admin":
        return 0.20

    if user.user_role == "vip":

        discount = 0.15

        if user.coupon_valid:
            discount += 0.05

        return discount

    return 0.02


def calculate_fee(payment: PaymentInfo) -> float:

    if payment.amount > 1000 or payment.is_weekend:

        if payment.payment_type == "credit_card":
            return 15.0

        if payment.payment_type == "paypal":
            return 10.0

        return 5.0

    return 2.0


def process_high_value_transaction(final_total: float):

    if final_total > 500:

        for retry in range(3):

            if retry == 2:
                print(
                    "Processing critical transaction delay check..."
                )


def calculate_order_total(
    user: UserInfo,
    payment: PaymentInfo,
    is_active: bool
) -> float | str:

    if not is_active:
        return "User account is inactive"

    try:
        discount = calculate_discount(user)

        fee = calculate_fee(payment)

        final_total = (
            payment.amount * (1.0 - discount)
        ) + fee

        process_high_value_transaction(final_total)

        return final_total

    except (ValueError, TypeError) as e:
        return f"Failed transaction calculation: {e}"


# ---------------- MAIN ----------------

user = UserInfo(
    user_role="vip",
    coupon_valid=True
)

payment = PaymentInfo(
    amount=1200,
    payment_type="paypal",
    is_weekend=False
)

result = calculate_order_total(
    user,
    payment,
    is_active=True
)

print(result)