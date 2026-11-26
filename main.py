"""A simple command-line personal expense tracker."""

import csv
import os
from datetime import datetime

import matplotlib.pyplot as plt
import pandas as pd


DATA_FILE = "expenses.csv"
CHARTS_FOLDER = "charts"
DATE_FORMAT = "%d-%m-%Y"
COLUMNS = ["date", "type", "category", "description", "amount"]
EXPENSE_CATEGORIES = [
    "Food", "Transport", "Shopping", "Education", "Entertainment",
    "Bills", "Healthcare", "Other",
]


def load_transactions():
    """Read saved transactions from CSV; create an empty file if needed."""
    transactions = []
    if not os.path.exists(DATA_FILE):
        with open(DATA_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS)
            writer.writeheader()
        return transactions

    try:
        with open(DATA_FILE, "r", newline="", encoding="utf-8") as file:
            for row in csv.DictReader(file):
                try:
                    datetime.strptime(row["date"], DATE_FORMAT)
                    amount = float(row["amount"])
                    if amount <= 0 or row["type"] not in ("Income", "Expense"):
                        continue
                    row["amount"] = amount
                    transactions.append(row)
                except (KeyError, ValueError):
                    # Ignore malformed rows while preserving the usable records.
                    continue
    except OSError as error:
        print(f"Could not read {DATA_FILE}: {error}")
    return transactions


def save_transaction(transaction):
    """Append one transaction to the CSV file."""
    file_exists = os.path.exists(DATA_FILE)
    try:
        with open(DATA_FILE, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=COLUMNS)
            if not file_exists or os.path.getsize(DATA_FILE) == 0:
                writer.writeheader()
            writer.writerow(transaction)
    except OSError as error:
        print(f"Could not save transaction: {error}")


def get_positive_amount():
    """Ask until the user enters a positive numeric amount."""
    while True:
        try:
            amount = float(input("Amount: ").strip())
            if amount <= 0:
                print("Amount must be greater than zero.")
                continue
            return round(amount, 2)
        except ValueError:
            print("Please enter a valid number, such as 250.50.")


def get_date():
    """Ask for a date in DD-MM-YYYY format, defaulting to today."""
    while True:
        entered = input(f"Date (DD-MM-YYYY, blank for today {datetime.now().strftime(DATE_FORMAT)}): ").strip()
        if not entered:
            return datetime.now().strftime(DATE_FORMAT)
        try:
            return datetime.strptime(entered, DATE_FORMAT).strftime(DATE_FORMAT)
        except ValueError:
            print("Invalid date. Use DD-MM-YYYY, for example 25-11-2026.")


def add_income(transactions):
    """Collect and save an income record."""
    amount = get_positive_amount()
    source = input("Source/category: ").strip()
    while not source:
        print("Source cannot be empty.")
        source = input("Source/category: ").strip()
    description = input("Description (blank to use source): ").strip() or source
    transaction = {
        "date": get_date(), "type": "Income", "category": source,
        "description": description, "amount": amount,
    }
    transactions.append(transaction)
    save_transaction(transaction)
    print("Income recorded.")


def add_expense(transactions):
    """Collect and save an expense record."""
    amount = get_positive_amount()
    print("Categories: " + ", ".join(EXPENSE_CATEGORIES))
    category = input("Category: ").strip()
    while not category:
        print("Category cannot be empty.")
        category = input("Category: ").strip()
    # Keep suggested spelling where possible, but accept a user's own category.
    category = next((item for item in EXPENSE_CATEGORIES if item.lower() == category.lower()), category.title())
    description = input("Description: ").strip()
    while not description:
        print("Description cannot be empty.")
        description = input("Description: ").strip()
    transaction = {
        "date": get_date(), "type": "Expense", "category": category,
        "description": description, "amount": amount,
    }
    transactions.append(transaction)
    save_transaction(transaction)
    print("Expense recorded.")


def view_transactions(transactions):
    """Print all transaction records in a readable table."""
    if not transactions:
        print("No transactions have been recorded yet.")
        return
    print(f"{'Date':<12} {'Type':<9} {'Category':<16} {'Description':<30} {'Amount':>12}")
    print("-" * 83)
    for item in sorted(transactions, key=lambda row: datetime.strptime(row["date"], DATE_FORMAT)):
        print(f"{item['date']:<12} {item['type']:<9} {item['category']:<16} "
              f"{item['description'][:29]:<30} ₹{item['amount']:>10.2f}")


