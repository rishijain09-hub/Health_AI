from flask import Blueprint, request, jsonify, session
from db import db, Appointment

appointments_bp = Blueprint('appointments', __name__)


# ── POST /api/appointments/book ───────────────────────────
@appointments_bp.route('/book', methods=['POST'])
def book():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Login required'}), 401

    data = request.get_json()
    if not data.get('doctor_name') or not data.get('appointment_dt'):
        return jsonify({'error': 'Doctor name and date are required'}), 400

    appt = Appointment(
        user_id        = user_id,
        prediction_id  = data.get('prediction_id'),
        doctor_name    = data['doctor_name'],
        specialization = data.get('specialization', 'General Physician'),
        appointment_dt = data['appointment_dt'],
        notes          = data.get('notes', ''),
    )
    db.session.add(appt)
    db.session.commit()
    return jsonify({'message': 'Appointment booked', 'id': appt.id}), 201


# ── GET /api/appointments/my ───────────────────────────────
@appointments_bp.route('/my', methods=['GET'])
def my_appointments():
    user_id = session.get('user_id')
    if not user_id:
        return jsonify({'error': 'Login required'}), 401

    apts = (Appointment.query
            .filter_by(user_id=user_id)
            .order_by(Appointment.appointment_dt)
            .all())
    return jsonify({'appointments': [{
        'id':             a.id,
        'doctor_name':    a.doctor_name,
        'specialization': a.specialization,
        'appointment_dt': str(a.appointment_dt),
        'notes':          a.notes,
        'status':         a.status,
    } for a in apts]}), 200
