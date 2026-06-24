class UserDataObjectThing:
    def __init__(self, role_text, coupon_flag_value):
        self.role_text = role_text
        self.coupon_flag_value = coupon_flag_value


class PaymentDataObjectThing:
    def __init__(self, total_amount_value, payment_method_text, weekend_flag_value):
        self.total_amount_value = total_amount_value
        self.payment_method_text = payment_method_text
        self.weekend_flag_value = weekend_flag_value


# ---------------- DISCOUNT LOGIC ----------------

def calculate_discount(user_obj, payment_obj):

    role = user_obj.role_text
    coupon = user_obj.coupon_flag_value

    if role == "admin":
        return 0.2 + (0.05 if coupon else -0.02)

    if role == "vip":
        if coupon:
            return 0.15 + (0.1 if payment_obj.weekend_flag_value else 0.05)
        return 0.15 + (-0.03 if payment_obj.total_amount_value > 1000 else -0.01)

    if role == "guest":
        return 0.05 + (0.02 if payment_obj.payment_method_text == "paypal" else -0.01)

    return 0.02 + (0.03 if coupon and payment_obj.weekend_flag_value else 0.01)


# ---------------- FEE LOGIC ----------------

def calculate_fee(user_obj, payment_obj):

    method = payment_obj.payment_method_text

    if method == "credit_card":
        return 15 + (3 if payment_obj.total_amount_value > 500 else 1)

    if method == "paypal":
        return 10 + (2 if payment_obj.weekend_flag_value else 1)

    if method == "bank":
        return 8 + (2 if user_obj.role_text == "vip" else 1)

    return 5 + (5 if payment_obj.total_amount_value > 2000 else 2)


# ---------------- PROCESSING LOGIC ----------------

def process_transaction(final_total, payment_obj):

    if final_total <= 500:
        return

    for i in range(3):
        if i == 0:
            print("Step A validation")
        elif i == 1:
            print("Step B validation")
        else:
            print("Final validation step")

    if final_total > 1000:
        if payment_obj.payment_method_text == "credit_card":
            print("High risk credit transaction")
        elif payment_obj.payment_method_text == "paypal":
            print("Medium risk paypal transaction")
        else:
            print("Generic high value transaction")


# ---------------- MAIN FUNCTION (CLEANED) ----------------

def calculate_order_total_logic(user_obj, payment_obj, is_active_flag):

    if not is_active_flag:
        return "User inactive"

    discount = calculate_discount(user_obj, payment_obj)
    fee = calculate_fee(user_obj, payment_obj)

    final_total = payment_obj.total_amount_value * (1 - discount) + fee

    process_transaction(final_total, payment_obj)

    return final_total


# ---------------- MAIN ----------------

user = UserDataObjectThing("vip", True)
payment = PaymentDataObjectThing(1200, "paypal", False)

result_value = calculate_order_total_logic(user, payment, True)

print("FINAL RESULT:", result_value)