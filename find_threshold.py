import os
import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import roc_curve, roc_auc_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

MODEL_PATH   = "models/classifier.pkl"
DATASET_PATH = "data/filter_training/dataset.csv"

pipeline = joblib.load(MODEL_PATH)

df = pd.read_csv(DATASET_PATH)
df = df.dropna(subset=["text", "label"])
X  = df["text"].astype(str).tolist()
y  = df["label"].astype(int).tolist()

_, X_test, _, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

y_proba = pipeline.predict_proba(X_test)[:, 1]

fpr, tpr, thresholds = roc_curve(y_test, y_proba)
auc = roc_auc_score(y_test, y_proba)

youden        = tpr - fpr
idx_optimal   = np.argmax(youden)
seuil_optimal = float(thresholds[idx_optimal])

print("=" * 55)
print(" Indice de Youden")
print("=" * 55)
print(f"  AUC-ROC          : {auc:.4f}")
print(f"  Seuil optimal    : {seuil_optimal:.4f}  (Youden : J = TPR - FPR)")
print(f"  TPR au seuil opt : {tpr[idx_optimal]:.4f}")
print(f"  FPR au seuil opt : {fpr[idx_optimal]:.4f}")
print(f"  Youden J         : {youden[idx_optimal]:.4f}")
print("=" * 55)

print(f"\n  {'Seuil':>6}  {'F1':>6}  {'Precision':>10}  {'Rappel':>7}")
print("  " + "-" * 42)

seuils_a_tester = [0.55, round(seuil_optimal, 2), 0.60, 0.65]
seuils_a_tester = sorted(set(seuils_a_tester))

for s in seuils_a_tester:
    y_pred = (y_proba >= s).astype(int)
    f1  = f1_score(y_test, y_pred, zero_division=0)
    pr  = precision_score(y_test, y_pred, zero_division=0)
    rec = recall_score(y_test, y_pred, zero_division=0)

    if abs(s - round(seuil_optimal, 2)) < 0.001 and abs(s - 0.60) > 0.001:
        tag = "  <- Youden optimal"
    elif abs(s - 0.60) < 0.001:
        tag = "  <- Seuil retenu"
    else:
        tag = ""

    print(f"  {s:>6.2f}  {f1:>6.4f}  {pr:>10.4f}  {rec:>7.4f}{tag}")

print("\n" + "=" * 55)
