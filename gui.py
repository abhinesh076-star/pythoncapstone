"""Dashboard-style Tkinter frontend for the Personal Expense Tracker."""

import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

import main as tracker


# A small color palette keeps the interface consistent and easy to customize.
COLORS = {
    "background": "#F4F6FB",
    "surface": "#FFFFFF",
    "sidebar": "#202744",
    "sidebar_text": "#D8DCF0",
    "primary": "#6558D3",
    "primary_dark": "#5145BD",
    "text": "#20243A",
    "muted": "#7D849B",
    "green": "#168A68",
    "red": "#D65A68",
    "border": "#E7EAF2",
    "purple_light": "#F0EEFF",
    "green_light": "#EAF7F2",
    "red_light": "#FFF0F1",
}


class ExpenseTrackerWindow:
    """Create the tracker dashboard and connect it to the existing backend."""

    def __init__(self, root):
        self.root = root
        self.root.title("Personal Expense Tracker")
        self.root.geometry("1240x820")
        self.root.minsize(920, 650)
        self.root.configure(bg=COLORS["background"])
        self.transactions = tracker.load_transactions()
        self.current_page = "Dashboard"
        self.content = None

        self._configure_styles()
        self._build_shell()
        self.show_page("Dashboard")

    def _configure_styles(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Treeview", background=COLORS["surface"], fieldbackground=COLORS["surface"],
                        foreground=COLORS["text"], rowheight=31, borderwidth=0,
                        font=("Segoe UI", 9))
        style.configure("Treeview.Heading", background="#F0F2F8", foreground=COLORS["muted"],
                        font=("Segoe UI", 9, "bold"), relief="flat", padding=(8, 8))
        style.map("Treeview", background=[("selected", COLORS["purple_light"])],
                  foreground=[("selected", COLORS["text"])])
        style.configure("TCombobox", padding=7, fieldbackground=COLORS["surface"])
        style.configure("TEntry", padding=8)

    def _build_shell(self):
        self.sidebar = tk.Frame(self.root, bg=COLORS["sidebar"], width=218)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        brand = tk.Frame(self.sidebar, bg=COLORS["sidebar"])
        brand.pack(fill="x", padx=20, pady=(25, 36))
        tk.Label(brand, text="₹", bg=COLORS["primary"], fg="white",
                 font=("Segoe UI", 18, "bold"), width=2, height=1).pack(side="left", padx=(0, 10))
        tk.Label(brand, text="Expense\nTracker", justify="left", bg=COLORS["sidebar"],
                 fg="white", font=("Segoe UI", 14, "bold")).pack(side="left")

        tk.Label(self.sidebar, text="WORKSPACE", bg=COLORS["sidebar"], fg="#929AB8",
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=22, pady=(0, 10))
        self.nav_buttons = {}
        for name, glyph in [("Dashboard", "▦"), ("Add Transaction", "+"),
                            ("Transactions", "≡"), ("Analytics", "◒")]:
            button = tk.Button(self.sidebar, text=f"  {glyph}    {name}", anchor="w",
                               command=lambda page=name: self.show_page(page),
                               bd=0, relief="flat", padx=14, pady=12,
                               font=("Segoe UI", 10), cursor="hand2",
                               bg=COLORS["sidebar"], fg=COLORS["sidebar_text"],
                               activebackground="#343B5B", activeforeground="white")
            button.pack(fill="x", padx=10, pady=2)
            self.nav_buttons[name] = button

        tk.Frame(self.sidebar, bg="#39405D", height=1).pack(fill="x", padx=18, pady=20)
        tk.Label(self.sidebar, text="Your data is saved locally\nin expenses.csv",
                 justify="left", bg=COLORS["sidebar"], fg="#AAB0C7",
                 font=("Segoe UI", 9)).pack(anchor="w", padx=22)

        self.main_area = tk.Frame(self.root, bg=COLORS["background"])
        self.main_area.pack(side="left", fill="both", expand=True)

    def show_page(self, page):
        """Switch the main panel to one of the four simple app sections."""
        self.current_page = page
        for name, button in self.nav_buttons.items():
            selected = name == page
            button.configure(bg="#343B5B" if selected else COLORS["sidebar"],
                             fg="white" if selected else COLORS["sidebar_text"])
        if self.content:
            self.content.destroy()
        self.content = tk.Frame(self.main_area, bg=COLORS["background"])
        self.content.pack(fill="both", expand=True)
        if page == "Dashboard":
            self._build_dashboard()
        elif page == "Add Transaction":
            self._build_add_page()
        elif page == "Transactions":
            self._build_transactions_page()
        else:
            self._build_analytics_page()

    def _page_header(self, title, subtitle):
        header = tk.Frame(self.content, bg=COLORS["background"])
        header.pack(fill="x", padx=28, pady=(22, 16))
        tk.Label(header, text=title, bg=COLORS["background"], fg=COLORS["text"],
                 font=("Segoe UI", 22, "bold")).pack(anchor="w")
        tk.Label(header, text=subtitle, bg=COLORS["background"], fg=COLORS["muted"],
                 font=("Segoe UI", 10)).pack(anchor="w", pady=(3, 0))

    def _card(self, parent, title, value, detail, color):
        card = tk.Frame(parent, bg=COLORS["surface"], highlightthickness=1,
                        highlightbackground=COLORS["border"])
        tk.Frame(card, bg=color, width=4).pack(side="left", fill="y")
        inside = tk.Frame(card, bg=COLORS["surface"])
        inside.pack(side="left", fill="both", expand=True, padx=15, pady=13)
        tk.Label(inside, text=title.upper(), bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w")
        tk.Label(inside, text=value, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 18, "bold")).pack(anchor="w", pady=(5, 1))
        tk.Label(inside, text=detail, bg=COLORS["surface"], fg=COLORS["muted"],
                 font=("Segoe UI", 8)).pack(anchor="w")
        return card

    def _totals(self):
        income = sum(row["amount"] for row in self.transactions if row["type"] == "Income")
        expenses = sum(row["amount"] for row in self.transactions if row["type"] == "Expense")
        return income, expenses, income - expenses

    def _build_dashboard(self):
        self._page_header("Personal Expense Tracker",
                          "Track your income, expenses and spending habits.")
        income, expenses, balance = self._totals()
        cards = tk.Frame(self.content, bg=COLORS["background"])
        cards.pack(fill="x", padx=28, pady=(0, 16))
        values = [
            ("Total income", f"₹{income:,.2f}", "Money received", COLORS["green"]),
            ("Total expenses", f"₹{expenses:,.2f}", "Money spent", COLORS["red"]),
            ("Current balance", f"₹{balance:,.2f}", "Income minus expenses", COLORS["primary"]),
            ("Transactions", str(len(self.transactions)), "Records saved", "#E3A238"),
        ]
        for index, data in enumerate(values):
            card = self._card(cards, *data)
            card.grid(row=0, column=index, sticky="nsew", padx=(0 if index == 0 else 8, 0))
            cards.columnconfigure(index, weight=1, uniform="summary")

        chart_row = tk.Frame(self.content, bg=COLORS["background"])
        chart_row.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        category_panel = self._panel(chart_row, "Spending by category", "Expense totals grouped by category")
        category_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))
        monthly_panel = self._panel(chart_row, "Monthly cash flow", "Income and expenses by month")
        monthly_panel.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self._draw_category_chart(category_panel)
        self._draw_monthly_chart(monthly_panel)

        bottom = tk.Frame(self.content, bg=COLORS["background"])
        bottom.pack(fill="both", expand=True, padx=28, pady=(0, 20))
        categories_panel = self._panel(bottom, "Category summary", "Your highest-spending category is highlighted")
        categories_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))
        monthly_panel = self._panel(bottom, "Monthly summary", "Income, expenses and remaining balance")
        monthly_panel.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self._category_list(categories_panel)
        self._monthly_table(monthly_panel, compact=True)

    def _panel(self, parent, title, subtitle=""):
        panel = tk.Frame(parent, bg=COLORS["surface"], highlightthickness=1,
                         highlightbackground=COLORS["border"])
        header = tk.Frame(panel, bg=COLORS["surface"])
        header.pack(fill="x", padx=15, pady=(12, 6))
        tk.Label(header, text=title, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 11, "bold")).pack(anchor="w")
        if subtitle:
            tk.Label(header, text=subtitle, bg=COLORS["surface"], fg=COLORS["muted"],
                     font=("Segoe UI", 8)).pack(anchor="w", pady=(2, 0))
        return panel

    def _expense_frame(self):
        expenses = [row for row in self.transactions if row["type"] == "Expense"]
        frame = pd.DataFrame(expenses)
        if not frame.empty:
            frame["date"] = pd.to_datetime(frame["date"], format=tracker.DATE_FORMAT)
        return frame

    def _draw_category_chart(self, panel):
        frame = self._expense_frame()
        figure = Figure(figsize=(4.8, 2.2), dpi=90, facecolor=COLORS["surface"])
        axis = figure.add_subplot(111)
        if frame.empty:
            axis.text(0.5, 0.5, "Add expenses to see this chart", ha="center", va="center",
                      color=COLORS["muted"], transform=axis.transAxes)
            axis.set_axis_off()
        else:
            totals = frame.groupby("category")["amount"].sum().sort_values()
            axis.barh(totals.index, totals.values, color=COLORS["primary"], height=0.62)
            axis.set_xlabel("Amount (₹)", fontsize=8, color=COLORS["muted"])
            axis.tick_params(axis="both", labelsize=8, colors=COLORS["muted"])
            axis.spines[["top", "right", "left"]].set_visible(False)
            axis.spines["bottom"].set_color(COLORS["border"])
            axis.grid(axis="x", color="#EDF0F6", linewidth=0.7)
            axis.set_axisbelow(True)
        figure.tight_layout(pad=1.3)
        canvas = FigureCanvasTkAgg(figure, master=panel)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 8))

    def _draw_monthly_chart(self, panel):
        if not self.transactions:
            frame = pd.DataFrame()
        else:
            frame = pd.DataFrame(self.transactions)
            frame["date"] = pd.to_datetime(frame["date"], format=tracker.DATE_FORMAT)
        figure = Figure(figsize=(4.8, 2.2), dpi=90, facecolor=COLORS["surface"])
        axis = figure.add_subplot(111)
        if frame.empty:
            axis.text(0.5, 0.5, "Add transactions to see this chart", ha="center", va="center",
                      color=COLORS["muted"], transform=axis.transAxes)
            axis.set_axis_off()
        else:
            frame["month"] = frame["date"].dt.to_period("M").astype(str)
            totals = frame.pivot_table(index="month", columns="type", values="amount",
                                       aggfunc="sum", fill_value=0)
            bar_colors = [COLORS["green"] if col == "Income" else COLORS["red"]
                          for col in totals.columns]
            totals.plot(kind="bar", ax=axis, color=bar_colors, width=0.7)
            axis.set_ylabel("Amount (₹)", fontsize=8, color=COLORS["muted"])
            axis.set_xlabel("")
            axis.tick_params(axis="both", labelsize=8, colors=COLORS["muted"])
            axis.tick_params(axis="x", rotation=0)
            axis.spines[["top", "right", "left"]].set_visible(False)
            axis.spines["bottom"].set_color(COLORS["border"])
            axis.grid(axis="y", color="#EDF0F6", linewidth=0.7)
            axis.set_axisbelow(True)
            axis.legend(frameon=False, fontsize=8)
        figure.tight_layout(pad=1.3)
        canvas = FigureCanvasTkAgg(figure, master=panel)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=(0, 8))

    def _category_list(self, panel):
        totals = {}
        for row in self.transactions:
            if row["type"] == "Expense":
                totals[row["category"]] = totals.get(row["category"], 0) + row["amount"]
        content = tk.Frame(panel, bg=COLORS["surface"])
        content.pack(fill="both", expand=True, padx=15, pady=(0, 12))
        if not totals:
            tk.Label(content, text="No expense records yet.", bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", pady=8)
            return
        highest = max(totals, key=totals.get)
        for category, amount in sorted(totals.items(), key=lambda pair: pair[1], reverse=True):
            row = tk.Frame(content, bg=COLORS["purple_light"] if category == highest else COLORS["surface"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text=category, bg=row["bg"], fg=COLORS["text"],
                     font=("Segoe UI", 9, "bold" if category == highest else "normal")).pack(
                         side="left", padx=8, pady=6)
            if category == highest:
                tk.Label(row, text="HIGHEST", bg=COLORS["purple_light"], fg=COLORS["primary"],
                         font=("Segoe UI", 7, "bold")).pack(side="left", padx=5)
            tk.Label(row, text=f"₹{amount:,.2f}", bg=row["bg"], fg=COLORS["text"],
                     font=("Segoe UI", 9, "bold")).pack(side="right", padx=8)

    def _monthly_dataframe(self):
        if not self.transactions:
            return pd.DataFrame(columns=["Income", "Expense", "Balance"])
        frame = pd.DataFrame(self.transactions)
        frame["date"] = pd.to_datetime(frame["date"], format=tracker.DATE_FORMAT)
        frame["month"] = frame["date"].dt.to_period("M")
        totals = frame.pivot_table(index="month", columns="type", values="amount",
                                   aggfunc="sum", fill_value=0)
        for kind in ("Income", "Expense"):
            if kind not in totals.columns:
                totals[kind] = 0.0
        totals["Balance"] = totals["Income"] - totals["Expense"]
        return totals[["Income", "Expense", "Balance"]]

    def _monthly_table(self, panel, compact=False):
        totals = self._monthly_dataframe()
        if totals.empty:
            tk.Label(panel, text="No monthly data yet.", bg=COLORS["surface"],
                     fg=COLORS["muted"], font=("Segoe UI", 9)).pack(anchor="w", padx=15, pady=12)
            return
        columns = ("month", "income", "expense", "balance")
        table = ttk.Treeview(panel, columns=columns, show="headings",
                             height=4 if compact else min(12, len(totals)))
        labels = {"month": "Month", "income": "Income", "expense": "Expenses", "balance": "Balance"}
        for column in columns:
            table.heading(column, text=labels[column])
            table.column(column, anchor="w" if column == "month" else "e", width=100)
        for month, row in totals.sort_index(ascending=False).iterrows():
            table.insert("", "end", values=(str(month), f"₹{row['Income']:,.2f}",
                                              f"₹{row['Expense']:,.2f}", f"₹{row['Balance']:,.2f}"))
        table.pack(fill="both", expand=True, padx=10, pady=(0, 10))

    def _build_add_page(self):
        self._page_header("Add transaction", "Record income or an expense in your tracker.")
        panel = self._panel(self.content, "Transaction details", "All fields are required")
        panel.pack(fill="x", padx=28, pady=4)
        form = tk.Frame(panel, bg=COLORS["surface"])
        form.pack(fill="x", padx=20, pady=18)
        self.type_var = tk.StringVar(value="Expense")
        self.category_var = tk.StringVar()
        self._form_field(form, "Transaction type", 0, 0)
        self.type_box = ttk.Combobox(form, textvariable=self.type_var, values=["Income", "Expense"],
                                     state="readonly", font=("Segoe UI", 10))
        self.type_box.grid(row=1, column=0, sticky="ew", padx=(0, 14), pady=(5, 16), ipady=3)
        self.type_box.bind("<<ComboboxSelected>>", self._update_categories)
        self._form_field(form, "Amount (₹)", 0, 1)
        self.amount_entry = ttk.Entry(form, font=("Segoe UI", 10))
        self.amount_entry.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=(5, 16), ipady=3)
        self._form_field(form, "Category / source", 0, 2)
        self.category_box = ttk.Combobox(form, textvariable=self.category_var, font=("Segoe UI", 10))
        self.category_box.grid(row=1, column=2, sticky="ew", padx=(0, 14), pady=(5, 16), ipady=3)
        self._update_categories()
        self._form_field(form, "Date (DD-MM-YYYY)", 2, 0)
        self.date_entry = ttk.Entry(form, font=("Segoe UI", 10))
        self.date_entry.insert(0, datetime.now().strftime(tracker.DATE_FORMAT))
        self.date_entry.grid(row=3, column=0, sticky="ew", padx=(0, 14), pady=(5, 16), ipady=3)
        self._form_field(form, "Description", 2, 1)
        self.description_entry = ttk.Entry(form, font=("Segoe UI", 10))
        self.description_entry.grid(row=3, column=1, columnspan=2, sticky="ew", pady=(5, 16), ipady=3)
        for column in range(3):
            form.columnconfigure(column, weight=1)
        add_button = tk.Button(form, text="＋  Add transaction", command=self.add_transaction,
                               bg=COLORS["primary"], fg="white", activebackground=COLORS["primary_dark"],
                               activeforeground="white", relief="flat", bd=0, padx=20, pady=11,
                               font=("Segoe UI", 10, "bold"), cursor="hand2")
        add_button.grid(row=4, column=2, sticky="e", pady=(2, 0))

        note = tk.Frame(self.content, bg=COLORS["purple_light"])
        note.pack(fill="x", padx=28, pady=18)
        tk.Label(note, text="Tip: Use DD-MM-YYYY for the date. Your transaction is saved to expenses.csv.",
                 bg=COLORS["purple_light"], fg=COLORS["primary_dark"],
                 font=("Segoe UI", 9)).pack(anchor="w", padx=14, pady=12)

    def _form_field(self, parent, label, row, column):
        tk.Label(parent, text=label, bg=COLORS["surface"], fg=COLORS["text"],
                 font=("Segoe UI", 9, "bold")).grid(row=row, column=column, sticky="w")

    def _update_categories(self, _event=None):
        if not hasattr(self, "category_box"):
            return
        if self.type_var.get() == "Expense":
            self.category_box["values"] = tracker.EXPENSE_CATEGORIES
        else:
            self.category_box["values"] = ("Salary", "Allowance", "Business", "Other")

    def add_transaction(self):
        """Validate form input, use the existing CSV writer, and refresh views."""
        try:
            amount = round(float(self.amount_entry.get().strip()), 2)
            if amount <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Check the amount", "Enter a valid amount greater than zero.", parent=self.root)
            return False

        category = self.category_var.get().strip()
        description = self.description_entry.get().strip()
        date_text = self.date_entry.get().strip()
        if not category or not description or not date_text:
            messagebox.showerror("Missing information", "Please complete every field.", parent=self.root)
            return False
        try:
            date_text = datetime.strptime(date_text, tracker.DATE_FORMAT).strftime(tracker.DATE_FORMAT)
        except ValueError:
            messagebox.showerror("Check the date", "Use DD-MM-YYYY, for example 25-11-2026.", parent=self.root)
            return False

        transaction = {"date": date_text, "type": self.type_var.get(), "category": category,
                       "description": description, "amount": amount}
        tracker.save_transaction(transaction)
        self.transactions.append(transaction)
        self.show_page(self.current_page)
        messagebox.showinfo("Transaction saved", "Your transaction was saved to expenses.csv.", parent=self.root)
        return True

    def _build_transactions_page(self):
        self._page_header("Transactions", "Browse all income and expenses saved in your CSV file.")
        panel = self._panel(self.content, "Transaction history", f"{len(self.transactions)} records")
        panel.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        columns = ("date", "type", "category", "description", "amount")
        table = ttk.Treeview(panel, columns=columns, show="headings")
        headings = {"date": "Date", "type": "Type", "category": "Category",
                    "description": "Description", "amount": "Amount (₹)"}
        widths = {"date": 110, "type": 100, "category": 150, "description": 360, "amount": 130}
        for column in columns:
            table.heading(column, text=headings[column])
            table.column(column, width=widths[column], anchor="e" if column == "amount" else "w")
        for row in sorted(self.transactions,
                          key=lambda item: datetime.strptime(item["date"], tracker.DATE_FORMAT),
                          reverse=True):
            table.insert("", "end", values=(row["date"], row["type"], row["category"],
                                              row["description"], f"₹{row['amount']:,.2f}"),
                         tags=(row["type"].lower(),))
        table.tag_configure("income", foreground=COLORS["green"])
        table.tag_configure("expense", foreground=COLORS["red"])
        scrollbar = ttk.Scrollbar(panel, orient="vertical", command=table.yview)
        table.configure(yscrollcommand=scrollbar.set)
        table.pack(side="left", fill="both", expand=True, padx=(12, 0), pady=12)
        scrollbar.pack(side="right", fill="y", padx=(0, 12), pady=12)

    def _build_analytics_page(self):
        self._page_header("Analytics", "Understand your spending patterns over time.")
        charts = tk.Frame(self.content, bg=COLORS["background"])
        charts.pack(fill="both", expand=True, padx=28, pady=(0, 12))
        category_panel = self._panel(charts, "Category-wise expenses", "Expense totals by category")
        category_panel.pack(side="left", fill="both", expand=True, padx=(0, 8))
        monthly_panel = self._panel(charts, "Monthly income and expenses", "Compare cash flow month by month")
        monthly_panel.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self._draw_category_chart(category_panel)
        self._draw_monthly_chart(monthly_panel)
        monthly_summary = self._panel(self.content, "Monthly analysis", "Income, expenses and balance calculated with Pandas")
        monthly_summary.pack(fill="both", expand=True, padx=28, pady=(0, 22))
        self._monthly_table(monthly_summary)
        save_button = tk.Button(monthly_summary, text="Save chart images", command=self.make_charts,
                                bg=COLORS["primary"], fg="white", activebackground=COLORS["primary_dark"],
                                activeforeground="white", relief="flat", padx=14, pady=8,
                                font=("Segoe UI", 9, "bold"), cursor="hand2")
        save_button.pack(anchor="e", padx=12, pady=(0, 10))

    def make_charts(self):
        """Save the backend's category and monthly expense charts to charts/."""
        if not any(row["type"] == "Expense" for row in self.transactions):
            messagebox.showinfo("No expense data", "Add an expense before saving chart images.", parent=self.root)
            return
        tracker.generate_charts(self.transactions)
        messagebox.showinfo("Charts saved", "Updated chart images are in the charts folder.", parent=self.root)


def main():
    root = tk.Tk()
    ExpenseTrackerWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
