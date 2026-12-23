import csv
import json
from datetime import date, datetime


# =====================================================
# SHOPSMART - DATA MANAGER
# =====================================================

INVENTORY_FILE = "inventory.csv"
SALES_FILE = "sales.json"


# =====================================================
# 1. SAVE PRODUCT INVENTORY TO CSV
# =====================================================

def save_inventory(products):

    fields = ["product_id", "name", "category", "price", "quantity"]

    try:
        with open(INVENTORY_FILE, "w", newline="") as file:

            writer = csv.DictWriter(file, fieldnames=fields)

            writer.writeheader()

            for product_id, product in products.items():

                writer.writerow({
                    "product_id": product_id,
                    "name": product["name"],
                    "category": product["category"],
                    "price": product["price"],
                    "quantity": product["quantity"]
                })

        print("Inventory saved successfully!")

    except (OSError, KeyError, TypeError) as e:
        print("Error saving inventory:", e)


# =====================================================
# 2. LOAD PRODUCT INVENTORY FROM CSV
# =====================================================

def load_inventory():

    products = {}

    try:
        with open(INVENTORY_FILE, "r") as file:

            reader = csv.DictReader(file)

            required = ["product_id", "name", "category",
                        "price", "quantity"]

            if not reader.fieldnames:
                print("Inventory file is empty.")
                return products

            if not all(field in reader.fieldnames for field in required):
                print("Invalid inventory file format.")
                return products

            for row in reader:

                try:
                    product_id = row["product_id"]

                    if not product_id or not product_id.strip():
                        raise ValueError("Missing product ID")

                    product = {
                        "name": row["name"],
                        "category": row["category"],
                        "price": float(row["price"]),
                        "quantity": int(row["quantity"])
                    }

                    if product["price"] < 0 or product["quantity"] < 0:
                        raise ValueError("Negative price or quantity")

                    products[product_id] = product

                except (ValueError, TypeError):
                    print("Skipping invalid inventory record:", row)

    except FileNotFoundError:
        print("Inventory file not found. Starting with empty inventory.")

    except (OSError, csv.Error) as e:
        print("Error reading inventory:", e)

    return products


# =====================================================
# 3. SAVE SALES TRANSACTIONS TO JSON
# =====================================================

def save_sales(sales):

    try:
        with open(SALES_FILE, "w") as file:

            json.dump(sales, file, indent=4)

        print("Sales records saved successfully!")

    except (OSError, TypeError, ValueError) as e:
        print("Error saving sales:", e)


# =====================================================
# 4. LOAD PREVIOUS SALES FROM JSON
# =====================================================

def load_sales():

    sales = []

    try:
        with open(SALES_FILE, "r") as file:

            content = file.read()

            if not content.strip():
                print("Sales file is empty.")
                return sales

            data = json.loads(content)

            if not isinstance(data, list):
                print("Invalid sales file format.")
                return sales

            for bill in data:

                try:
                    if not isinstance(bill, dict):
                        raise ValueError("Invalid bill")

                    if not all(key in bill for key in
                               ["bill_no", "date", "items", "final_total"]):
                        raise ValueError("Missing bill information")

                    datetime.strptime(bill["date"], "%Y-%m-%d")

                    if not isinstance(bill["items"], list):
                        raise ValueError("Invalid bill items")

                    if not isinstance(bill["final_total"], (int, float)):
                        raise ValueError("Invalid bill total")

                    if bill["final_total"] < 0:
                        raise ValueError("Negative bill total")

                    sales.append(bill)

                except (ValueError, TypeError, KeyError):
                    print("Skipping invalid sales record:", bill)

    except FileNotFoundError:
        print("Sales file not found. Starting with empty sales records.")

    except (OSError, json.JSONDecodeError) as e:
        print("Error reading sales:", e)

    return sales


# =====================================================
# 5. LOAD ALL PREVIOUS DATA AT APPLICATION STARTUP
# =====================================================

def initialize_data():

    print("\nLoading ShopSmart data...")

    products = load_inventory()

    sales = load_sales()

    print("Data initialization complete!")

    return products, sales


# =====================================================
# 6. GENERATE DAILY SALES REPORT
# =====================================================

def generate_daily_report(sales, report_date=None):

    if report_date is None:
        report_date = date.today().isoformat()

    elif isinstance(report_date, date):
        report_date = report_date.isoformat()

    # Store matching bills
    daily_bills = []

    # Store product-wise quantities
    products_sold = {}

    total_revenue = 0

    for bill in sales:

        if bill.get("date") == report_date:

            daily_bills.append(bill)

            total_revenue += float(bill["final_total"])

            for item in bill["items"]:

                name = item.get("name", item.get("product_id", "Unknown"))

                quantity = int(item["quantity"])

                products_sold[name] = (
                    products_sold.get(name, 0) + quantity
                )

    # Prepare report
    report = []

    report.append("====================================")
    report.append("       SHOPSMART DAILY REPORT")
    report.append("====================================")

    report.append("Date: " + report_date)

    report.append("Total Bills: " + str(len(daily_bills)))

    report.append("\nProducts Sold:")

    if products_sold:

        for name, quantity in products_sold.items():
            report.append(name + " : " + str(quantity) + " units")

    else:
        report.append("No products sold.")

    report.append("\nTotal Revenue: Rs. " + str(round(total_revenue, 2)))

    report.append("====================================")

    report_text = "\n".join(report)

    print("\n" + report_text)

    return report_text


# =====================================================
# 7. SAVE DAILY REPORT TO TEXT FILE
# =====================================================

def save_daily_report(sales, report_date=None):

    if report_date is None:
        report_date = date.today().isoformat()

    elif isinstance(report_date, date):
        report_date = report_date.isoformat()

    report = generate_daily_report(sales, report_date)

    filename = "daily_report_" + report_date + ".txt"

    try:
        with open(filename, "w") as file:

            file.write(report)

        print("\nDaily report saved to", filename)

    except OSError as e:
        print("Error saving daily report:", e)


# =====================================================
# 8. SAVE ALL DATA
# =====================================================

def save_all_data(products, sales):

    save_inventory(products)

    save_sales(sales)


# =====================================================
# END OF DATA MANAGER
# =====================================================