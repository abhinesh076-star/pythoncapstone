"""Registration, login, and logout pages."""

from flask import flash, redirect, render_template, url_for
from flask_login import current_user, login_user, logout_user

from app.blueprints.auth import auth_bp
from app.extensions import db
from app.forms import LoginForm, RegistrationForm
from app.models import User


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(name=form.name.data.strip(), email=form.email.data.strip().lower())
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Your account is ready. Welcome to SpendWise!", "success")
        return redirect(url_for("dashboard.home"))
    return render_template("auth/register.html", form=form)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.home"))
    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = db.session.scalar(db.select(User).where(db.func.lower(User.email) == email))
        if user and user.check_password(form.password.data):
            login_user(user)
            flash("You are signed in.", "success")
            return redirect(url_for("dashboard.home"))
        flash("Email or password was not recognized.", "error")
    return render_template("auth/login.html", form=form)


@auth_bp.post("/logout")
def logout():
    logout_user()
    flash("You have signed out.", "success")
    return redirect(url_for("auth.login"))
