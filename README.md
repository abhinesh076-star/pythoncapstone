<<<<<<< HEAD
# SpendWise — Personal Expense Tracker

## Project description

SpendWise is a local Flask web application for tracking personal income, spending, budgets, and savings goals. It upgrades a beginner-friendly Python transaction tracker into a responsive dashboard while keeping the code modular enough to explain in a B.Tech CSE viva. Financial records are stored in a local SQLite database.

## Problem statement

Recording day-to-day money activity in scattered notes makes it difficult to see where money goes, keep a monthly limit, and stay on track with savings. SpendWise brings those records and summaries into one private local application.

## Project objectives

- Record and organize personal income and expenses.
- Summarize money by month and category.
- Set budgets and receive threshold alerts.
- Track savings targets and contribution history.
- Practice Python functions, modules, validation, dates, files, and database relationships.

## Features

- Account registration, sign-in, sign-out, and hashed passwords
- Login-protected pages and user-scoped records
- Overview cards for income, expenses, balance, monthly totals, savings goals, and budgets
- Add, edit, delete, search, and filter transactions
- Payment method and date on every transaction
- Overall and category-specific monthly budgets with 80% and 100% alerts
- Savings goals, positive contributions, deadlines, and contribution history
- Category doughnut and comparison charts, monthly income/expense bars, and daily trend line
- Transaction calendar with income and expense colors
- Date-filterable CSV export
- Light/dark theme toggle and responsive sidebar
- Original command-line and Tkinter applications remain in `main.py` and `gui.py`

## Technology stack

- Python 3, Flask, Flask-SQLAlchemy, Flask-Login, Flask-WTF, Werkzeug
- SQLite with SQLAlchemy models and `Decimal` monetary columns
- HTML, custom responsive CSS, JavaScript, Font Awesome
- Chart.js and FullCalendar for browser charts and calendar
- Python `datetime` and `csv` modules

Chart.js, FullCalendar, Font Awesome, and web fonts are loaded from public CDNs, so those visual resources need an internet connection in the browser. The application server and database run locally; transaction data is not sent to those CDNs.

## Project structure

```text
Personal expense tracker/
├── app/
│   ├── __init__.py             # Flask app factory, extensions, blueprints
│   ├── extensions.py           # Database, login, and CSRF objects
│   ├── models.py               # User, transaction, budget, goal, alert tables
│   ├── forms.py                # Server-side form validation
│   ├── services.py             # Totals, budget progress, and alert rules
│   ├── blueprints/             # Auth, dashboard, transactions, budgets, goals,
│   │                            # analytics, calendar, and CSV report routes
│   ├── templates/              # Jinja HTML pages
│   └── static/                  # CSS and JavaScript
├── instance/                    # Local SQLite database is created here
├── tests/                       # Isolated feature tests with temporary databases
├── charts/                      # Retained for the existing Python chart workflow
├── main.py                      # Original CLI version, preserved
├── gui.py                       # Original Tkinter version, preserved
├── expenses.csv                 # Original CSV data, preserved
├── config.py
├── run.py
├── requirements.txt
├── requirements-legacy.txt  # Optional dependencies for original CLI/Tkinter apps
├── .env.example
└── README.md
```

The `cse103-lab-LAB3` and `expensetracker` folders that were already in the workspace are separate work and were left untouched.

## Installation requirements

Install Python 3.10 or newer. In VS Code, open a terminal in the project folder and create an isolated environment before installing the Flask dependencies:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Make a local environment file by copying the example, then set a persistent random session secret (recommended):

```powershell
Copy-Item .env.example .env
$secret = (& python -c "import secrets; print(secrets.token_hex(32))")
```

Paste the printed value into `.env` after `SECRET_KEY=` so it stays the same next time. The app creates an ephemeral random secret if `SECRET_KEY` is unset or still has the example placeholder; sessions then end when the server restarts. Do not commit `.env` files or secrets.

