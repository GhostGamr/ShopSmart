"""ShopSmart - Sales Analytics module (Participant C).

This module only CALCULATES and DISPLAYS. It does not read or write files:
data_manager.py loads the data and passes the lists to these functions.

Revenue rules
-------------
* Total revenue  = sum of the final "total" of every valid bill.
* Product revenue: each bill's final total is shared among its items in
  proportion to (price x quantity). Discount and tax are therefore spread
  fairly, and product (and category) revenues add up to the total revenue.
"""

RUPEE = "\u20b9"  # the Indian Rupee symbol
LOW_STOCK_LIMIT = 10


class InvalidRecordError(ValueError):
    """Raised when a sales or inventory record has missing or bad data."""


# ------------------------------------------------------------------
# Validation
# ------------------------------------------------------------------

def get_text(record, key):
    """Return a non-empty text value from a dictionary."""
    value = str(record.get(key) or "").strip()
    if not value:
        raise InvalidRecordError(f"'{key}' is missing")
    return value


def get_number(record, key):
    """Return a value as a number that is zero or more."""
    try:
        number = float(record[key])
    except (KeyError, TypeError, ValueError):
        raise InvalidRecordError(f"'{key}' is missing or not a number")
    # This comparison also rejects "nan" and "inf"
    if not 0 <= number < float("inf"):
        raise InvalidRecordError(f"'{key}' must be zero or more")
    return number


def get_whole_number(record, key):
    """Return a value as a whole number that is zero or more."""
    number = get_number(record, key)
    if number != int(number):
        raise InvalidRecordError(f"'{key}' must be a whole number")
    return int(number)


def check_bill(bill):
    """Validate one bill and work out the revenue of each of its items."""
    if not isinstance(bill, dict):
        raise InvalidRecordError("bill is not a dictionary")

    bill_number = get_text(bill, "bill_number")
    total = get_number(bill, "total")
    raw_items = bill.get("items")
    if not isinstance(raw_items, list) or not raw_items:
        raise InvalidRecordError("bill has no items")

    items = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            raise InvalidRecordError("item is not a dictionary")
        item = {
            "product_id": get_text(raw, "product_id").upper(),
            "name": get_text(raw, "name"),
            "category": get_text(raw, "category"),
            "quantity": get_whole_number(raw, "quantity"),
            "price": get_number(raw, "price"),
        }
        if item["quantity"] == 0 or item["price"] == 0:
            raise InvalidRecordError("quantity and price must be above zero")
        items.append(item)

    # Share the final bill total among the items (never divides by zero,
    # because every price and quantity is above zero)
    gross = sum(item["price"] * item["quantity"] for item in items)
    for item in items:
        item["revenue"] = total * (item["price"] * item["quantity"]) / gross

    return {"bill_number": bill_number, "total": total, "items": items}


def clean_sales(sales):
    """Return (valid_bills, error_messages)."""
    if sales is None:
        return [], []
    if not isinstance(sales, list):
        return [], ["Sales data must be a list of bills."]

    valid_bills, errors = [], []
    seen_numbers = set()  # a set catches repeated bill numbers
    for position, bill in enumerate(sales, start=1):
        try:
            checked = check_bill(bill)
            if checked["bill_number"] in seen_numbers:
                raise InvalidRecordError("duplicate bill number")
        except InvalidRecordError as error:
            errors.append(f"Sales record {position} skipped: {error}.")
        else:
            seen_numbers.add(checked["bill_number"])
            valid_bills.append(checked)
    return valid_bills, errors


def clean_products(products):
    """Return (valid_products, error_messages)."""
    if products is None:
        return [], []
    if not isinstance(products, list):
        return [], ["Inventory data must be a list of products."]

    valid_products, errors = [], []
    for position, product in enumerate(products, start=1):
        try:
            if not isinstance(product, dict):
                raise InvalidRecordError("product is not a dictionary")
            valid_products.append({
                "product_id": get_text(product, "product_id").upper(),
                "name": get_text(product, "name"),
                "category": get_text(product, "category"),
                "quantity": get_whole_number(product, "quantity"),
            })
        except InvalidRecordError as error:
            errors.append(f"Product record {position} skipped: {error}.")
    return valid_products, errors


# ------------------------------------------------------------------
# Calculations (these return data and print nothing)
# ------------------------------------------------------------------

def generate_items(sales):
    """Generator: give the items of all valid bills, one at a time."""
    valid_bills, _ = clean_sales(sales)
    for bill in valid_bills:
        for item in bill["items"]:
            yield item


def get_product_summary(sales):
    """Return {product_id: {"name", "quantity", "revenue"}}."""
    summary = {}
    for item in generate_items(sales):
        product_id = item["product_id"]
        if product_id not in summary:
            summary[product_id] = {"name": item["name"],
                                   "quantity": 0, "revenue": 0.0}
        summary[product_id]["quantity"] += item["quantity"]
        summary[product_id]["revenue"] += item["revenue"]
    return summary


