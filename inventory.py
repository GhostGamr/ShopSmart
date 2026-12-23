"""ShopSmart - Product Inventory Management module.

Run directly:        python inventory.py
Use in other files:  from inventory import Inventory
"""
import csv  # part of Python itself, nothing to install

FILE_NAME = "inventory.csv"
LOW_STOCK_LIMIT = 10
FIELDS = ["product_id", "name", "category", "price", "quantity"]


# ---------- Validation helpers ----------
def check_text(value, label):
    """Return the text without extra spaces; it must not be empty."""
    value = str(value).strip()
    if value == "":
        raise ValueError(label + " cannot be empty.")
    return value


def check_price(value):
    """Price must be a number that is 0 or more."""
    try:
        price = float(value)
    except ValueError:
        raise ValueError("Price must be a number.")
    # This form also rejects 'nan' and 'inf', which float() accepts
    if not 0 <= price < float("inf"):
        raise ValueError("Price cannot be negative or infinite.")
    return price


def check_quantity(value):
    """Quantity must be a whole number that is 0 or more."""
    try:
        quantity = int(str(value).strip())
    except ValueError:
        raise ValueError("Quantity must be a whole number.")
    if quantity < 0:
        raise ValueError("Quantity cannot be negative.")
    return quantity


# ---------- Classes ----------
class Product:
    """One product in the store."""

    def __init__(self, product_id, name, category, price, quantity):
        self.product_id = check_text(product_id, "Product ID").upper()
        self.name = check_text(name, "Name")
        self.category = check_text(category, "Category").title()
        self.price = check_price(price)
        self.quantity = check_quantity(quantity)

    def to_dict(self):
        """Dictionary form, used when writing to CSV."""
        return {
            "product_id": self.product_id,
            "name": self.name,
            "category": self.category,
            "price": self.price,
            "quantity": self.quantity,
        }


