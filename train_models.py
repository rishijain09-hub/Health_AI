"""
HealthAI — ML Model Training Script
=====================================
Trains two models:
  1. Diabetes Risk      → Pima Indians Diabetes Dataset (Kaggle)
  2. Heart Disease Risk → UCI Heart Disease Dataset (Kaggle)

Run:
    python train_models.py

Output:
    models/diabetes_model.pkl
    models/heart_model.pkl
    models/scaler_diabetes.pkl
    models/scaler_heart.pkl
    models/training_report.txt
"""

import os
import pickle
import warnings
import numpy as np
import pandas as pd

from sklearn.ensemble         import RandomForestClassifier, GradientBoostingClassifier
from sklearn.svm              import SVC
from sklearn.linear_model     import LogisticRegression
from sklearn.model_selection  import train_test_split, cross_val_score, GridSearchCV
from sklearn.preprocessing    import StandardScaler
from sklearn.metrics          import (accuracy_score, classification_report,
                                      confusion_matrix, roc_auc_score)
from sklearn.pipeline         import Pipeline
from sklearn.impute            import SimpleImputer

warnings.filterwarnings('ignore')

MODELS_DIR = os.path.join(os.path.dirname(__file__), 'models')
DATA_DIR   = os.path.join(os.path.dirname(__file__), 'data')
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(DATA_DIR,   exist_ok=True)

REPORT_LINES = []

def log(msg=''):
    print(msg)
    REPORT_LINES.append(msg)

def save_report():
    path = os.path.join(MODELS_DIR, 'training_report.txt')
    with open(path, 'w') as f:
        f.write('\n'.join(REPORT_LINES))
    print(f'\nReport saved → {path}')

def save_model(obj, filename):
    path = os.path.join(MODELS_DIR, filename)
    with open(path, 'wb') as f:
        pickle.dump(obj, f)
    log(f'  Saved: {filename}')

# ─────────────────────────────────────────────────────────
#  SYNTHETIC DATA GENERATOR
#  Used when the real CSV files are not present.
#  Replace with real Kaggle CSVs for better accuracy.
# ─────────────────────────────────────────────────────────
def make_diabetes_data(n=768):
    """Mirrors the Pima Indians Diabetes Dataset structure."""
    np.random.seed(42)
    df = pd.DataFrame({
        'Pregnancies':              np.random.randint(0, 17, n),
        'Glucose':                  np.random.normal(120, 32, n).clip(60, 300),
        'BloodPressure':            np.random.normal(70, 12, n).clip(40, 130),
        'SkinThickness':            np.random.normal(20, 15, n).clip(0, 100),
        'Insulin':                  np.random.normal(80, 115, n).clip(0, 850),
        'BMI':                      np.random.normal(32, 7, n).clip(15, 70),
        'DiabetesPedigreeFunction': np.random.exponential(0.47, n).clip(0.07, 2.5),
        'Age':                      np.random.randint(21, 81, n),
    })
    # Target: diabetes = 1 if high glucose + bmi
    prob = (
        (df['Glucose']  - 60)  / 240 * 0.45 +
        (df['BMI']      - 15)  / 55  * 0.25 +
        (df['Age']      - 21)  / 60  * 0.15 +
        df['DiabetesPedigreeFunction'] / 2.5 * 0.15
    )
    df['Outcome'] = (prob + np.random.normal(0, 0.12, n) > 0.42).astype(int)
    return df