def get_top_products(sales, limit=3):
    """Return a list of tuples: (product_id, name, quantity_sold)."""
    rows = [(product_id, data["name"], data["quantity"])
            for product_id, data in get_product_summary(sales).items()]
    # Highest quantity first; equal quantities are ordered by product ID
    return sorted(rows, key=lambda row: (-row[2], row[0]))[:limit]


def calculate_total_revenue(sales):
    """Return the sum of all final bill amounts."""
    valid_bills, _ = clean_sales(sales)
    return sum(map(lambda bill: bill["total"], valid_bills))


def get_highest_revenue_product(sales):
    """Return (product_id, name, revenue), or None if nothing was sold."""
    summary = get_product_summary(sales)
    if not summary:
        return None
    # sorted() makes the lowest product ID win if two revenues are equal
    best_id = max(sorted(summary), key=lambda pid: summary[pid]["revenue"])
    return best_id, summary[best_id]["name"], summary[best_id]["revenue"]


def calculate_average_bill(sales):
    """Return total revenue / number of bills (0.0 if there are none)."""
    valid_bills, _ = clean_sales(sales)
    if not valid_bills:
        return 0.0
    return calculate_total_revenue(sales) / len(valid_bills)


def get_category_sales(sales):
    """Return {category: revenue}, highest revenue first."""
    totals = {}
    for item in generate_items(sales):
        category = item["category"]  # category at the time of sale
        totals[category] = totals.get(category, 0.0) + item["revenue"]
    return dict(sorted(totals.items(), key=lambda pair: pair[1],
                       reverse=True))


def get_low_stock_products(products, threshold=LOW_STOCK_LIMIT):
    """Return the products whose quantity is below the threshold."""
    valid_products, _ = clean_products(products)
    low = filter(lambda p: p["quantity"] < threshold, valid_products)
    return sorted(low, key=lambda p: p["quantity"])


# ------------------------------------------------------------------
# Optional charts (the module works without Matplotlib)
# ------------------------------------------------------------------

def show_bar_chart(labels, values, title, y_label):
    """Draw a bar chart if Matplotlib is installed."""
    if not labels:
        print("Nothing to plot.")
        return
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("Matplotlib is not installed, so the chart is skipped.")
        return
    plt.figure(figsize=(8, 5))
    plt.bar(labels, values)
    plt.title(title)
    plt.ylabel(y_label)
    plt.tight_layout()
    plt.show()


def plot_top_products(sales):
    rows = get_top_products(sales)
    show_bar_chart([row[1] for row in rows], [row[2] for row in rows],
                   "Top 3 Best-Selling Products", "Quantity sold")


def plot_category_sales(sales):
    totals = get_category_sales(sales)
    show_bar_chart(list(totals.keys()), list(totals.values()),
                   "Category-Wise Sales", f"Revenue ({RUPEE})")


# ------------------------------------------------------------------
# Display functions
# ------------------------------------------------------------------

def money(amount):
    """Format a number as rupees with commas and two decimal places."""
    return f"{RUPEE}{amount:,.2f}"


def section(title):
    """Decorator factory: print a heading before a report."""
    def decorator(function):
        def wrapper(*args):  # closure: remembers title and function
            print(f"\n--- {title} ---")
            function(*args)
        return wrapper
    return decorator


def print_table(headings, widths, *rows):
    """Print aligned columns. *rows accepts any number of rows."""
    def format_row(row):
        return "".join(f"{str(value):<{width}}"
                       for value, width in zip(row, widths))

    print(format_row(headings))
    print("-" * sum(widths))
    for row in rows:
        print(format_row(row))


@section("Top 3 Best-Selling Products")
def show_top_products(sales):
    rows = get_top_products(sales)
    if not rows:
        print("No valid sales records available.")
        return
    print_table(("Product ID", "Product Name", "Qty Sold"), (12, 22, 8), *rows)
    if len(rows) < 3:
        print(f"Only {len(rows)} product(s) sold so far.")


@section("Total Sales Revenue")
def show_total_revenue(sales):
    valid_bills, _ = clean_sales(sales)
    if not valid_bills:
        print("No valid sales records available.")
        return
    print(f"Total Sales Revenue: {money(calculate_total_revenue(sales))}")


@section("Highest Revenue Product")
def show_highest_revenue_product(sales):
    best = get_highest_revenue_product(sales)
    if best is None:
        print("No valid sales records available.")
        return
    product_id, name, revenue = best  # tuple unpacking
    print(f"Product ID   : {product_id}")
    print(f"Product Name : {name}")
    print(f"Revenue      : {money(revenue)}")


@section("Average Bill Amount")
def show_average_bill(sales):
    valid_bills, _ = clean_sales(sales)
    if not valid_bills:
        print("No bills yet, so there is no average to calculate.")
        return
    print(f"Number of Bills     : {len(valid_bills)}")
    print(f"Average Bill Amount : {money(calculate_average_bill(sales))}")


