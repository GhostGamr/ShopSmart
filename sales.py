"""ShopSmart - Sales Processing: billing and receipts.

The cart is a dictionary: {product_id: quantity}.
"""
from datetime import date

from datamanager import save_sales
from inventory import display

TAX_RATE = 0.18          # example rate: 18% on the discounted amount

# (minimum subtotal, discount rate), highest slab first
DISCOUNT_SLABS = [(5000, 0.10), (2000, 0.05)]


class SalesError(Exception):
    """Raised when a sale cannot be completed."""


def check_stock(inventory, product_id, quantity):
    """Return the Product if this quantity can be sold."""
    product = inventory.find_by_id(product_id)
    if product is None:
        raise SalesError("Product not found: " + product_id)
    if type(quantity) is not int or quantity <= 0:
        raise SalesError("Quantity must be a whole number above 0.")
    if quantity > product.quantity:
        raise SalesError("Insufficient stock for {}. Available: {}".format(
            product.name, product.quantity))
    return product


def get_discount_rate(subtotal):
    """Return the discount rate that applies to this subtotal."""
    for minimum, rate in DISCOUNT_SLABS:
        if subtotal >= minimum:
            return rate
    return 0.0


def calculate_bill(items, tax_rate=TAX_RATE):
    """Calculate subtotal, discount, tax and final total."""
    subtotal = round(sum(i["price"] * i["quantity"] for i in items), 2)
    discount = round(subtotal * get_discount_rate(subtotal), 2)
    tax = round((subtotal - discount) * tax_rate, 2)
    total = round(subtotal - discount + tax, 2)
    return {"subtotal": subtotal, "discount": discount,
            "tax": tax, "total": total}


def generate_bill_number(sales):
    """Return the next bill number, e.g. B001, B002."""
    numbers = [int(bill["bill_number"][1:]) for bill in sales]
    return "B{:03d}".format(max(numbers, default=0) + 1)


def process_sale(inventory, sales, customer_name, customer_phone, cart):
    """Check the cart, then save the bill and the new stock.

    If anything fails, stock and the sales list stay as they were.
    """
    if not cart:
        raise SalesError("The cart is empty.")

    # Combine IDs that differ only in case, e.g. p101 and P101
    combined = {}
    for product_id, quantity in cart.items():
        if type(quantity) is not int or quantity <= 0:
            raise SalesError("Quantity must be a whole number above 0.")
        key = product_id.strip().upper()
        combined[key] = combined.get(key, 0) + quantity

    # Check every product before changing anything
    items = []
    for product_id, quantity in combined.items():
        product = check_stock(inventory, product_id, quantity)
        items.append({"product_id": product.product_id,
                      "name": product.name,
                      "category": product.category,
                      "price": product.price,
                      "quantity": quantity})

    bill = {"bill_number": generate_bill_number(sales),
            "date": date.today().isoformat(),
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "items": items}
    bill.update(calculate_bill(items))

    try:
        save_sales(sales + [bill])
    except OSError as error:
        raise SalesError("Could not save the bill: " + str(error))

    for item in items:
        inventory.reduce_stock(item["product_id"], item["quantity"])
    try:
        inventory.save()
    except OSError as error:
        # Undo both changes so the two files still agree
        for item in items:
            product = inventory.find_by_id(item["product_id"])
            product.quantity += item["quantity"]
        save_sales(sales)
        raise SalesError("Could not save the stock: " + str(error))

    sales.append(bill)
    return bill


def get_customer_details():
    """Ask for the customer's name and 10-digit phone number."""
    while True:
        name = input("Customer name: ").strip()
        if name and all(ch.isalpha() or ch in " .'-" for ch in name):
            break
        print("Enter a valid name (letters and spaces).")

    while True:
        phone = input("Phone number (10 digits): ").strip()
        if len(phone) == 10 and phone.isdigit():
            break
        print("Phone number must be exactly 10 digits.")

    return name, phone


def build_cart(inventory):
    """Let the user add several products. Return None if cancelled."""
    cart = {}
    display(inventory.all_products())
    print("Type a product ID, DONE to finish, or CANCEL to stop.")

    while True:
        product_id = input("Product ID: ").strip().upper()
        if product_id == "CANCEL":
            return None
        if product_id == "DONE":
            if cart:
                return cart
            print("Add at least one product first.")
            continue

        try:
            quantity = int(input("Quantity: "))
            if quantity <= 0:
                raise SalesError("Quantity must be a whole number above 0.")
            # Include what is already in the cart when checking stock
            new_quantity = cart.get(product_id, 0) + quantity
            product = check_stock(inventory, product_id, new_quantity)
            cart[product_id] = new_quantity
            print("Added. {} in cart: {}".format(product.name, new_quantity))
        except ValueError:
            print("Quantity must be a whole number.")
        except SalesError as error:
            print(error)


def display_receipt(bill):
    """Print a readable receipt."""
    print("\n" + "=" * 52)
    print("SHOPSMART RETAIL STORE".center(52))
    print("=" * 52)
    print("Bill No : " + bill["bill_number"])
    print("Date    : " + bill["date"])
    print("Customer: " + bill["customer_name"])
    print("Phone   : " + bill["customer_phone"])
    print("-" * 52)
    print("{:<22}{:>6}{:>11}{:>13}".format("Item", "Qty", "Price", "Amount"))
    for item in bill["items"]:
        print("{:<22}{:>6}{:>11.2f}{:>13.2f}".format(
            item["name"][:21], item["quantity"],
            item["price"], item["price"] * item["quantity"]))
    print("-" * 52)
    for label, key in [("Subtotal", "subtotal"), ("Discount", "discount"),
                       ("Tax", "tax"), ("TOTAL (Rs.)", "total")]:
        print("{:<39}{:>13.2f}".format(label, bill[key]))
    print("=" * 52)
    print("Thank you for shopping with us!".center(52))


def run_sale(inventory, sales):
    """Run one purchase from start to receipt."""
    if not inventory.products:
        print("No products are available.")
        return

    try:
        print("\n--- New Sale ---")
        customer_name, customer_phone = get_customer_details()
        cart = build_cart(inventory)
        if (cart is None
                or input("Confirm purchase? (y/n): ").strip().lower() != "y"):
            print("Sale cancelled. Stock was not changed.")
            return
        bill = process_sale(inventory, sales, customer_name,
                            customer_phone, cart)
    except SalesError as error:
        print("Sale failed:", error)
    except (KeyboardInterrupt, EOFError):
        print("\nSale cancelled.")
    else:
        display_receipt(bill)
