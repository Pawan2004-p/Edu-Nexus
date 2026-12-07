import os
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, roc_auc_score

FEATURE_NAMES = [
    "attendance_percentage",
    "internal_marks",
    "assignment_completion",
    "tardiness_rate",
    "gpa_current",
    "gpa_previous",
    "suspensions_count",
    "unexpected_transfers",
    "ever_retained",
]

FEATURE_LABELS = {
    "attendance_percentage": "Attendance",
    "internal_marks": "Internal Marks",
    "assignment_completion": "Assignment Completion",
    "tardiness_rate": "Tardiness Rate",
    "gpa_current": "Current GPA",
    "gpa_previous": "Previous GPA",
    "suspensions_count": "Suspensions",
    "unexpected_transfers": "Unexpected Transfers",
    "ever_retained": "Ever Retained",
}

MUTABLE_FEATURES = [
    "attendance_percentage",
    "internal_marks",
    "assignment_completion",
    "tardiness_rate",
    "gpa_current",
]

IMMUTABLE_FEATURES = [
    "gpa_previous",
    "suspensions_count",
    "unexpected_transfers",
    "ever_retained",
]


def generate_cohort_data(n: int, seed: int) -> pd.DataFrame:
    """
    Generate realistic student cohort data modeled on Lakkaraju et al. (2015) Table 1:
    - Academic performance: gpa_previous, gpa_current, internal_marks, assignment_completion
    - Attendance & behavior: attendance_percentage (100 - absence_rate), tardiness_rate, suspensions_count
    - Mobility & flags: unexpected_transfers, ever_retained
    """
    rng = np.random.default_rng(seed)

    gpa_previous = np.round(np.clip(rng.normal(2.75, 0.68, n), 0.5, 4.0), 2)
    ret_prob = np.where(gpa_previous < 2.0, 0.25, 0.05)
    ever_retained = (rng.uniform(0, 1, n) < ret_prob).astype(int)

    attendance_percentage = np.round(
        np.clip(rng.normal(78.0 + 5.0 * (gpa_previous - 2.75) - 6.0 * ever_retained, 13.5, n), 35.0, 100.0),
        1,
    )
    tardiness_rate = np.round(
        np.clip(rng.exponential(5.0, n) + 0.22 * (100.0 - attendance_percentage), 0.0, 45.0),
        1,
    )
    internal_marks = np.round(
        np.clip(
            rng.normal(28.5 + 5.2 * (gpa_previous - 2.75) + 0.18 * (attendance_percentage - 75.0), 7.5, n),
            5.0,
            50.0,
        ),
        1,
    )
    assignment_completion = np.round(
        np.clip(
            rng.normal(72.0 + 0.35 * (attendance_percentage - 75.0) + 0.45 * (internal_marks - 28.0), 14.0, n),
            20.0,
            100.0,
        ),
        1,
    )
    gpa_current = np.round(
        np.clip(0.42 * gpa_previous + 0.58 * (internal_marks / 50.0 * 4.0) + rng.normal(0, 0.22, n), 0.4, 4.0),
        2,
    )

    susp_lam = np.where(attendance_percentage < 68.0, 0.65, 0.12)
    suspensions_count = np.clip(rng.poisson(susp_lam), 0, 5).astype(int)

    trans_lam = np.where(attendance_percentage < 68.0, 0.35, 0.08)
    unexpected_transfers = np.clip(rng.poisson(trans_lam), 0, 3).astype(int)

    # Continuous latent risk logit (monotonic in risk factors, yielding well-calibrated probabilities)
    latent_risk = (
        -0.065 * (attendance_percentage - 72.0)
        - 0.115 * (internal_marks - 24.0)
        - 0.032 * (assignment_completion - 60.0)
        + 0.055 * (tardiness_rate - 12.0)
        - 1.15 * (gpa_current - 2.2)
        - 0.45 * (gpa_previous - 2.3)
        + 0.55 * suspensions_count
        + 0.50 * unexpected_transfers
        + 0.75 * ever_retained
        - 0.55
        + rng.normal(0, 0.45, n)
    )
    prob_risk = 1.0 / (1.0 + np.exp(-latent_risk))
    at_risk = (rng.uniform(0, 1, n) < prob_risk).astype(int)

    return pd.DataFrame({
        "attendance_percentage": attendance_percentage,
        "internal_marks": internal_marks,
        "assignment_completion": assignment_completion,
        "tardiness_rate": tardiness_rate,
        "gpa_current": gpa_current,
        "gpa_previous": gpa_previous,
        "suspensions_count": suspensions_count,
        "unexpected_transfers": unexpected_transfers,
        "ever_retained": ever_retained,
        "at_risk": at_risk,
    })


