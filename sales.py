"""Sales Processing module for ShopSmart.

Products come from the inventory module as a list of dictionaries:
    {"product_id": "P001", "name": "Rice 5kg", "category": "Grocery",
     "price": 450.0, "quantity": 20}
"""

import json

SALES_FILE = "transactions.json"
TAX_RATE = 0.18          # example rate: 18% on the discounted amount

# (minimum subtotal, discount rate), highest slab first
DISCOUNT_SLABS = [(5000, 0.10), (2000, 0.05)]


class SalesError(Exception):
    """Raised when a sale cannot be completed."""


# ---------------- Product checks ----------------

def find_product(products, product_id):
    """Return the product dictionary with this ID (case does not matter)."""
    wanted = str(product_id).strip().upper()
    matches = [p for p in products
               if str(p.get("product_id", "")).strip().upper() == wanted]
    if not matches:
        raise SalesError("Product not found: " + wanted)
    return matches[0]


def check_stock(product, requested):
    """Make sure the requested quantity can be sold."""
    if type(requested) is not int or requested <= 0:
        raise SalesError("Quantity must be a whole number above 0.")

    price = product.get("price")
    stock = product.get("quantity")
    if type(price) not in (int, float) or price < 0:
        raise SalesError("Invalid price in inventory data.")
    if type(stock) is not int or stock < 0:
        raise SalesError("Invalid stock in inventory data.")

    if requested > stock:
        raise SalesError("Insufficient stock for {}. Available: {}".format(
            product.get("name"), stock))


# ---------------- Calculations ----------------

def get_discount_rate(subtotal):
    """Return the discount rate that applies to this subtotal."""
    for minimum, rate in DISCOUNT_SLABS:
        if subtotal >= minimum:
            return rate
    return 0.0


def calculate_bill(items, tax_rate=TAX_RATE):
    """Calculate subtotal, discount, tax and final total."""
    subtotal = round(sum(item["line_total"] for item in items), 2)
    discount = round(subtotal * get_discount_rate(subtotal), 2)
    tax = round((subtotal - discount) * tax_rate, 2)
    total = round(subtotal - discount + tax, 2)
    return {"subtotal": subtotal, "discount": discount,
            "tax": tax, "total": total}


# ---------------- File handling ----------------

def load_transactions(filename=SALES_FILE):
    """Return saved transactions. A missing file means no sales yet."""
    try:
        with open(filename, "r", encoding="utf-8") as file:
            data = json.load(file)
    except FileNotFoundError:
        return []
    except (OSError, ValueError):
        # Do not overwrite a damaged file: old sales would be lost
        raise SalesError("Cannot read " + filename + ". Check the file.")

    if not isinstance(data, list):
        raise SalesError(filename + " does not contain a list of sales.")
    return data


def generate_bill_number(transactions):
    """Return the next bill number, e.g. BILL0001, BILL0002."""
    try:
        numbers = [int(t["bill_number"][4:]) for t in transactions]
    except (KeyError, TypeError, ValueError):
        raise SalesError("A saved transaction has an invalid bill number.")
    return "BILL{:04d}".format(max(numbers, default=0) + 1)


def save_transactions(transactions, filename=SALES_FILE):
    """Write all transactions to the JSON file."""
    text = json.dumps(transactions, indent=4)   # convert before opening
    try:
        with open(filename, "w", encoding="utf-8") as file:
            file.write(text)
    except OSError:
        raise SalesError("Could not save the sale. Stock was not changed.")


# ---------------- Billing ----------------

def process_sale(products, customer, cart, filename=SALES_FILE):
    """Bill a cart such as {"P001": 2, "P002": 1}.

    Order of work: check everything, save the sale, then reduce stock.
    If any step raises an error, stock is left unchanged.
    """
    if not cart:
        raise SalesError("The cart is empty.")

    # Step 1: combine IDs that differ only in case, e.g. p001 and P001
    combined = {}
    for product_id, quantity in cart.items():
        if type(quantity) is not int or quantity <= 0:
            raise SalesError("Quantity must be a whole number above 0.")
        key = str(product_id).strip().upper()
        combined[key] = combined.get(key, 0) + quantity

    # Step 2: verify every product before changing anything
    items = []
    updates = []                      # (product, quantity) pairs
    for product_id, quantity in combined.items():
        product = find_product(products, product_id)
        check_stock(product, quantity)
        items.append({
            "product_id": product["product_id"],
            "name": product["name"],
            "category": product["category"],
            "price": product["price"],
            "quantity": quantity,
            "line_total": round(product["price"] * quantity, 2)
        })
        updates.append((product, quantity))

    # Step 3: create and save the transaction
    transactions = load_transactions(filename)
    sale = {
        "bill_number": generate_bill_number(transactions),
        "customer": customer,
        "items": items
    }
    sale.update(calculate_bill(items))
    transactions.append(sale)
    save_transactions(transactions, filename)

    # Step 4: the sale is saved, so it is now safe to reduce stock
    for product, quantity in updates:
        product["quantity"] -= quantity

    return sale


