"""ShopSmart - Data Manager: sales records (JSON) and the daily report.

The only module that reads or writes sales.json.
"""
import json
from datetime import datetime

from inventory import check_amount, check_quantity, check_text

SALES_FILE = "sales.json"


def check_bill(bill):
    """Raise ValueError if a saved bill has missing or bad data."""
    if not isinstance(bill, dict):
        raise ValueError("Bill is not a dictionary.")

    number = check_text(bill.get("bill_number", ""), "Bill number")
    if not (number.startswith("B") and number[1:].isdecimal()):
        raise ValueError("Bill number must look like B001.")
    check_text(bill.get("customer_name", ""), "Customer name")
    if "date" in bill:      # bills from the old format have no date
        datetime.strptime(str(bill["date"]), "%Y-%m-%d")

    for key in ["subtotal", "discount", "tax", "total"]:
        check_amount(bill.get(key), key)

    items = bill.get("items")
    if not isinstance(items, list) or not items:
        raise ValueError("Bill has no items.")
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Item is not a dictionary.")
        for key in ["product_id", "name", "category"]:
            check_text(item.get(key, ""), key)
        check_amount(item.get("price"))
        if check_quantity(item.get("quantity")) == 0:
            raise ValueError("Item quantity must be above 0.")


def load_sales(file_name=SALES_FILE):
    """Return the list of bills. A missing or empty file means no sales.

    Bad data raises ValueError, so a later save cannot erase old bills.
    """
    try:
        with open(file_name, "r", encoding="utf-8") as file:
            content = file.read()
    except FileNotFoundError:
        return []

    sales = json.loads(content) if content.strip() else []
    if not isinstance(sales, list):
        raise ValueError(file_name + " must contain a list of bills.")

    numbers = set()
    for position, bill in enumerate(sales, start=1):
        try:
            check_bill(bill)
            if bill["bill_number"] in numbers:
                raise ValueError("Duplicate bill number.")
        except ValueError as error:
            raise ValueError("Bill {}: {}".format(position, error))
        numbers.add(bill["bill_number"])
    return sales


def save_sales(sales, file_name=SALES_FILE):
    """Write all bills to the JSON file."""
    text = json.dumps(sales, indent=4)     # convert before opening
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(text)


def generate_daily_report(sales, report_date):
    """Return the report text for one date (YYYY-MM-DD)."""
    bills = [bill for bill in sales if bill.get("date") == report_date]
    products_sold = {}
    for bill in bills:
        for item in bill["items"]:
            name = item["name"]
            products_sold[name] = (products_sold.get(name, 0)
                                   + int(item["quantity"]))

    lines = ["SHOPSMART DAILY REPORT", "Date: " + report_date,
             "Total Bills: " + str(len(bills)), "", "Products Sold:"]
    lines += ["{} : {} units".format(name, quantity)
              for name, quantity in products_sold.items()]
    if not products_sold:
        lines.append("No products sold.")
    revenue = sum(float(bill["total"]) for bill in bills)
    lines += ["", "Total Revenue: Rs. {:.2f}".format(revenue)]
    return "\n".join(lines)


def save_daily_report(sales, report_date):
    """Print the report and save it to a text file."""
    datetime.strptime(report_date, "%Y-%m-%d")     # reject a bad date
    report = generate_daily_report(sales, report_date)
    print("\n" + report)
    file_name = "daily_report_" + report_date + ".txt"
    with open(file_name, "w", encoding="utf-8") as file:
        file.write(report)
    print("\nSaved to", file_name)