def calculate_balance(transactions):
    """Calculate and display income, expenses, and remaining balance."""
    income = sum(item["amount"] for item in transactions if item["type"] == "Income")
    expenses = sum(item["amount"] for item in transactions if item["type"] == "Expense")
    print(f"Total income:    ₹{income:.2f}")
    print(f"Total expenses:  ₹{expenses:.2f}")
    print(f"Remaining balance: ₹{income - expenses:.2f}")


def category_summary(transactions):
    """Show expense totals grouped by category, including the highest one."""
    totals = {}
    for item in transactions:
        if item["type"] == "Expense":
            totals[item["category"]] = totals.get(item["category"], 0) + item["amount"]
    if not totals:
        print("No expenses to summarize.")
        return
    for category, total in sorted(totals.items()):
        print(f"{category}: ₹{total:.2f}")
    highest = max(totals, key=totals.get)
    print(f"Highest spending: {highest} (₹{totals[highest]:.2f})")


def monthly_summary(transactions):
    """Use pandas to show income, expenses, and balance for each month."""
    if not transactions:
        print("No transactions to summarize.")
        return
    frame = pd.DataFrame(transactions)
    frame["date"] = pd.to_datetime(frame["date"], format=DATE_FORMAT)
    frame["month"] = frame["date"].dt.to_period("M")
    totals = frame.pivot_table(
        index="month", columns="type", values="amount", aggfunc="sum", fill_value=0
    )
    for kind in ("Income", "Expense"):
        if kind not in totals.columns:
            totals[kind] = 0.0
    totals["Balance"] = totals["Income"] - totals["Expense"]
    print(totals[["Income", "Expense", "Balance"]].to_string(
        formatters={name: lambda value: f"₹{value:.2f}" for name in ["Income", "Expense", "Balance"]}
    ))


def generate_charts(transactions):
    """Save category expense and monthly expense charts as PNG files."""
    expenses = [item for item in transactions if item["type"] == "Expense"]
    if not expenses:
        print("Add at least one expense before generating charts.")
        return
    os.makedirs(CHARTS_FOLDER, exist_ok=True)
    frame = pd.DataFrame(expenses)
    frame["date"] = pd.to_datetime(frame["date"], format=DATE_FORMAT)

    by_category = frame.groupby("category")["amount"].sum().sort_values(ascending=False)
    plt.figure(figsize=(8, 5))
    by_category.plot(kind="bar", color="cornflowerblue")
    plt.title("Expenses by Category")
    plt.xlabel("Category")
    plt.ylabel("Amount (₹)")
    plt.tight_layout()
    category_path = os.path.join(CHARTS_FOLDER, "category_expenses.png")
    plt.savefig(category_path)
    plt.close()

    by_month = frame.groupby(frame["date"].dt.to_period("M"))["amount"].sum().sort_index()
    by_month.index = by_month.index.astype(str)
    plt.figure(figsize=(8, 5))
    by_month.plot(kind="line", marker="o", color="seagreen")
    plt.title("Monthly Expense Trend")
    plt.xlabel("Month")
    plt.ylabel("Amount (₹)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    monthly_path = os.path.join(CHARTS_FOLDER, "monthly_expenses.png")
    plt.savefig(monthly_path)
    plt.close()
    print(f"Charts saved to {CHARTS_FOLDER}/:")
    print(f"- {category_path}")
    print(f"- {monthly_path}")


def main():
    """Run the menu until the user chooses Exit."""
    transactions = load_transactions()
    while True:
        print("\n===== PERSONAL EXPENSE TRACKER =====")
        print("1. Add Income")
        print("2. Add Expense")
        print("3. View Transactions")
        print("4. View Balance")
        print("5. Category-wise Summary")
        print("6. Monthly Summary")
        print("7. Generate Charts")
        print("8. Exit")
        choice = input("Enter your choice: ").strip()
        if choice == "1":
            add_income(transactions)
        elif choice == "2":
            add_expense(transactions)
        elif choice == "3":
            view_transactions(transactions)
        elif choice == "4":
            calculate_balance(transactions)
        elif choice == "5":
            category_summary(transactions)
        elif choice == "6":
            monthly_summary(transactions)
        elif choice == "7":
            generate_charts(transactions)
        elif choice == "8":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Enter a number from 1 to 8.")


if __name__ == "__main__":
    main()

