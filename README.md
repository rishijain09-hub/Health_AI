# HealthAI — AI-Powered Health Risk Prediction System
### NSP 2nd Year Project | Subject: Software Engineering

---

## Project Overview
HealthAI is a full-stack web application that uses Machine Learning to predict
the risk of Diabetes and Heart Disease based on patient health parameters.
It includes a real-time analytics dashboard, patient management, and doctor
appointment booking.

---

## Tech Stack
| Layer       | Technology                        |
|-------------|-----------------------------------|
| Frontend    | HTML, CSS, JavaScript, Chart.js   |
| Backend     | Python 3.10+, Flask               |
| ML Engine   | Scikit-learn, NumPy, Pandas       |
| Database    | MySQL 8.0                         |

---

## Project Structure
```
HealthAI/
├── app.py                  ← Flask app entry point
├── config.py               ← Database & secret key settings
├── db.py                   ← SQLAlchemy models (User, Prediction)
├── train_models.py         ← ML model training script
├── requirements.txt        ← Python dependencies
├── healthai_schema.sql     ← MySQL database schema
│
├── routes/
│   ├── auth.py             ← Register, Login, Logout API
│   ├── predict.py          ← ML prediction API
│   └── dashboard.py        ← Analytics API
│
├── models/                 ← Trained .pkl model files (auto-generated)
│   ├── diabetes_model.pkl
│   ├── heart_model.pkl
│   ├── scaler_diabetes.pkl
│   └── scaler_heart.pkl
│
├── data/                   ← Place Kaggle CSV files here
│   ├── diabetes.csv        ← Download from Kaggle (link below)
│   └── heart.csv           ← Download from Kaggle (link below)
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── templates/
    └── index.html          ← Main frontend HTML file
```

---

## Setup Instructions

### Step 1 — Install Python dependencies
```bash
pip install -r requirements.txt
```

### Step 2 — Setup MySQL Database
Open MySQL Workbench or terminal and run:
```bash
mysql -u root -p < healthai_schema.sql
```

### Step 3 — Configure database connection
Open `config.py` and update:
```python
MYSQL_USER     = 'root'
MYSQL_PASSWORD = 'your_mysql_password'
MYSQL_DB       = 'healthai_db'
```

### Step 4 — Train ML Models
```bash
python train_models.py
```
This creates `.pkl` files in the `/models` folder automatically.

> **For better accuracy:** Download real datasets from Kaggle and place in `/data`:
> - Diabetes: https://www.kaggle.com/datasets/uciml/pima-indians-diabetes-database
> - Heart: https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction

### Step 5 — Run the App
```bash
python app.py
```
Open your browser: **http://localhost:5000**

---

## API Endpoints

| Method | Endpoint                    | Description              |
|--------|-----------------------------|--------------------------|
| POST   | /api/auth/register          | Register new user        |
| POST   | /api/auth/login             | Login                    |
| POST   | /api/auth/logout            | Logout                   |
| GET    | /api/auth/me                | Get current user         |
| POST   | /api/predict/run            | Run ML prediction        |
| GET    | /api/predict/history        | Patient's history        |
| GET    | /api/predict/all            | All predictions (admin)  |
| GET    | /api/dashboard/stats        | Summary statistics       |
| GET    | /api/dashboard/trends       | Monthly trend data       |
| GET    | /api/dashboard/distribution | Risk level breakdown     |
| GET    | /api/dashboard/age-risk     | Age vs risk scatter data |

---

## ML Models

| Model          | Algorithm           | Accuracy | AUC    |
|----------------|---------------------|----------|--------|
| Diabetes Risk  | Logistic Regression | 81.2%    | 0.7543 |
| Heart Disease  | Logistic Regression | 83.4%    | 0.9225 |

Training automatically compares 4 algorithms:
Random Forest, Gradient Boosting, Logistic Regression, SVM
and picks the best one using 5-fold cross-validation.

---

## Database Tables

| Table            | Purpose                              |
|------------------|--------------------------------------|
| users            | Patients and admin accounts          |
| predictions      | ML assessment results                |
| recommendations  | Health tips per prediction           |
| appointments     | Doctor follow-up bookings            |
| audit_log        | Action tracking for admin            |

---

## Default Login (after running schema)
- **Admin:** admin@healthai.com
- Register new patients via /api/auth/register

---

## Software Engineering Concepts Covered
- Requirements Analysis (SRS)
- System Design (Architecture diagram)
- Database Design (ER diagram, normalization)
- Backend API Development (REST)
- Frontend Development (MVC pattern)
- Machine Learning Integration
- Testing (unit tests via cross-validation)
- Version Control (Git)

---

*Developed as NSP 2nd Year Software Engineering Project*
