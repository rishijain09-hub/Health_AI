from flask import Blueprint, request, jsonify, session, current_app
from db import db, Prediction
import os
import pickle
import numpy as np

predict_bp = Blueprint('predict', __name__)


# ── Helper: load model from disk ─────────────────────────
def load_model(name):
    """Load a pickled scikit-learn model by filename."""
    path = os.path.join(current_app.config['MODELS_DIR'], name)
    if not os.path.exists(path):
        return None
    with open(path, 'rb') as f:
        return pickle.load(f)


# ── Helper: determine risk level ─────────────────────────
def risk_level(score):
    if score >= 60:
        return 'High'
    elif score >= 35:
        return 'Medium'
    return 'Low'


# ── Helper: build recommendations ────────────────────────
def get_recommendations(diabetes_risk, heart_risk, bmi, glucose):
    recs = []

    if diabetes_risk > 50:
        recs.append('Reduce refined carbohydrates and sugary drinks.')
        recs.append('Check fasting blood glucose every 2 weeks.')
    if heart_risk > 50:
        recs.append('Limit saturated fats and sodium intake.')
        recs.append('Get an ECG check-up with your cardiologist.')
    if bmi > 27:
        recs.append('Target a healthy BMI (18.5–24.9) through diet & exercise.')
    if glucose > 140:
        recs.append('Consult a doctor about pre-diabetes screening.')

    # General advice always included
    recs += [
        '30 minutes of moderate cardio exercise, 5 days a week.',
        'Sleep 7–8 hours per night and manage stress levels.',
    ]
    return recs[:5]   # return up to 5 tips


# ── POST /api/predict/run ─────────────────────────────────
@predict_bp.route('/run', methods=['POST'])
def run_prediction():
    data = request.get_json()

    # ── Validate required inputs ──
    required = ['age', 'glucose', 'blood_pressure', 'bmi']
    missing  = [f for f in required if data.get(f) is None]
    if missing:
        return jsonify({'error': f'Missing fields: {", ".join(missing)}'}), 400

    # ── Parse inputs ──
    age            = float(data.get('age', 0))
    glucose        = float(data.get('glucose', 0))
    blood_pressure = float(data.get('blood_pressure', 0))
    skin_thickness = float(data.get('skin_thickness', 0))
    insulin        = float(data.get('insulin', 0))
    bmi            = float(data.get('bmi', 0))
    dpf            = float(data.get('dpf', 0.5))
    pregnancies    = float(data.get('pregnancies', 0))
    cholesterol    = float(data.get('cholesterol', 180))

    # ── Diabetes prediction ──
    diabetes_model = load_model('diabetes_model.pkl')
    if diabetes_model:
        diabetes_features = np.array([[
            pregnancies, glucose, blood_pressure,
            skin_thickness, insulin, bmi, dpf, age
        ]])
        diabetes_prob = diabetes_model.predict_proba(diabetes_features)[0][1]
        diabetes_risk = round(diabetes_prob * 100, 1)
    else:
        # Fallback formula when model file is not yet trained
        diabetes_risk = round(
            min(95, (glucose / 300) * 55 + (bmi / 60) * 25 + (age / 120) * 15 + (dpf * 5)),
            1
        )

    # ── Heart disease prediction ──
    heart_model = load_model('heart_model.pkl')
    if heart_model:
        heart_features = np.array([[
            age, 1 if data.get('gender') == 'male' else 0,
            cholesterol, blood_pressure, 0
        ]])
        heart_prob = heart_model.predict_proba(heart_features)[0][1]
        heart_risk = round(heart_prob * 100, 1)
    else:
        # Fallback formula
        heart_risk = round(
            min(90, (blood_pressure / 200) * 45 + (cholesterol / 400) * 30 + (age / 120) * 20),
            1
        )

    overall_risk = round((diabetes_risk + heart_risk) / 2, 1)
    level        = risk_level(overall_risk)

    # ── Save to DB (if user is logged in) ──
    user_id = session.get('user_id')
    if user_id:
        record = Prediction(
            user_id        = user_id,
            age            = int(age),
            gender         = data.get('gender', 'unknown'),
            pregnancies    = int(pregnancies),
            glucose        = glucose,
            blood_pressure = blood_pressure,
            skin_thickness = skin_thickness,
            insulin        = insulin,
            bmi            = bmi,
            dpf            = dpf,
            cholesterol    = cholesterol,
            resting_ecg    = data.get('resting_ecg', 'Normal'),
            conditions     = data.get('conditions', 'None'),
            diabetes_risk  = diabetes_risk,
            heart_risk     = heart_risk,
            overall_risk   = overall_risk,
            risk_level     = level,
        )
        db.session.add(record)
        db.session.commit()

    return jsonify({
        'diabetes_risk':   diabetes_risk,
        'heart_risk':      heart_risk,
        'overall_risk':    overall_risk,
        'risk_level':      level,
        'recommendations': get_recommendations(diabetes_risk, heart_risk, bmi, glucose),
        'saved':           user_id is not None
    }), 200


# ── GET /api/predict/history ──────────────────────────────
@predict_bp.route('/history', methods=['GET'])
def history():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Not authenticated'}), 401

    records = (
        Prediction.query
        .filter_by(user_id=user_id)
        .order_by(Prediction.created_at.desc())
        .limit(20)
        .all()
    )
    return jsonify({'history': [r.to_dict() for r in records]}), 200


# ── GET /api/predict/all  (admin only) ───────────────────
@predict_bp.route('/all', methods=['GET'])
def all_predictions():
    if session.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403

    page     = request.args.get('page',  1,  type=int)
    per_page = request.args.get('limit', 20, type=int)

    paginated = (
        Prediction.query
        .order_by(Prediction.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return jsonify({
        'total':       paginated.total,
        'page':        paginated.page,
        'pages':       paginated.pages,
        'predictions': [r.to_dict() for r in paginated.items]
    }), 200
