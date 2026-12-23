"""ShopSmart - Sales Analytics: calculates and displays only.

Takes the bills from datamanager.load_sales() (already validated) and
an Inventory object. Each bill's total is shared among its items in
proportion to price x quantity.
"""
from inventory import LOW_STOCK_LIMIT, display

RUPEE = "\u20b9"  # the Indian Rupee symbol


# ------------------------------------------------------------------
# Calculations (these return data and print nothing)
# ------------------------------------------------------------------

def generate_items(sales):
    """Generator: give every sold item with its share of the revenue."""
    for bill in sales:
        gross = sum(i["price"] * i["quantity"] for i in bill["items"])
        for item in bill["items"]:
            share = item["price"] * item["quantity"] / gross if gross else 0
            yield dict(item, revenue=bill["total"] * share)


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
    return sum(map(lambda bill: bill["total"], sales))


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
    if not sales:
        return 0.0
    return calculate_total_revenue(sales) / len(sales)


def get_category_sales(sales):
    """Return {category: revenue}, highest revenue first."""
    totals = {}
    for item in generate_items(sales):
        category = item["category"]  # category at the time of sale
        totals[category] = totals.get(category, 0.0) + item["revenue"]
    return dict(sorted(totals.items(), key=lambda pair: pair[1],
                       reverse=True))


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
        print("No sales records available.")
        return
    print_table(("Product ID", "Product Name", "Qty Sold"), (12, 22, 8), *rows)
    if len(rows) < 3:
        print(f"Only {len(rows)} product(s) sold so far.")


@section("Total Sales Revenue")
def show_total_revenue(sales):
    if not sales:
        print("No sales records available.")
        return
    print(f"Total Sales Revenue: {money(calculate_total_revenue(sales))}")


@section("Highest Revenue Product")
def show_highest_revenue_product(sales):
    best = get_highest_revenue_product(sales)
    if best is None:
        print("No sales records available.")
        return
    product_id, name, revenue = best  # tuple unpacking
    print(f"Product ID   : {product_id}")
    print(f"Product Name : {name}")
    print(f"Revenue      : {money(revenue)}")


@section("Average Bill Amount")
def show_average_bill(sales):
    if not sales:
        print("No bills yet, so there is no average to calculate.")
        return
    print(f"Number of Bills     : {len(sales)}")
    print(f"Average Bill Amount : {money(calculate_average_bill(sales))}")


@section("Category-Wise Sales")
def show_category_sales(sales):
    totals = get_category_sales(sales)
    if not totals:
        print("No sales records available.")
        return
    rows = [(category, money(amount)) for category, amount in totals.items()]
    print_table(("Category", "Revenue"), (20, 14), *rows)


@section(f"Low Stock Products (below {LOW_STOCK_LIMIT})")
def show_low_stock(inventory):
    display(inventory.low_stock())


def display_summary(sales, inventory):
    """Show every report one after another."""
    show_total_revenue(sales)
    show_average_bill(sales)
    show_top_products(sales)
    show_highest_revenue_product(sales)
    show_category_sales(sales)
    show_low_stock(inventory)


def ask_for_chart(plot_function, sales):
    """Call-back: run plot_function only if the user says yes."""
    if not get_top_products(sales):
        return
    if input("\nShow as a bar chart? (y/n): ").strip().lower() == "y":
        plot_function(sales)


def analytics_menu(sales, inventory):
    """Run the analytics menu until the user chooses Exit."""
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
                show_low_stock(inventory)
            elif choice == "7":
                display_summary(sales, inventory)
            elif choice == "8":
                print("Exiting analytics.")
                break
            else:
                print("Invalid choice. Please enter a number from 1 to 8.")
        except (KeyboardInterrupt, EOFError):
            print("\nExiting analytics.")
            break