def make_heart_data(n=1025):
    """Mirrors the UCI Heart Disease Dataset structure."""
    np.random.seed(7)
    df = pd.DataFrame({
        'age':      np.random.randint(29, 78, n),
        'sex':      np.random.randint(0, 2, n),
        'cp':       np.random.randint(0, 4, n),          # chest pain type
        'trestbps': np.random.normal(131, 18, n).clip(90, 200),
        'chol':     np.random.normal(246, 52, n).clip(120, 570),
        'fbs':      np.random.randint(0, 2, n),          # fasting blood sugar > 120
        'restecg':  np.random.randint(0, 3, n),
        'thalach':  np.random.normal(150, 23, n).clip(70, 210),  # max heart rate
        'exang':    np.random.randint(0, 2, n),          # exercise induced angina
        'oldpeak':  np.random.exponential(1.05, n).clip(0, 6.2),
        'slope':    np.random.randint(0, 3, n),
        'ca':       np.random.randint(0, 5, n),
        'thal':     np.random.choice([1, 2, 3], n),
    })
    prob = (
        (df['age']      - 29) / 49  * 0.25 +
        (df['trestbps'] - 90) / 110 * 0.20 +
        (df['chol']     - 120)/ 450 * 0.15 +
        (df['oldpeak'])        / 6.2 * 0.20 +
        df['exang']            * 0.20
    )
    df['target'] = (prob + np.random.normal(0, 0.1, n) > 0.42).astype(int)
    return df


# ─────────────────────────────────────────────────────────
#  LOAD DATA
# ─────────────────────────────────────────────────────────
def load_diabetes():
    csv = os.path.join(DATA_DIR, 'diabetes.csv')
    if os.path.exists(csv):
        log(f'  Loading real data: {csv}')
        df = pd.read_csv(csv)
    else:
        log('  diabetes.csv not found — using synthetic data.')
        log('  (Download from: https://www.kaggle.com/datasets/uciml/pima-indians-diabetes-database)')
        df = make_diabetes_data()

    X = df[['Pregnancies','Glucose','BloodPressure',
            'SkinThickness','Insulin','BMI',
            'DiabetesPedigreeFunction','Age']]
    y = df['Outcome']
    return X, y

def load_heart():
    csv = os.path.join(DATA_DIR, 'heart.csv')
    if os.path.exists(csv):
        log(f'  Loading real data: {csv}')
        df = pd.read_csv(csv)
    else:
        log('  heart.csv not found — using synthetic data.')
        log('  (Download from: https://www.kaggle.com/datasets/fedesoriano/heart-failure-prediction)')
        df = make_heart_data()

    X = df[['age','sex','cp','trestbps','chol',
            'fbs','restecg','thalach','exang',
            'oldpeak','slope','ca','thal']]
    y = df['target']
    return X, y


# ─────────────────────────────────────────────────────────
#  MODEL SELECTION  — compare 4 algorithms, pick best
# ─────────────────────────────────────────────────────────
def compare_models(X_train, y_train):
    candidates = {
        'Random Forest':    RandomForestClassifier(n_estimators=100, random_state=42),
        'Gradient Boost':   GradientBoostingClassifier(n_estimators=100, random_state=42),
        'Logistic Reg.':    LogisticRegression(max_iter=1000, random_state=42),
        'SVM':              SVC(probability=True, kernel='rbf', random_state=42),
    }
    best_name, best_score, best_model = '', 0, None
    log('  Model comparison (5-fold CV accuracy):')
    for name, model in candidates.items():
        cv = cross_val_score(model, X_train, y_train, cv=5, scoring='accuracy')
        mean = cv.mean()
        log(f'    {name:<20} {mean:.4f}  ± {cv.std():.4f}')
        if mean > best_score:
            best_score, best_name, best_model = mean, name, model
    log(f'  → Best: {best_name}  ({best_score:.4f})')
    return best_model, best_name


# ─────────────────────────────────────────────────────────
#  HYPERPARAMETER TUNING  (only for Random Forest / GB)
# ─────────────────────────────────────────────────────────
def tune_random_forest(X_train, y_train):
    log('  Tuning Random Forest hyperparameters …')
    param_grid = {
        'n_estimators':  [100, 200],
        'max_depth':     [None, 10, 20],
        'min_samples_split': [2, 5],
    }
    grid = GridSearchCV(
        RandomForestClassifier(random_state=42),
        param_grid, cv=5, scoring='roc_auc', n_jobs=-1
    )
    grid.fit(X_train, y_train)
    log(f'  Best params: {grid.best_params_}')
    log(f'  Best CV AUC: {grid.best_score_:.4f}')
    return grid.best_estimator_