@section("Category-Wise Sales")
def show_category_sales(sales):
    totals = get_category_sales(sales)
    if not totals:
        print("No valid sales records available.")
        return
    rows = [(category, money(amount)) for category, amount in totals.items()]
    print_table(("Category", "Revenue"), (20, 14), *rows)


@section("Low Stock Products (below 10)")
def show_low_stock(products):
    valid_products, _ = clean_products(products)
    if not valid_products:
        print("No valid inventory data available.")
        return
    low = get_low_stock_products(products)
    if not low:
        print("No products have low stock.")
        return
    rows = [(p["product_id"], p["name"], p["category"], p["quantity"])
            for p in low]
    print_table(("Product ID", "Name", "Category", "Qty"),
                (12, 22, 16, 5), *rows)


def display_summary(sales, products):
    """Show every report one after another."""
    show_total_revenue(sales)
    show_average_bill(sales)
    show_top_products(sales)
    show_highest_revenue_product(sales)
    show_category_sales(sales)
    show_low_stock(products)


def show_data_warnings(sales, products):
    """Tell the user about any records that were skipped."""
    _, sales_errors = clean_sales(sales)
    _, product_errors = clean_products(products)
    for message in sales_errors + product_errors:
        print("Warning:", message)


def ask_for_chart(plot_function, sales):
    """Call-back: run plot_function only if the user says yes."""
    if not get_top_products(sales):
        return
    if input("\nShow as a bar chart? (y/n): ").strip().lower() == "y":
        plot_function(sales)


def display_analytics_menu(sales, products):
    """Run the analytics menu until the user chooses Exit."""
    show_data_warnings(sales, products)
    while True:
        print("\n" + "=" * 40)
        print("       SHOPSMART SALES ANALYTICS")
        print("=" * 40)
        print("1. Top 3 Best-Selling Products")
        print("2. Total Sales Revenue")
        print("3. Highest Revenue Product")
        print("4. Average Bill Amount")
        print("5. Category-Wise Sales")
        print("6. Low Stock Products")
        print("7. Display Analytics Summary")
        print("8. Exit Analytics")
        print("=" * 40)

        try:
            choice = input("Enter your choice: ").strip()
            if choice == "1":
                show_top_products(sales)
                ask_for_chart(plot_top_products, sales)
            elif choice == "2":
                show_total_revenue(sales)
            elif choice == "3":
                show_highest_revenue_product(sales)
            elif choice == "4":
                show_average_bill(sales)
            elif choice == "5":
                show_category_sales(sales)
                ask_for_chart(plot_category_sales, sales)
            elif choice == "6":
                show_low_stock(products)
            elif choice == "7":
                display_summary(sales, products)
            elif choice == "8":
                print("Exiting analytics.")
                break
            else:
                print("Invalid choice. Please enter a number from 1 to 8.")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting analytics.")
            break


# ------------------------------------------------------------------
# Standalone demonstration (runs only with: python analytics.py)
# ------------------------------------------------------------------

def get_sample_data():
    """Return (sales, products) used to demonstrate the module."""
    def product(product_id, name, category, price, quantity):
        return {"product_id": product_id, "name": name,
                "category": category, "price": price, "quantity": quantity}

    products = [
        product("P101", "Milk", "Dairy", 50.0, 25),
        product("P102", "Bread", "Bakery", 40.0, 7),
        product("P103", "Rice 5kg", "Grocery", 400.0, 12),
        product("P104", "Eggs (12 pack)", "Dairy", 84.0, 4),
        product("P105", "Bath Soap", "Personal Care", 35.0, 30),
        product("P106", "Biscuits", "Snacks", 30.0, 9),
    ]

    def bill(number, customer, discount, tax, *wanted):
        """Build one bill from (product_id, quantity) pairs."""
        lookup = {p["product_id"]: p for p in products}
        items = [{"product_id": pid, "name": lookup[pid]["name"],
                  "category": lookup[pid]["category"], "quantity": qty,
                  "price": lookup[pid]["price"]} for pid, qty in wanted]
        subtotal = sum(i["price"] * i["quantity"] for i in items)
        return {"bill_number": number, "date": "2026-12-23",
                "customer_name": customer, "items": items,
                "subtotal": subtotal, "discount": discount, "tax": tax,
                "total": round(subtotal - discount + tax, 2)}

    sales = [
        bill("B001", "Ravi", 0.0, 7.0, ("P101", 2), ("P102", 1)),
        bill("B002", "Anita", 50.0, 25.0, ("P103", 1), ("P101", 3)),
        bill("B003", "Kiran", 0.0, 12.5, ("P106", 6), ("P105", 2)),
        bill("B004", "Meera", 96.0, 43.2, ("P103", 2), ("P102", 4)),
        bill("B005", "Arjun", 0.0, 17.2, ("P101", 4), ("P104", 1),
             ("P106", 2)),
    ]
    return sales, products


if __name__ == "__main__":
    sample_sales, sample_products = get_sample_data()
    display_analytics_menu(sample_sales, sample_products)
