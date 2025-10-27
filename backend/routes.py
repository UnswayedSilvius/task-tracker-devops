# routes.py
from flask import Blueprint, request, jsonify, current_app
from db import db
from models import Expense
from dateutil import parser
from datetime import datetime, date
from sqlalchemy import func

bp = Blueprint("api", __name__)

# Helper to parse date from input (accepts ISO or YYYY-MM-DD)
def parse_date(s):
    if not s:
        return date.today()
    if isinstance(s, date):
        return s
    return parser.parse(s).date()

@bp.route("/expenses", methods=["GET"])
def list_expenses():
    # optional filters: start, end, category
    q = Expense.query
    start = request.args.get("start")
    end = request.args.get("end")
    category = request.args.get("category")
    if start:
        q = q.filter(Expense.date >= parse_date(start))
    if end:
        q = q.filter(Expense.date <= parse_date(end))
    if category:
        q = q.filter(Expense.category == category)
    q = q.order_by(Expense.date.desc())
    return jsonify([e.to_dict() for e in q.all()])

@bp.route("/expenses", methods=["POST"])
def create_expense():
    data = request.get_json() or {}
    title = data.get("title")
    amount = data.get("amount")
    if title is None or amount is None:
        return jsonify({"error": "title and amount are required"}), 400
    try:
        amount = float(amount)
    except:
        return jsonify({"error": "amount must be numeric"}), 400
    category = data.get("category", "Others")
    d = parse_date(data.get("date"))
    exp = Expense(title=title, amount=amount, category=category, date=d)
    db.session.add(exp)
    db.session.commit()
    return jsonify(exp.to_dict()), 201

@bp.route("/expenses/<int:id>", methods=["PATCH", "PUT"])
def update_expense(id):
    exp = Expense.query.get_or_404(id)
    data = request.get_json() or {}
    if "title" in data:
        exp.title = data["title"]
    if "amount" in data:
        try:
            exp.amount = float(data["amount"])
        except:
            return jsonify({"error": "amount must be numeric"}), 400
    if "category" in data:
        exp.category = data["category"]
    if "date" in data:
        exp.date = parse_date(data["date"])
    db.session.commit()
    return jsonify(exp.to_dict())

@bp.route("/expenses/<int:id>", methods=["DELETE"])
def delete_expense(id):
    exp = Expense.query.get_or_404(id)
    db.session.delete(exp)
    db.session.commit()
    return jsonify({"message": "deleted"})

# Analytics endpoints

@bp.route("/analytics/summary", methods=["GET"])
def summary():
    # total, count, average for optional date range
    q = Expense.query
    start = request.args.get("start")
    end = request.args.get("end")
    if start:
        q = q.filter(Expense.date >= parse_date(start))
    if end:
        q = q.filter(Expense.date <= parse_date(end))

    total = q.with_entities(func.coalesce(func.sum(Expense.amount), 0.0)).scalar()
    count = q.with_entities(func.count(Expense.id)).scalar()
    avg = float(total / count) if count else 0.0

    return jsonify({
        "total": float(total),
        "count": count,
        "average": float(avg)
    })

@bp.route("/analytics/category", methods=["GET"])
def category_breakdown():
    # returns list of {"category": "Food", "total": 123.45}
    q = db.session.query(Expense.category, func.coalesce(func.sum(Expense.amount), 0.0).label("total")) \
        .group_by(Expense.category).order_by(func.sum(Expense.amount).desc())
    data = [{"category": row[0], "total": float(row[1])} for row in q.all()]
    return jsonify(data)

@bp.route("/analytics/monthly", methods=["GET"])
def monthly_breakdown():
    # returns list of {"year":2025, "month":5, "total": 123.45}
    q = db.session.query(func.date_trunc("month", Expense.date).label("month"), func.coalesce(func.sum(Expense.amount),0.0).label("total")) \
        .group_by("month").order_by("month")
    result = []
    for row in q.all():
        month_dt = row[0]  # a datetime
        result.append({
            "month": month_dt.strftime("%Y-%m"),
            "total": float(row[1])
        })
    return jsonify(result)
