"""Routes for configurable release rules and Custom Rule Builder."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, url_for

from database.db import get_db
from models import release_model, rule_model
from rules.default_rules import ensure_default_rules
from rules.rule_validator import validate_rule_payload
from utils.constants import RULE_CATEGORIES, RULE_METRICS, RULE_OPERATORS

rule_bp = Blueprint("rules", __name__, url_prefix="/rules")


@rule_bp.route("/")
def list_rules():
    """List all global and release-specific readiness gate rules."""
    conn = get_db()
    ensure_default_rules(conn)
    rules = rule_model.list_rules(conn)
    releases = release_model.list_releases(conn)
    return render_template(
        "rules/rules.html",
        rules=rules,
        releases=releases,
        metrics_catalog=RULE_METRICS,
    )


@rule_bp.route("/create", methods=["GET", "POST"])
def create_rule():
    """Create a custom release readiness rule via the Custom Rule Builder."""
    conn = get_db()
    releases = release_model.list_releases(conn)
    if request.method == "POST":
        ok, err, cleaned = validate_rule_payload(request.form.to_dict())
        if not ok:
            flash(err, "danger")
        else:
            rule_model.create_rule(conn, **cleaned)
            flash(f"Rule '{cleaned['name']}' created.", "success")
            return redirect(url_for("rules.list_rules"))

    return render_template(
        "rules/create_rule.html",
        releases=releases,
        categories=RULE_CATEGORIES,
        metrics=RULE_METRICS,
        operators=RULE_OPERATORS,
    )


@rule_bp.route("/<int:rule_id>/edit", methods=["GET", "POST"])
def edit_rule(rule_id: int):
    """Edit an existing readiness rule."""
    conn = get_db()
    rule = rule_model.get_rule_by_id(conn, rule_id)
    if not rule:
        flash("Rule not found.", "warning")
        return redirect(url_for("rules.list_rules"))

    releases = release_model.list_releases(conn)
    if request.method == "POST":
        payload = request.form.to_dict()
        payload["rule_key"] = rule["rule_key"]
        if "is_active" not in payload:
            payload["is_active"] = 0
        ok, err, cleaned = validate_rule_payload(payload)
        if not ok:
            flash(err, "danger")
        else:
            rule_model.update_rule(
                conn,
                rule_id=rule_id,
                name=cleaned["name"],
                category=cleaned["category"],
                metric=cleaned["metric"],
                operator=cleaned["operator"],
                threshold_value=cleaned["threshold_value"],
                weight=cleaned["weight"],
                is_blocker=cleaned["is_blocker"],
                is_active=cleaned["is_active"],
                description=cleaned["description"],
                release_id=cleaned["release_id"],
            )
            flash(f"Rule '{cleaned['name']}' updated.", "success")
            return redirect(url_for("rules.list_rules"))

    return render_template(
        "rules/edit_rule.html",
        rule=rule,
        releases=releases,
        categories=RULE_CATEGORIES,
        metrics=RULE_METRICS,
        operators=RULE_OPERATORS,
    )


@rule_bp.route("/<int:rule_id>/toggle", methods=["POST"])
def toggle_rule(rule_id: int):
    """Enable or disable a release rule."""
    conn = get_db()
    state = rule_model.toggle_rule_active(conn, rule_id)
    if state is None:
        flash("Rule not found.", "warning")
    else:
        flash("Rule enabled." if state else "Rule disabled.", "success")
    return redirect(url_for("rules.list_rules"))


@rule_bp.route("/<int:rule_id>/delete", methods=["POST"])
def delete_rule(rule_id: int):
    """Delete a release rule."""
    conn = get_db()
    rule_model.delete_rule(conn, rule_id)
    flash("Rule deleted.", "success")
    return redirect(url_for("rules.list_rules"))