def compute_lakkaraju_evaluation(model: RandomForestClassifier, X_test: pd.DataFrame, y_test: pd.Series) -> dict:
    """
    Compute educator-centric evaluation metrics from Lakkaraju et al. (2015):
    - AUC-ROC, accuracy, precision, recall
    - Empirical Risk Curve (10 percentile bins; monotonic non-decreasing check)
    - Precision@Top-K and Recall@Top-K for K% in [5%, 10%, 15%, 20%, 30%]
    - Feature Importances
    - Mistake Patterns (Section 6.2)
    """
    probs = model.predict_proba(X_test)[:, 1]
    preds = (probs >= 0.5).astype(int)

    n = len(y_test)
    order = np.argsort(-probs)
    y_sorted = y_test.to_numpy()[order]
    probs_sorted = probs[order]
    total_positives = max(int(y_test.sum()), 1)

    # Empirical Risk Curve: 10 percentile bins from lowest risk (0.1) to highest risk (1.0)
    asc_order = np.argsort(probs)
    y_asc = y_test.to_numpy()[asc_order]
    bins = np.array_split(y_asc, 10)
    empirical_risk_curve = []
    prev_risk = -1.0
    is_monotonic = True
    for idx, b in enumerate(bins, start=1):
        mean_risk = float(np.mean(b)) if len(b) > 0 else 0.0
        if mean_risk + 1e-9 < prev_risk:
            is_monotonic = False
        prev_risk = mean_risk
        empirical_risk_curve.append({
            "percentile_upper": round(idx * 0.1, 1),
            "mean_empirical_risk": round(mean_risk, 4),
            "count": int(len(b)),
        })

    # Precision@Top-K and Recall@Top-K
    top_k_metrics = []
    for pct in [5, 10, 15, 20, 30]:
        k = max(1, int(round(n * pct / 100.0)))
        tp_k = int(y_sorted[:k].sum())
        top_k_metrics.append({
            "k_percent": pct,
            "k_count": k,
            "precision_at_k": round(tp_k / k, 4),
            "recall_at_k": round(tp_k / total_positives, 4),
            "risk_cutoff": round(float(probs_sorted[k - 1]), 4),
        })

    # Feature Importances
    importances = [
        {
            "feature": feat,
            "label": FEATURE_LABELS[feat],
            "importance": round(float(imp), 4),
        }
        for feat, imp in sorted(zip(FEATURE_NAMES, model.feature_importances_), key=lambda x: -x[1])
    ]

    # Mistake Patterns (Lakkaraju et al. Section 6.2, Table 3)
    eval_df = X_test.copy()
    eval_df["actual"] = y_test.to_numpy()
    eval_df["pred"] = preds
    eval_df["mistake"] = (eval_df["actual"] != eval_df["pred"]).astype(int)

    candidate_patterns = [
        (
            "High GPA (> 3.0) with Low Attendance (< 65%) & High Tardiness (> 15%)",
            (eval_df["gpa_current"] > 3.0) & (eval_df["attendance_percentage"] < 65.0) & (eval_df["tardiness_rate"] > 15.0),
        ),
        (
            "Low GPA (<= 2.2) with Good Attendance (>= 80%) & Low Tardiness (<= 8%)",
            (eval_df["gpa_current"] <= 2.2) & (eval_df["attendance_percentage"] >= 80.0) & (eval_df["tardiness_rate"] <= 8.0),
        ),
        (
            "High Internal Marks (>= 32) with Low Assignment Completion (< 50%)",
            (eval_df["internal_marks"] >= 32.0) & (eval_df["assignment_completion"] < 50.0),
        ),
        (
            "Ever Retained with Current GPA > 2.8",
            (eval_df["ever_retained"] == 1) & (eval_df["gpa_current"] > 2.8),
        ),
    ]
    mistake_patterns = []
    for desc, mask in candidate_patterns:
        support = int(mask.sum())
        if support >= 5:
            mistake_patterns.append({
                "pattern": desc,
                "support": support,
                "mistake_rate": round(float(eval_df.loc[mask, "mistake"].mean()), 4),
            })
    mistake_patterns.sort(key=lambda x: -x["mistake_rate"])

    return {
        "cohort_split": {"train_cohort": "Cohort 2024 (n=1500)", "test_cohort": "Cohort 2025 (n=1000)"},
        "traditional_metrics": {
            "auc_roc": round(float(roc_auc_score(y_test, probs)), 4),
            "accuracy": round(float(accuracy_score(y_test, preds)), 4),
            "precision": round(float(precision_score(y_test, preds, zero_division=0)), 4),
            "recall": round(float(recall_score(y_test, preds, zero_division=0)), 4),
            "base_at_risk_rate": round(float(y_test.mean()), 4),
        },
        "empirical_risk_curve": empirical_risk_curve,
        "empirical_risk_monotonic": is_monotonic,
        "top_k_metrics": top_k_metrics,
        "feature_importances": importances,
        "mistake_patterns": mistake_patterns,
    }


def train_and_save(model_path="model/student_risk_rf.pkl"):
    train_df = generate_cohort_data(n=1500, seed=42)
    test_df = generate_cohort_data(n=1000, seed=101)

    X_train = train_df[FEATURE_NAMES]
    y_train = train_df["at_risk"]
    X_test = test_df[FEATURE_NAMES]
    y_test = test_df["at_risk"]

    model = RandomForestClassifier(
        n_estimators=150,
        max_depth=8,
        min_samples_leaf=5,
        class_weight="balanced",
        random_state=42,
    )
    model.fit(X_train, y_train)

    # Compute MAD and bounds on training data for Wachter et al. (2017) distance metric
    mad = {}
    feature_bounds = {}
    for col in FEATURE_NAMES:
        vals = X_train[col].to_numpy(dtype=float)
        med = float(np.median(vals))
        col_mad = float(np.median(np.abs(vals - med)))
        mad[col] = max(col_mad, 1e-2)
        feature_bounds[col] = (float(np.min(vals)), float(np.max(vals)))

    evaluation = compute_lakkaraju_evaluation(model, X_test, y_test)
    print(
        f"Random Forest (Cohort Split) — AUC: {evaluation['traditional_metrics']['auc_roc']:.3f}, "
        f"Accuracy: {evaluation['traditional_metrics']['accuracy']:.3f}, "
        f"Monotonic Empirical Risk: {evaluation['empirical_risk_monotonic']}"
    )

    bundle = {
        "model": model,
        "feature_names": FEATURE_NAMES,
        "mad": mad,
        "feature_bounds": feature_bounds,
        "background_data": X_train.sample(n=100, random_state=42),
        "evaluation": evaluation,
    }

    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    joblib.dump(bundle, model_path)
    return bundle


if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    train_and_save(os.path.join(base_dir, "model", "student_risk_rf.pkl"))