# ─────────────────────────────────────────────────────────
#  TRAIN ONE MODEL END-TO-END
# ─────────────────────────────────────────────────────────
def train(name, X, y, model_file, scaler_file):
    log(f'\n{"═"*55}')
    log(f'  Training: {name}')
    log(f'  Samples:  {len(X)}  |  Features: {X.shape[1]}')
    log(f'  Positive class rate: {y.mean():.2%}')
    log('─'*55)

    # ── Split ──
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # ── Impute missing values (0s in medical cols = missing) ──
    imputer = SimpleImputer(strategy='median')
    X_train = pd.DataFrame(imputer.fit_transform(X_train), columns=X.columns)
    X_test  = pd.DataFrame(imputer.transform(X_test),      columns=X.columns)

    # ── Scale ──
    scaler  = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s  = scaler.transform(X_test)

    # ── Compare algorithms ──
    best_model, best_name = compare_models(X_train_s, y_train)

    # ── Tune if RF wins ──
    if 'Random Forest' in best_name:
        final_model = tune_random_forest(X_train_s, y_train)
    else:
        final_model = best_model
        final_model.fit(X_train_s, y_train)

    # ── Evaluate ──
    y_pred = final_model.predict(X_test_s)
    y_prob = final_model.predict_proba(X_test_s)[:, 1]

    acc = accuracy_score(y_test, y_pred)
    auc = roc_auc_score(y_test, y_prob)

    log(f'\n  Test Results:')
    log(f'    Accuracy : {acc:.4f}  ({acc*100:.1f}%)')
    log(f'    ROC-AUC  : {auc:.4f}')
    log(f'\n  Classification Report:')
    for line in classification_report(y_test, y_pred).split('\n'):
        log(f'    {line}')
    log(f'\n  Confusion Matrix:')
    for row in confusion_matrix(y_test, y_pred):
        log(f'    {row}')

    # ── Feature importance (if available) ──
    if hasattr(final_model, 'feature_importances_'):
        log(f'\n  Top Feature Importances:')
        fi = sorted(zip(X.columns, final_model.feature_importances_),
                    key=lambda x: x[1], reverse=True)
        for feat, imp in fi[:5]:
            bar = '█' * int(imp * 40)
            log(f'    {feat:<30} {imp:.4f}  {bar}')

    # ── Save ──
    save_model(final_model, model_file)
    save_model(scaler,      scaler_file)
    save_model(imputer,     scaler_file.replace('scaler', 'imputer'))

    return acc, auc


# ─────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────
if __name__ == '__main__':
    log('╔══════════════════════════════════════════════════════╗')
    log('║        HealthAI — ML Model Training Pipeline        ║')
    log('╚══════════════════════════════════════════════════════╝')

    # ── Diabetes ──
    log('\n[1/2] DIABETES RISK MODEL')
    X_d, y_d = load_diabetes()
    acc_d, auc_d = train(
        'Diabetes Risk',
        X_d, y_d,
        model_file  = 'diabetes_model.pkl',
        scaler_file = 'scaler_diabetes.pkl'
    )

    # ── Heart Disease ──
    log('\n[2/2] HEART DISEASE RISK MODEL')
    X_h, y_h = load_heart()
    acc_h, auc_h = train(
        'Heart Disease Risk',
        X_h, y_h,
        model_file  = 'heart_model.pkl',
        scaler_file = 'scaler_heart.pkl'
    )

    # ── Summary ──
    log('\n' + '═'*55)
    log('  TRAINING COMPLETE')
    log('═'*55)
    log(f'  Diabetes  →  Accuracy: {acc_d*100:.1f}%   AUC: {auc_d:.4f}')
    log(f'  Heart     →  Accuracy: {acc_h*100:.1f}%   AUC: {auc_h:.4f}')
    log('\n  Models saved in /models folder.')
    log('  Place real CSV files in /data to improve accuracy.')
    log('═'*55)

    save_report()