The Flask web app does not need Pandas or Matplotlib. To run the preserved command-line or Tkinter version from this virtual environment, install its earlier chart dependencies too:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-legacy.txt
```

## How to run

From the project folder:

```powershell
.\.venv\Scripts\python.exe run.py
```

Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in a browser and create an account. Stop the local server with `Ctrl+C`. The original applications are still available with `py main.py` or `py gui.py`.

## Publish online (GitHub + Render)

The app uses SQLite locally. Free Render web services have an ephemeral filesystem, so a SQLite database stored there can disappear after a restart or redeploy. For an online demo with persistent data, use a hosted PostgreSQL database such as Neon and provide its connection string through `DATABASE_URL`. The app accepts PostgreSQL URLs and uses the `psycopg` driver. Render free services may sleep when idle; the first request after sleep can take about a minute. Review the hosting provider's current plan limits before using it for real financial records.

Before uploading, the `.gitignore` excludes the local `expenses.csv`, the SQLite database, `.env`, generated chart images, the virtual environment, and the two unrelated folders that were already alongside this project. Stage only the intended project files:

```powershell
git init
git add app config.py run.py requirements.txt requirements-legacy.txt README.md .env.example .gitignore tests main.py gui.py charts/.gitkeep
git status --short
```

Check the status output before committing. It should not include `expenses.csv`, `.env`, anything under `instance/`, `.venv/`, `cse103-lab-LAB3/`, or `expensetracker/`. Then create an empty GitHub repository (do not initialize it with a second README), and push:

```powershell
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/SpendWise.git
git commit -m "Prepare SpendWise for deployment"
git push -u origin main
```

On Render, create a **Web Service** and connect that GitHub repository. Set:

- **Build command:** `pip install -r requirements.txt`
- **Start command:** `gunicorn run:app --bind 0.0.0.0:$PORT`
- **Environment variables:** `SECRET_KEY` (generate a new random value), `DATABASE_URL` (your hosted PostgreSQL connection string), and `APP_ENV=production`

Keep the database URL and secret in Render's Environment settings; never paste them into source files or GitHub. After the deploy succeeds, open the Render URL and create a new account for the demo. The local CSV is intentionally excluded from GitHub, so the online app starts with a clean database; enter demo transactions there manually. Avoid using real financial records in a public capstone demo.

## Database explanation

Flask-SQLAlchemy creates `instance/spendwise.db` the first time `run.py` starts. The models are `User`, `Transaction`, `Budget`, `SavingsGoal`, `GoalContribution`, and `Alert`. Each financial record is linked to its owner with a foreign key; routes filter by the signed-in user's ID. Amounts use SQL `NUMERIC(12, 2)` columns instead of binary floating-point storage. Passwords are hashed with Werkzeug. Flask-WTF checks CSRF tokens on form submissions.

The app calls SQLAlchemy `create_all()`, which creates missing tables without deleting database rows. It is not a schema migration tool; if a future version changes existing columns, use a migration before upgrading. The previous root `expenses.csv` is left as-is and is not imported automatically. After creating an account, a user can explicitly choose **Import expenses.csv** on the Transactions page. Valid rows are imported once into that account; the CSV is not modified. The web app also exports the logged-in user's transactions to CSV. This avoids assigning old records to an account without the user's choice.

## Basic usage

1. Create an account and sign in.
2. Add an income or expense from the Transactions page.
3. Set an overall or category budget for a `YYYY-MM` month.
4. Create a savings goal and add contributions as you save.
5. Use Analytics or Calendar to explore your records.
6. Filter transactions by type, category, dates, or search text; export the matching date range as CSV.

## Screenshots

Run the application and capture the Overview, Analytics, and Calendar pages here for a college project report.

## Python concepts used

- **Variables and functions:** routes call small helpers for totals and budget checks.
- **Conditions and loops:** templates and services decide how to show types, categories, and thresholds.
- **Lists and dictionaries:** form choices and chart API data use familiar Python collections.
- **Modules:** app features are split into blueprints and service/model files.
- **Date and CSV handling:** `datetime` validates and filters dates; the `csv` module creates exports.
- **Database relations:** SQLAlchemy models connect each record to its user and goals.
- **Exception-safe validation:** Flask-WTF validates user input before database writes.

## Tests

Run the feature suite with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests create a temporary database and cover registration, login, invalid login, transaction create/edit/delete, totals, budget alerts, savings contributions, CSV export, and user data isolation.

## Future improvements

- Add a formal migration history with Flask-Migrate.
- Add automated accessibility checks and browser-level UI tests.
- Support import of a chosen legacy CSV after a user reviews its rows.
- Add recurring transactions, configurable currency, and downloadable monthly summaries.
- Serve the front-end libraries locally for offline use.
=======
# pythoncapstone
>>>>>>> f9bbfb71269b6f70b21d61c1322ae28bff3a6df5
