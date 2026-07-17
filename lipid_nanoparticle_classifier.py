"""
Lipid Nanoparticle (LNP) Target Classifier
-------------------------------------------
A minimal example of a machine learning pipeline for classifying LNPs
by their chemical properties to predict which delivery target they suit.

Features used (all physicochemical):
  - particle_size_nm     : hydrodynamic diameter in nanometers
  - zeta_potential_mv    : surface charge in millivolts
  - encapsulation_pct    : payload encapsulation efficiency (0-100%)
  - pdi                  : polydispersity index (0-1, lower = more uniform)
  - lipid_ratio          : ionizable lipid mole fraction in formulation
  - pka                  : apparent pKa of the ionizable lipid

Target classes:
  0 = Liver (hepatocyte delivery)
  1 = Lung  (pulmonary delivery)
  2 = Tumor (solid tumor delivery)
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, confusion_matrix

# ── 1. Synthetic dataset ─────────────────────────────────────────────────────
# In a real project you'd load this from a CSV of experimental measurements.
# Here we generate plausible values per known LNP biology:
#   Liver-targeting LNPs: small (~80 nm), slightly positive zeta, high encap
#   Lung-targeting LNPs : larger (~200 nm), more cationic, moderate encap
#   Tumor-targeting LNPs: intermediate size, near-neutral, variable encap

np.random.seed(42)

def make_lnp_samples(n, size_mu, size_sigma,
                     zeta_mu, zeta_sigma,
                     encap_mu, encap_sigma,
                     pdi_mu, pdi_sigma,
                     lipid_ratio_mu, lipid_ratio_sigma,
                     pka_mu, pka_sigma,
                     label):
    samples = np.column_stack([
        np.random.normal(size_mu,        size_sigma,        n),
        np.random.normal(zeta_mu,        zeta_sigma,        n),
        np.clip(np.random.normal(encap_mu, encap_sigma,     n), 0, 100),
        np.clip(np.random.normal(pdi_mu,   pdi_sigma,       n), 0.05, 1.0),
        np.clip(np.random.normal(lipid_ratio_mu, lipid_ratio_sigma, n), 0, 1),
        np.random.normal(pka_mu,         pka_sigma,         n),
    ])
    labels = np.full(n, label)
    return samples, labels

liver_X, liver_y = make_lnp_samples(
    200,
    size_mu=80,  size_sigma=15,
    zeta_mu=5,   zeta_sigma=5,
    encap_mu=85, encap_sigma=8,
    pdi_mu=0.12, pdi_sigma=0.04,
    lipid_ratio_mu=0.50, lipid_ratio_sigma=0.05,
    pka_mu=6.4,  pka_sigma=0.3,
    label=0
)

lung_X, lung_y = make_lnp_samples(
    200,
    size_mu=200, size_sigma=30,
    zeta_mu=20,  zeta_sigma=8,
    encap_mu=70, encap_sigma=10,
    pdi_mu=0.22, pdi_sigma=0.06,
    lipid_ratio_mu=0.40, lipid_ratio_sigma=0.06,
    pka_mu=7.4,  pka_sigma=0.3,
    label=1
)

tumor_X, tumor_y = make_lnp_samples(
    200,
    size_mu=130, size_sigma=20,
    zeta_mu=-5,  zeta_sigma=6,
    encap_mu=78, encap_sigma=10,
    pdi_mu=0.17, pdi_sigma=0.05,
    lipid_ratio_mu=0.45, lipid_ratio_sigma=0.05,
    pka_mu=6.9,  pka_sigma=0.4,
    label=2
)

X = np.vstack([liver_X, lung_X, tumor_X])
y = np.concatenate([liver_y, lung_y, tumor_y])

# ── 2. Train / test split ─────────────────────────────────────────────────────
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

# ── 3. Feature scaling ────────────────────────────────────────────────────────
# Tree models don't strictly need scaling, but it's good practice to include
# so you can swap in a neural net or SVM without changing the rest of the code.
scaler = StandardScaler()
X_train_scaled = scaler.fit_transform(X_train)   # fit only on training data
X_test_scaled  = scaler.transform(X_test)         # apply same transform to test

# ── 4. Model ──────────────────────────────────────────────────────────────────
# Random Forest: interpretable, handles small datasets well, no tuning needed
# to get reasonable baselines — good starting point before trying deep models.
model = RandomForestClassifier(
    n_estimators=100,   # number of decision trees in the forest
    max_depth=6,        # limit depth to reduce overfitting
    random_state=42
)
model.fit(X_train_scaled, y_train)

# ── 5. Evaluation ─────────────────────────────────────────────────────────────
y_pred = model.predict(X_test_scaled)

TARGET_NAMES = ["Liver", "Lung", "Tumor"]

print("=" * 55)
print("  LNP Target Classifier — Evaluation")
print("=" * 55)
print(classification_report(y_test, y_pred, target_names=TARGET_NAMES))

print("Confusion matrix (rows = actual, cols = predicted):")
print("       " + "  ".join(f"{n:>5}" for n in TARGET_NAMES))
for i, row in enumerate(confusion_matrix(y_test, y_pred)):
    print(f"  {TARGET_NAMES[i]:<5} " + "  ".join(f"{v:>5}" for v in row))

# ── 6. Feature importance ─────────────────────────────────────────────────────
FEATURE_NAMES = [
    "particle_size_nm", "zeta_potential_mv", "encapsulation_pct",
    "pdi", "lipid_ratio", "pka"
]

importances = model.feature_importances_
ranked = sorted(zip(importances, FEATURE_NAMES), reverse=True)

print("\nFeature importances (higher = more predictive):")
for importance, name in ranked:
    bar = "█" * int(importance * 40)
    print(f"  {name:<22} {importance:.3f}  {bar}")

# ── 7. Predict a single new LNP ───────────────────────────────────────────────
def predict_lnp(size_nm, zeta_mv, encap_pct, pdi, lipid_ratio, pka):
    """Return predicted delivery target for one LNP formulation."""
    features = np.array([[size_nm, zeta_mv, encap_pct, pdi, lipid_ratio, pka]])
    features_scaled = scaler.transform(features)
    pred_class = model.predict(features_scaled)[0]
    proba = model.predict_proba(features_scaled)[0]
    print(f"\nPredicted target : {TARGET_NAMES[pred_class]}")
    print("Class probabilities:")
    for name, p in zip(TARGET_NAMES, proba):
        print(f"  {name:<6} {p:.1%}")

# Example: a small, lightly positive, highly encapsulating LNP
print("\n--- Single LNP prediction ---")
predict_lnp(
    size_nm=85,
    zeta_mv=7,
    encap_pct=88,
    pdi=0.11,
    lipid_ratio=0.50,
    pka=6.3
)
