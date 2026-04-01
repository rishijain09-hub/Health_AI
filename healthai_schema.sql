-- ╔══════════════════════════════════════════════════════════════╗
-- ║         HealthAI — MySQL Database Schema                    ║
-- ║         AI-Powered Health Risk Prediction System            ║
-- ╚══════════════════════════════════════════════════════════════╝
--
-- How to use:
--   1. Open MySQL Workbench or terminal
--   2. Run:  mysql -u root -p < healthai_schema.sql
--   OR paste this file directly into MySQL Workbench and execute
--
-- Tables created:
--   users          → patients and admins
--   predictions    → ML prediction results per patient
--   recommendations→ health tips linked to each prediction
--   appointments   → patient doctor appointments
--   audit_log      → tracks all key actions (admin use)
-- ──────────────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS healthai_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE healthai_db;

CREATE TABLE IF NOT EXISTS users (
    id             INT            UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name           VARCHAR(120)   NOT NULL,
    email          VARCHAR(180)   NOT NULL,
    password_hash  VARCHAR(256)   NOT NULL,
    role           ENUM('patient','admin') NOT NULL DEFAULT 'patient',
    gender         ENUM('male','female','other'),
    date_of_birth  DATE,
    phone          VARCHAR(20),
    address        TEXT,
    is_active      TINYINT(1)     NOT NULL DEFAULT 1,
    created_at     DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP
                                  ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uq_users_email UNIQUE (email)
);

CREATE INDEX idx_users_email  ON users (email);
CREATE INDEX idx_users_role   ON users (role);