class Inventory:
    """Holds all products in a dictionary: {product_id: Product}."""

    def __init__(self, file_name=FILE_NAME):
        self.file_name = file_name
        self.products = {}

    def add_product(self, product_id, name, category, price, quantity):
        product = Product(product_id, name, category, price, quantity)
        if product.product_id in self.products:
            raise ValueError("Product ID " + product.product_id + " already exists.")
        self.products[product.product_id] = product
        return product

    def all_products(self):
        """All products, sorted by ID."""
        return sorted(self.products.values(), key=lambda p: p.product_id)

    def find_by_id(self, product_id):
        """Return the Product, or None if the ID is not found."""
        return self.products.get(str(product_id).strip().upper())

    def find_by_name(self, text):
        """Partial, case-insensitive name search. Returns a list."""
        text = text.strip().lower()
        return list(filter(lambda p: text in p.name.lower(), self.all_products()))

    def update_product(self, product_id, price=None, quantity=None):
        """Change price and/or quantity. None means keep the old value."""
        product = self.find_by_id(product_id)
        if product is None:
            raise ValueError("Product not found.")
        # Check both values first, so a bad input changes nothing
        new_price = product.price if price is None else check_price(price)
        new_quantity = product.quantity if quantity is None else check_quantity(quantity)
        product.price = new_price
        product.quantity = new_quantity
        return product

    def reduce_stock(self, product_id, amount):
        """For the Sales module: remove sold items from stock."""
        product = self.find_by_id(product_id)
        if product is None:
            raise ValueError("Product not found.")
        amount = check_quantity(amount)
        if amount == 0 or amount > product.quantity:
            raise ValueError("Sale quantity must be 1 to " + str(product.quantity) + ".")
        product.quantity -= amount
        return product

    def low_stock(self, limit=LOW_STOCK_LIMIT):
        return [p for p in self.all_products() if p.quantity < limit]

    def by_category(self):
        """Return {category: [products]}."""
        groups = {}
        for product in self.all_products():
            if product.category not in groups:
                groups[product.category] = []
            groups[product.category].append(product)
        return groups

    def save(self):
        with open(self.file_name, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            writer.writeheader()
            for product in self.all_products():
                writer.writerow(product.to_dict())

    def load(self):
        """Read the CSV file. Returns False if there is no file yet.

        A bad row raises ValueError and the current inventory is kept.
        """
        loaded = Inventory(self.file_name)
        try:
            # utf-8-sig also handles files saved by Excel
            with open(self.file_name, "r", newline="", encoding="utf-8-sig") as file:
                reader = csv.DictReader(file)
                for row in reader:
                    try:
                        values = [row[field] for field in FIELDS]
                        if None in values:
                            raise ValueError("A value is missing.")
                        loaded.add_product(*values)
                    except (KeyError, ValueError) as error:
                        raise ValueError("Line " + str(reader.line_num) + ": " + str(error))
        except FileNotFoundError:
            return False
        self.products = loaded.products
        return True


# ---------- Menu and screen output ----------
def display(products):
    """Print a list of products as a table."""
    if not products:
        print("No products to show.")
        return
    line = "-" * 68
    print(line)
    print(f"{'ID':<8}{'Name':<22}{'Category':<18}{'Price':>12}{'Qty':>8}")
    print(line)
    for p in products:
        print(f"{p.product_id:<8}{p.name[:21]:<22}{p.category[:17]:<18}"
              f"{p.price:>12.2f}{p.quantity:>8}")
    print(line)


def ask(prompt, check):
    """Keep asking until the check function accepts the input."""
    while True:
        try:
            return check(input(prompt))
        except ValueError as error:
            print("Error:", error)


def add_menu(inventory):
    product_id = ask("Product ID: ", lambda v: check_text(v, "Product ID"))
    if inventory.find_by_id(product_id):
        print("Error: that Product ID already exists.")
        return
    name = ask("Name: ", lambda v: check_text(v, "Name"))
    category = ask("Category: ", lambda v: check_text(v, "Category"))
    price = ask("Price: ", check_price)
    quantity = ask("Quantity: ", check_quantity)
    inventory.add_product(product_id, name, category, price, quantity)
    inventory.save()
    print("Product added and saved.")


def search_menu(inventory):
    text = input("Enter product ID or name: ").strip()
    if text == "":
        print("Please type something to search for.")
        return
    product = inventory.find_by_id(text)
    display([product] if product else inventory.find_by_name(text))


def update_menu(inventory):
    product = inventory.find_by_id(input("Product ID to update: "))
    if product is None:
        print("Product not found.")
        return
    display([product])
    price = input("New price (Enter to keep): ").strip()
    quantity = input("New quantity (Enter to keep): ").strip()
    # An empty string becomes None, which means "no change"
    inventory.update_product(product.product_id, price=price or None,
                             quantity=quantity or None)
    inventory.save()
    print("Product updated and saved.")


def category_menu(inventory):
    groups = inventory.by_category()
    if not groups:
        print("No products to show.")
    for category in sorted(groups):
        print("\nCategory:", category)
        display(groups[category])


def main():
    inventory = Inventory()
    try:
        if inventory.load():
            print("Loaded", len(inventory.products), "products from", FILE_NAME)
        else:
            print("No saved file yet. Starting with an empty inventory.")
    except (ValueError, OSError) as error:
        # Stop here so that a later save cannot overwrite the file
        print("Could not load", FILE_NAME, "-", error)
        print("Fix the file and run the program again.")
        return

    while True:
        print("\n===== ShopSmart Inventory =====")
        print("1. Add product")
        print("2. Display all products")
        print("3. Search product")
        print("4. Update price / quantity")
        print("5. Low stock (below 10)")
        print("6. Category-wise display")
        print("7. Save inventory")
        print("8. Reload inventory")
        print("0. Exit")
        choice = input("Choice: ").strip()

        try:
            if choice == "1":
                add_menu(inventory)
            elif choice == "2":
                display(inventory.all_products())
            elif choice == "3":
                search_menu(inventory)
            elif choice == "4":
                update_menu(inventory)
            elif choice == "5":
                display(inventory.low_stock())
            elif choice == "6":
                category_menu(inventory)
            elif choice == "7":
                inventory.save()
                print("Saved to", inventory.file_name)
            elif choice == "8":
                if inventory.load():
                    print("Inventory reloaded.")
                else:
                    print("No saved file found.")
            elif choice == "0":
                inventory.save()
                print("Saved. Goodbye!")
                break
            else:
                print("Invalid choice. Enter a number from 0 to 8.")
        except ValueError as error:
            print("Error:", error)
        except OSError as error:
            print("File error:", error, "(is the CSV open in Excel?)")


# Runs the menu only when this file is run directly, not when imported
if __name__ == "__main__":
    main()