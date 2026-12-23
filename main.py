"""ShopSmart - start the whole system with: python main.py"""
from datetime import date

from analytics import analytics_menu
from datamanager import load_sales, save_daily_report
from inventory import Inventory, inventory_menu
from sales import run_sale


def main():
    inventory = Inventory()
    try:
        if not inventory.load():
            print("No product file yet. Starting with an empty inventory.")
        sales = load_sales()
    except (ValueError, OSError) as error:
        # Stop here so that a later save cannot overwrite good data
        print("Could not load the data:", error)
        return

    while True:
        print("\n===== ShopSmart =====")
        print("1. Inventory")
        print("2. New sale")
        print("3. Analytics")
        print("4. Daily report")
        print("0. Exit")
        choice = input("Choice: ").strip()

        if choice == "1":
            inventory_menu(inventory)
        elif choice == "2":
            run_sale(inventory, sales)
        elif choice == "3":
            analytics_menu(sales, inventory)
        elif choice == "4":
            text = input("Date YYYY-MM-DD (Enter for today): ").strip()
            try:
                save_daily_report(sales, text or date.today().isoformat())
            except (ValueError, OSError) as error:
                print("Error:", error)
        elif choice == "0":
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()