CREATE TABLE IF NOT EXISTS predictions (
    id               INT      UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id          INT      UNSIGNED NOT NULL,
    age              TINYINT  UNSIGNED,
    gender           ENUM('male','female','other'),
    pregnancies      TINYINT  UNSIGNED DEFAULT 0,
    glucose          FLOAT    COMMENT 'mg/dL',
    blood_pressure   FLOAT    COMMENT 'mm Hg',
    skin_thickness   FLOAT    COMMENT 'mm',
    insulin          FLOAT    COMMENT 'mu U/ml',
    bmi              FLOAT    COMMENT 'kg/m2',
    dpf              FLOAT    COMMENT 'Diabetes Pedigree Function',
    cholesterol      FLOAT    COMMENT 'mg/dL',
    resting_ecg      VARCHAR(60),
    conditions       VARCHAR(120),
    diabetes_risk    FLOAT,
    heart_risk       FLOAT,
    overall_risk     FLOAT,
    risk_level       ENUM('Low','Medium','High') NOT NULL,
    model_version    VARCHAR(20) DEFAULT '1.0',
    created_at       DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_predictions_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE INDEX idx_pred_user_id    ON predictions (user_id);
CREATE INDEX idx_pred_risk_level ON predictions (risk_level);
CREATE INDEX idx_pred_created    ON predictions (created_at);

CREATE TABLE IF NOT EXISTS recommendations (
    id             INT      UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    prediction_id  INT      UNSIGNED NOT NULL,
    category       ENUM('Diet','Exercise','Monitor','Lifestyle','Medical') NOT NULL DEFAULT 'Lifestyle',
    tip            TEXT     NOT NULL,
    priority       TINYINT  UNSIGNED DEFAULT 1,
    created_at     DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_recs_prediction
        FOREIGN KEY (prediction_id) REFERENCES predictions (id)
        ON DELETE CASCADE ON UPDATE CASCADE
);

CREATE INDEX idx_recs_prediction ON recommendations (prediction_id);

CREATE TABLE IF NOT EXISTS appointments (
    id              INT      UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id         INT      UNSIGNED NOT NULL,
    prediction_id   INT      UNSIGNED,
    doctor_name     VARCHAR(120),
    specialization  VARCHAR(80),
    appointment_dt  DATETIME NOT NULL,
    notes           TEXT,
    status          ENUM('Scheduled','Completed','Cancelled') NOT NULL DEFAULT 'Scheduled',
    created_at      DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_appt_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE CASCADE ON UPDATE CASCADE,
    CONSTRAINT fk_appt_prediction
        FOREIGN KEY (prediction_id) REFERENCES predictions (id)
        ON DELETE SET NULL ON UPDATE CASCADE
);

CREATE INDEX idx_appt_user     ON appointments (user_id);
CREATE INDEX idx_appt_status   ON appointments (status);
CREATE INDEX idx_appt_datetime ON appointments (appointment_dt);

CREATE TABLE IF NOT EXISTS audit_log (
    id          INT          UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_id     INT          UNSIGNED,
    action      VARCHAR(80)  NOT NULL,
    detail      TEXT,
    ip_address  VARCHAR(45),
    created_at  DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_audit_user
        FOREIGN KEY (user_id) REFERENCES users (id)
        ON DELETE SET NULL ON UPDATE CASCADE
);

CREATE INDEX idx_audit_user   ON audit_log (user_id);
CREATE INDEX idx_audit_action ON audit_log (action);
CREATE INDEX idx_audit_time   ON audit_log (created_at);

-- ── Views ────────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_latest_predictions AS
    SELECT p.*, u.name AS patient_name, u.email AS patient_email
    FROM predictions p
    JOIN users u ON u.id = p.user_id
    WHERE p.id = (SELECT MAX(p2.id) FROM predictions p2 WHERE p2.user_id = p.user_id);

CREATE OR REPLACE VIEW v_dashboard_stats AS
    SELECT
        COUNT(*)                        AS total_predictions,
        COUNT(DISTINCT user_id)         AS total_patients,
        SUM(risk_level = 'High')        AS high_risk_count,
        SUM(risk_level = 'Medium')      AS medium_risk_count,
        SUM(risk_level = 'Low')         AS low_risk_count,
        ROUND(AVG(overall_risk),  2)    AS avg_overall_risk,
        ROUND(AVG(diabetes_risk), 2)    AS avg_diabetes_risk,
        ROUND(AVG(heart_risk),    2)    AS avg_heart_risk
    FROM predictions;

CREATE OR REPLACE VIEW v_monthly_trends AS
    SELECT
        DATE_FORMAT(created_at, '%Y-%m') AS month,
        COUNT(*)                         AS total,
        ROUND(AVG(diabetes_risk), 1)     AS avg_diabetes,
        ROUND(AVG(heart_risk),    1)     AS avg_heart,
        ROUND(AVG(overall_risk),  1)     AS avg_overall,
        SUM(risk_level = 'High')         AS high_count
    FROM predictions
    WHERE created_at >= DATE_SUB(NOW(), INTERVAL 6 MONTH)
    GROUP BY DATE_FORMAT(created_at, '%Y-%m')
    ORDER BY month;

-- ── Stored Procedures ────────────────────────────────────────
DELIMITER //

CREATE PROCEDURE GetPatientReport(IN p_user_id INT)
BEGIN
    SELECT id, name, email, gender, date_of_birth, created_at
    FROM users WHERE id = p_user_id;

    SELECT id, created_at, glucose, bmi, blood_pressure,
           diabetes_risk, heart_risk, overall_risk, risk_level
    FROM predictions
    WHERE user_id = p_user_id
    ORDER BY created_at DESC;
END //

CREATE PROCEDURE SavePrediction(
    IN  p_user_id INT, IN p_age TINYINT, IN p_gender VARCHAR(10),
    IN  p_glucose FLOAT, IN p_bp FLOAT, IN p_bmi FLOAT,
    IN  p_insulin FLOAT, IN p_skin FLOAT, IN p_dpf FLOAT,
    IN  p_chol FLOAT, IN p_pregnancies TINYINT,
    IN  p_ecg VARCHAR(60), IN p_conditions VARCHAR(120),
    IN  p_diabetes_risk FLOAT, IN p_heart_risk FLOAT,
    IN  p_overall_risk FLOAT, IN p_risk_level VARCHAR(10),
    OUT p_prediction_id INT
)
BEGIN
    INSERT INTO predictions (
        user_id, age, gender, pregnancies, glucose, blood_pressure,
        skin_thickness, insulin, bmi, dpf, cholesterol,
        resting_ecg, conditions, diabetes_risk, heart_risk,
        overall_risk, risk_level
    ) VALUES (
        p_user_id, p_age, p_gender, p_pregnancies, p_glucose, p_bp,
        p_skin, p_insulin, p_bmi, p_dpf, p_chol,
        p_ecg, p_conditions, p_diabetes_risk, p_heart_risk,
        p_overall_risk, p_risk_level
    );
    SET p_prediction_id = LAST_INSERT_ID();
    INSERT INTO audit_log (user_id, action, detail)
    VALUES (p_user_id, 'PREDICT', CONCAT('Risk=', p_risk_level, ' Overall=', p_overall_risk));
END //

DELIMITER ;

-- ── Sample Data ──────────────────────────────────────────────
INSERT INTO users (name, email, password_hash, role) VALUES
('Admin User', 'admin@healthai.com', 'pbkdf2:sha256:600000$replace_with_real_hash', 'admin');

INSERT INTO users (name, email, password_hash, role, gender, date_of_birth) VALUES
('Arjun Sharma',  'arjun@example.com',  'hash_placeholder', 'patient', 'male',   '1985-03-14'),
('Priya Mehta',   'priya@example.com',  'hash_placeholder', 'patient', 'female', '1992-07-22'),
('Rohit Verma',   'rohit@example.com',  'hash_placeholder', 'patient', 'male',   '1978-11-05'),
('Sneha Patel',   'sneha@example.com',  'hash_placeholder', 'patient', 'female', '1999-01-30'),
('Vikram Singh',  'vikram@example.com', 'hash_placeholder', 'patient', 'male',   '1965-09-18');

INSERT INTO predictions
    (user_id, age, gender, pregnancies, glucose, blood_pressure,
     skin_thickness, insulin, bmi, dpf, cholesterol,
     resting_ecg, conditions, diabetes_risk, heart_risk, overall_risk, risk_level)
VALUES
(2, 38, 'male',   0, 148, 72, 35, 0,   33.6, 0.627, 210, 'Normal', 'None', 72.4, 58.1, 65.3, 'High'),
(3, 31, 'female', 1, 102, 64, 20, 80,  24.1, 0.322, 180, 'Normal', 'None', 18.2, 12.4, 15.3, 'Low'),
(4, 45, 'male',   0, 141, 82, 28, 120, 29.7, 0.489, 240, 'ST-T Wave Abnormality', 'Hypertension', 55.6, 48.2, 51.9, 'Medium'),
(5, 28, 'female', 3, 119, 70, 32, 180, 32.4, 0.340, 195, 'Normal', 'None', 35.8, 22.1, 28.9, 'Low'),
(6, 60, 'male',   0, 196, 90, 42, 0,   37.2, 0.711, 310, 'Left Ventricular Hypertrophy', 'Obesity', 88.3, 74.6, 81.4, 'High');

INSERT INTO recommendations (prediction_id, category, tip, priority) VALUES
(1, 'Diet',      'Reduce refined carbohydrates and sugary drinks to below 25g/day.', 1),
(1, 'Exercise',  '30 minutes of aerobic exercise at least 5 days per week.',          1),
(1, 'Monitor',   'Check fasting blood glucose every 2 weeks.',                        1),
(1, 'Medical',   'Consult an endocrinologist for diabetes screening.',                2),
(1, 'Lifestyle', 'Aim for 7-8 hours of sleep and reduce daily stress.',               2);

INSERT INTO appointments (user_id, prediction_id, doctor_name, specialization, appointment_dt, notes, status)
VALUES (2, 1, 'Dr. Kavita Rao', 'Endocrinologist',
        DATE_ADD(NOW(), INTERVAL 7 DAY),
        'Follow-up on high diabetes risk score from HealthAI report.', 'Scheduled');
