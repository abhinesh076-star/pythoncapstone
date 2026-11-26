"""Small Flask-WTF forms keep browser input validation in one place."""

from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import DateField, DecimalField, PasswordField, SelectField, StringField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange, Optional, Regexp, ValidationError

from app.extensions import db
from app.models import User


MAX_AMOUNT = Decimal("9999999999.99")
CATEGORIES = ["Food", "Transport", "Shopping", "Education", "Entertainment",
              "Bills", "Healthcare", "Housing", "Travel", "Salary", "Allowance", "Business", "Other"]
PAYMENT_METHODS = ["Cash", "UPI", "Debit card", "Credit card", "Bank transfer", "Other"]


class RegistrationForm(FlaskForm):
    name = StringField("Your name", validators=[DataRequired(), Length(min=2, max=80)])
    email = StringField("Email address", validators=[DataRequired(), Email(), Length(max=255)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8, max=128)])
    confirm_password = PasswordField("Confirm password", validators=[
        DataRequired(), EqualTo("password", message="Passwords must match.")
    ])
    submit = SubmitField("Create account")

    def validate_email(self, field):
        existing = db.session.scalar(db.select(User).where(db.func.lower(User.email) == field.data.lower()))
        if existing:
            raise ValidationError("An account with this email already exists.")


class LoginForm(FlaskForm):
    email = StringField("Email address", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign in")


class TransactionForm(FlaskForm):
    type = SelectField("Type", choices=[("Expense", "Expense"), ("Income", "Income")], validators=[DataRequired()])
    amount = DecimalField("Amount (₹)", places=2, validators=[DataRequired(), NumberRange(min=Decimal("0.01"), max=MAX_AMOUNT)])
    category = SelectField("Category", choices=[(item, item) for item in CATEGORIES], validators=[DataRequired()])
    description = StringField("Description", validators=[DataRequired(), Length(max=240)])
    date = DateField("Date", format="%Y-%m-%d", validators=[DataRequired()])
    payment_method = SelectField("Payment method", choices=[(item, item) for item in PAYMENT_METHODS], validators=[DataRequired()])
    submit = SubmitField("Save transaction")


class BudgetForm(FlaskForm):
    month = StringField("Month (YYYY-MM)", validators=[DataRequired(), Regexp(
        r"^\d{4}-(0[1-9]|1[0-2])$", message="Enter the month as YYYY-MM."
    )])
    category = SelectField("Budget type", choices=[("Overall", "Overall monthly budget")] +
                           [(item, f"{item} budget") for item in CATEGORIES], validators=[DataRequired()])
    amount = DecimalField("Budget amount (₹)", places=2, validators=[DataRequired(), NumberRange(min=Decimal("0.01"), max=MAX_AMOUNT)])
    submit = SubmitField("Save budget")


class GoalForm(FlaskForm):
    name = StringField("Goal name", validators=[DataRequired(), Length(min=2, max=100)])
    target_amount = DecimalField("Target amount (₹)", places=2,
                                 validators=[DataRequired(), NumberRange(min=Decimal("0.01"), max=MAX_AMOUNT)])
    deadline = DateField("Target date", format="%Y-%m-%d", validators=[Optional()])
    submit = SubmitField("Create goal")


class ContributionForm(FlaskForm):
    amount = DecimalField("Contribution (₹)", places=2,
                          validators=[DataRequired(), NumberRange(min=Decimal("0.01"), max=MAX_AMOUNT)])
    note = StringField("Note", validators=[Optional(), Length(max=200)])
    date = DateField("Date", format="%Y-%m-%d", validators=[DataRequired()])
    submit = SubmitField("Add contribution")
