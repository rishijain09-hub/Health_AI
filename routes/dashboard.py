from flask import Blueprint, jsonify, session
from db import db, Prediction, User
from sqlalchemy import func, extract
from datetime import datetime, timedelta

dashboard_bp = Blueprint('dashboard', __name__)


def require_admin():
    if session.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    return None


# ── GET /api/dashboard/stats ──────────────────────────────
@dashboard_bp.route('/stats', methods=['GET'])
def stats():
    err = require_admin()
    if err: return err

    total     = Prediction.query.count()
    high_risk = Prediction.query.filter_by(risk_level='High').count()
    med_risk  = Prediction.query.filter_by(risk_level='Medium').count()
    low_risk  = Prediction.query.filter_by(risk_level='Low').count()

    avg_overall  = db.session.query(func.avg(Prediction.overall_risk)).scalar()  or 0
    avg_diabetes = db.session.query(func.avg(Prediction.diabetes_risk)).scalar() or 0
    avg_heart    = db.session.query(func.avg(Prediction.heart_risk)).scalar()    or 0

    # New patients this month
    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)
    new_this_month = (
        Prediction.query
        .filter(Prediction.created_at >= month_start)
        .count()
    )

    return jsonify({
        'total_patients':  total,
        'high_risk':       high_risk,
        'medium_risk':     med_risk,
        'low_risk':        low_risk,
        'avg_overall':     round(float(avg_overall),  1),
        'avg_diabetes':    round(float(avg_diabetes), 1),
        'avg_heart':       round(float(avg_heart),    1),
        'new_this_month':  new_this_month,
    }), 200


# ── GET /api/dashboard/trends ─────────────────────────────
# Returns monthly average risk scores for the last 6 months
@dashboard_bp.route('/trends', methods=['GET'])
def trends():
    err = require_admin()
    if err: return err

    results = []
    for i in range(5, -1, -1):
        target = datetime.utcnow() - timedelta(days=30 * i)
        month  = target.month
        year   = target.year

        row = (
            db.session.query(
                func.avg(Prediction.diabetes_risk).label('diabetes'),
                func.avg(Prediction.heart_risk).label('heart')
            )
            .filter(
                extract('month', Prediction.created_at) == month,
                extract('year',  Prediction.created_at) == year
            )
            .one()
        )
        results.append({
            'month':    target.strftime('%b'),
            'diabetes': round(float(row.diabetes or 0), 1),
            'heart':    round(float(row.heart    or 0), 1),
        })

    return jsonify({'trends': results}), 200


# ── GET /api/dashboard/age-risk ───────────────────────────
# Returns age vs overall risk for scatter plot
@dashboard_bp.route('/age-risk', methods=['GET'])
def age_risk():
    err = require_admin()
    if err: return err

    rows = (
        db.session.query(Prediction.age, Prediction.overall_risk)
        .order_by(Prediction.created_at.desc())
        .limit(100)
        .all()
    )
    return jsonify({
        'data': [{'age': r.age, 'risk': r.overall_risk} for r in rows]
    }), 200


# ── GET /api/dashboard/distribution ──────────────────────
@dashboard_bp.route('/distribution', methods=['GET'])
def distribution():
    err = require_admin()
    if err: return err

    total = Prediction.query.count() or 1
    high  = Prediction.query.filter_by(risk_level='High').count()
    med   = Prediction.query.filter_by(risk_level='Medium').count()
    low   = Prediction.query.filter_by(risk_level='Low').count()

    return jsonify({
        'labels': ['Low Risk', 'Medium Risk', 'High Risk'],
        'values': [
            round(low  / total * 100, 1),
            round(med  / total * 100, 1),
            round(high / total * 100, 1),
        ]
    }), 200