# ---------------- Input and output ----------------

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

    return {"name": name, "phone": phone}


def show_products(products):
    """Print the available products."""
    print("\n{:<8}{:<20}{:>10}{:>8}".format("ID", "Name", "Price", "Stock"))
    for p in products:
        try:
            print("{:<8}{:<20}{:>10.2f}{:>8}".format(
                p["product_id"], p["name"][:19], p["price"], p["quantity"]))
        except (KeyError, TypeError, ValueError):
            print("(skipped a product with invalid data)")


def build_cart(products):
    """Let the user add several products. Return None if cancelled."""
    cart = {}
    show_products(products)
    print("\nType a product ID, DONE to finish, or CANCEL to stop.")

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
            product = find_product(products, product_id)
            quantity = int(input("Quantity: "))
            if quantity <= 0:
                raise SalesError("Quantity must be a whole number above 0.")
            # Include what is already in the cart when checking stock
            new_quantity = cart.get(product_id, 0) + quantity
            check_stock(product, new_quantity)
            cart[product_id] = new_quantity
            print("Added. {} in cart: {}".format(
                product.get("name"), new_quantity))
        except ValueError:
            print("Quantity must be a whole number.")
        except SalesError as error:
            print(error)


def display_receipt(sale):
    """Print a readable receipt."""
    print("\n" + "=" * 52)
    print("SHOPSMART RETAIL STORE".center(52))
    print("=" * 52)
    print("Bill No : " + sale["bill_number"])
    print("Customer: " + sale["customer"]["name"])
    print("Phone   : " + sale["customer"]["phone"])
    print("-" * 52)
    print("{:<22}{:>6}{:>11}{:>13}".format("Item", "Qty", "Price", "Amount"))
    for item in sale["items"]:
        print("{:<22}{:>6}{:>11.2f}{:>13.2f}".format(
            item["name"][:21], item["quantity"],
            item["price"], item["line_total"]))
    print("-" * 52)
    for label, key in [("Subtotal", "subtotal"), ("Discount", "discount"),
                       ("Tax", "tax"), ("TOTAL (Rs.)", "total")]:
        print("{:<39}{:>13.2f}".format(label, sale[key]))
    print("=" * 52)
    print("Thank you for shopping with us!".center(52))


def run_sales(products, filename=SALES_FILE):
    """Run one complete purchase. Return the sale, or None if it failed."""
    if not products:
        print("No products are available.")
        return None

    try:
        print("\n--- New Sale ---")
        customer = get_customer_details()
        cart = build_cart(products)
        if cart is None:
            print("Sale cancelled. Stock was not changed.")
            return None

        if input("Confirm purchase? (y/n): ").strip().lower() != "y":
            print("Sale cancelled. Stock was not changed.")
            return None

        sale = process_sale(products, customer, cart, filename)
    except SalesError as error:
        print("Sale failed:", error)
        return None
    except (KeyboardInterrupt, EOFError):
        print("\nSale cancelled.")
        return None

    display_receipt(sale)
    return sale


# Runs only with "python sales.py", not when this file is imported
if __name__ == "__main__":
    sample_products = [
        {"product_id": "P001", "name": "Rice 5kg", "category": "Grocery",
         "price": 450.0, "quantity": 20},
        {"product_id": "P002", "name": "Cooking Oil 1L",
         "category": "Grocery", "price": 160.0, "quantity": 15},
        {"product_id": "P003", "name": "Mixer Grinder",
         "category": "Appliances", "price": 2499.0, "quantity": 5}
    ]
    run_sales(sample_products)