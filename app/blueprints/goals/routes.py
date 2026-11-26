"""Savings goals and their contribution histories."""

from datetime import date

from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.blueprints.goals import goals_bp
from app.extensions import db
from app.forms import ContributionForm, GoalForm
from app.models import GoalContribution, SavingsGoal


def _owned_goal(goal_id):
    return db.session.scalar(db.select(SavingsGoal).where(
        SavingsGoal.id == goal_id, SavingsGoal.user_id == current_user.id
    ))


@goals_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    form = GoalForm()
    if form.validate_on_submit():
        goal = SavingsGoal(user_id=current_user.id, name=form.name.data.strip(),
                           target_amount=form.target_amount.data, deadline=form.deadline.data)
        db.session.add(goal)
        db.session.commit()
        flash("Savings goal created.", "success")
        return redirect(url_for("goals.index"))
    goals = db.session.scalars(db.select(SavingsGoal).where(
        SavingsGoal.user_id == current_user.id
    ).order_by(SavingsGoal.created_at.desc())).all()
    return render_template("goals/index.html", form=form, goals=goals)


@goals_bp.post("/<int:goal_id>/contribute")
@login_required
def contribute(goal_id):
    goal = _owned_goal(goal_id)
    if goal is None:
        return render_template("errors/404.html"), 404
    form = ContributionForm()
    if form.validate_on_submit():
        contribution = GoalContribution(goal_id=goal.id, amount=form.amount.data,
                                         note=(form.note.data or "").strip(), date=form.date.data)
        db.session.add(contribution)
        db.session.commit()
        flash("Savings contribution added.", "success")
    else:
        flash("Enter a valid positive contribution and date.", "error")
    return redirect(url_for("goals.index"))


@goals_bp.post("/<int:goal_id>/delete")
@login_required
def delete(goal_id):
    goal = _owned_goal(goal_id)
    if goal is None:
        return render_template("errors/404.html"), 404
    db.session.delete(goal)
    db.session.commit()
    flash("Savings goal deleted.", "success")
    return redirect(url_for("goals.index"))
