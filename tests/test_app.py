"""Feature tests use a temporary SQLite database and never touch project data."""

import csv
import io
import os
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from app import create_app
from app.extensions import db
from app.models import Alert, Budget, GoalContribution, SavingsGoal, Transaction, User


class SpendWiseFeatureTests(unittest.TestCase):
    def setUp(self):
        self.temporary_folder = tempfile.TemporaryDirectory()
        database_path = os.path.join(self.temporary_folder.name, "test_spendwise.db")
        self.app = create_app({
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-only-secret",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///" + database_path.replace("\\", "/"),
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            db.drop_all()
            db.create_all()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()
            db.engine.dispose()
        self.temporary_folder.cleanup()

    def register(self, name="Avery", email="avery@example.com", password="passphrase-123"):
        return self.client.post("/register", data={
            "name": name, "email": email, "password": password,
            "confirm_password": password,
        }, follow_redirects=True)

    def add_transaction(self, kind="Expense", amount="100.00", category="Food", description="Groceries"):
        return self.client.post("/transactions/new", data={
            "type": kind, "amount": amount, "category": category,
            "description": description, "date": date.today().isoformat(),
            "payment_method": "UPI",
        }, follow_redirects=True)

    def test_registration_login_hashing_and_invalid_login(self):
        response = self.register()
        self.assertEqual(response.status_code, 200)
        with self.app.app_context():
            user = db.session.scalar(db.select(User).where(User.email == "avery@example.com"))
            self.assertIsNotNone(user)
            self.assertNotEqual(user.password_hash, "passphrase-123")
            self.assertTrue(user.check_password("passphrase-123"))
        self.client.post("/logout")
        bad = self.client.post("/login", data={"email": "avery@example.com", "password": "wrong"},
                               follow_redirects=True)
        self.assertIn(b"Email or password was not recognized", bad.data)
        good = self.client.post("/login", data={"email": "avery@example.com", "password": "passphrase-123"},
                                follow_redirects=True)
        self.assertIn(b"Overview", good.data)

    def test_transactions_edit_delete_and_decimal_dashboard_totals(self):
        self.register()
        self.add_transaction("Income", "1000.10", "Salary", "Pay")
        self.add_transaction("Expense", "250.05", "Food", "Lunch")
        with self.app.app_context():
            expense = db.session.scalar(db.select(Transaction).where(Transaction.description == "Lunch"))
            expense_id = expense.id
            self.assertEqual(expense.amount.as_tuple().exponent, -2)
        edited = self.client.post(f"/transactions/{expense_id}/edit", data={
            "type": "Expense", "amount": "200.00", "category": "Food",
            "description": "Updated lunch", "date": date.today().isoformat(),
            "payment_method": "Cash",
        }, follow_redirects=True)
        self.assertIn(b"Updated lunch", edited.data)
        dashboard = self.client.get("/")
        self.assertIn(b"800.10", dashboard.data)
        deleted = self.client.post(f"/transactions/{expense_id}/delete", follow_redirects=True)
        self.assertIn(b"Transaction deleted", deleted.data)
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Transaction.id))), 1)

    def test_budget_progress_and_unique_threshold_alerts(self):
        self.register()
        month = date.today().strftime("%Y-%m")
        self.add_transaction(amount="90", category="Food")
        response = self.client.post("/budgets/", data={
            "month": month, "category": "Food", "amount": "100.00",
        }, follow_redirects=True)
        self.assertIn(b"Food", response.data)
        with self.app.app_context():
            alerts = db.session.scalars(db.select(Alert).order_by(Alert.threshold)).all()
            self.assertEqual([alert.threshold for alert in alerts], [80])
        # Saving the same budget again must not create a second 80% notification.
        self.client.post("/budgets/", data={"month": month, "category": "Food", "amount": "100.00"})
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Alert.id))), 1)
        self.add_transaction(amount="20", category="Food", description="More food")
        with self.app.app_context():
            self.assertEqual(db.session.scalar(db.select(db.func.count(Alert.id))), 2)

    def test_savings_goal_contribution_progress(self):
        self.register()
        response = self.client.post("/goals/", data={
            "name": "Emergency fund", "target_amount": "500.00", "deadline": "",
        }, follow_redirects=True)
        self.assertIn(b"Emergency fund", response.data)
        with self.app.app_context():
            goal = db.session.scalar(db.select(SavingsGoal))
            goal_id = goal.id
        contribution = self.client.post(f"/goals/{goal_id}/contribute", data={
            "amount": "125.50", "note": "First deposit", "date": date.today().isoformat(),
        }, follow_redirects=True)
        self.assertIn(b"First deposit", contribution.data)
        with self.app.app_context():
            goal = db.session.get(SavingsGoal, goal_id)
            self.assertEqual(str(goal.saved_amount), "125.50")
            self.assertEqual(db.session.scalar(db.select(db.func.count(GoalContribution.id))), 1)

    def test_csv_export_and_user_data_isolation(self):
        self.register()
        self.add_transaction("Income", "456.78", "Salary", "My private record")
        export = self.client.get("/export.csv")
        self.assertEqual(export.status_code, 200)
        data = list(csv.reader(io.StringIO(export.data.decode("utf-8"))))
        self.assertEqual(data[0], ["Transaction ID", "Date", "Type", "Category", "Amount", "Description", "Payment method"])
        self.assertEqual(data[1][5], "My private record")

        with self.app.app_context():
            private_item = db.session.scalar(db.select(Transaction))
            private_id = private_item.id
        self.client.post("/logout")
        self.register("Blake", "blake@example.com", "passphrase-456")
        self.assertNotIn(b"My private record", self.client.get("/transactions/").data)
        self.assertNotIn(b"My private record", self.client.get("/export.csv").data)
        self.assertEqual(self.client.get(f"/api/calendar?start=2026-01-01&end=2027-01-01").json, [])
        self.assertEqual(self.client.post(f"/transactions/{private_id}/delete").status_code, 404)

    def test_pages_require_authentication_and_analytics_use_user_data(self):
        self.assertEqual(self.client.get("/").status_code, 302)
        self.register()
        self.add_transaction("Expense", "20.00", "Food", "snack")
        self.assertIn("categories", self.client.get("/api/analytics").json)
        self.assertEqual(len(self.client.get("/api/calendar?start=2000-01-01&end=2100-01-01").json), 1)

    def test_all_main_pages_render_after_sign_in(self):
        self.register()
        for page in ("/", "/transactions/", "/transactions/new", "/budgets/",
                     "/goals/", "/analytics", "/calendar"):
            with self.subTest(page=page):
                self.assertEqual(self.client.get(page).status_code, 200)

    def test_analytics_date_filter_changes_chart_data(self):
        self.register()
        today = date.today()
        self.client.post("/transactions/new", data={
            "type": "Expense", "amount": "20.00", "category": "Food",
            "description": "Recent", "date": today.isoformat(), "payment_method": "Cash",
        })
        self.client.post("/transactions/new", data={
            "type": "Expense", "amount": "40.00", "category": "Shopping",
            "description": "Older", "date": (today - timedelta(days=60)).isoformat(), "payment_method": "UPI",
        })
        result = self.client.get(f"/api/analytics?start={today.isoformat()}&end={today.isoformat()}")
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json["categories"], {"labels": ["Food"], "values": [20.0]})
        invalid_range = self.client.get(f"/api/analytics?start={today.isoformat()}&end=2000-01-01")
        self.assertEqual(invalid_range.status_code, 400)

    def test_legacy_csv_import_is_user_requested_and_only_runs_once(self):
        import app.blueprints.transactions.routes as transaction_routes

        self.register()
        with tempfile.NamedTemporaryFile(mode="w", newline="", encoding="utf-8", delete=False) as csv_file:
            csv_path = csv_file.name
            writer = csv.writer(csv_file)
            writer.writerow(["date", "type", "category", "description", "amount"])
            writer.writerow(["12-11-2026", "Income", "Salary", "Old salary", "200000.00"])
            writer.writerow(["not-a-date", "Expense", "Food", "Bad row", "-3"])
        original_path = transaction_routes.LEGACY_CSV_PATH
        try:
            transaction_routes.LEGACY_CSV_PATH = Path(csv_path)
            imported = self.client.post("/transactions/import-legacy-csv", follow_redirects=True)
            self.assertIn(b"Imported 1 transaction", imported.data)
            self.client.post("/transactions/import-legacy-csv", follow_redirects=True)
            with self.app.app_context():
                self.assertEqual(db.session.scalar(db.select(db.func.count(Transaction.id))), 1)
                user = db.session.scalar(db.select(User))
                self.assertTrue(user.legacy_csv_imported)
        finally:
            transaction_routes.LEGACY_CSV_PATH = original_path
            os.unlink(csv_path)


if __name__ == "__main__":
    unittest.main()
