class Address:
    """
    Handles address-related behavior and data.
    """

    def __init__(
        self,
        street: str,
        city: str,
        state: str,
        zip_code: str,
        country: str
    ):
        self.street = street
        self.city = city
        self.state = state
        self.zip_code = zip_code
        self.country = country

    def generate_shipping_label(self, user_name: str):

        label_text = f"Ship To: {user_name}\n"
        label_text += f"Address: {self.street}\n"
        label_text += (
            f"Locality: "
            f"{self.city}, "
            f"{self.state} "
            f"{self.zip_code}\n"
        )
        label_text += f"Region: {self.country}\n"

        print(label_text)

        return label_text


class UserProfile:
    """
    A class containing user profile data.
    """

    def __init__(self, name: str, age: int):
        self.name = name
        self.age = age

    def print_shipping_label(self, address: Address):

        return address.generate_shipping_label(
            self.name
        )


# ---------------- MAIN ----------------

address = Address(
    "12 Main Street",
    "Lahore",
    "Punjab",
    "54000",
    "Pakistan"
)

user = UserProfile(
    "Ali",
    22
)

user.print_shipping_label(address)
