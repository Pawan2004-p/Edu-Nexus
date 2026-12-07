import os
import joblib
import pandas as pd
from fastapi import FastAPI
from pydantic import BaseModel, Field

from explainer import RiskExplainer
from train import FEATURE_NAMES, train_and_save

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "model", "student_risk_rf.pkl")


def load_or_train_bundle():
    if os.path.exists(MODEL_PATH):
        loaded = joblib.load(MODEL_PATH)
        if isinstance(loaded, dict) and loaded.get("feature_names") == FEATURE_NAMES:
            return loaded
    return train_and_save(MODEL_PATH)


bundle = load_or_train_bundle()
model = bundle["model"]
explainer = RiskExplainer(bundle)

app = FastAPI(title="EduNexus ML Service", version="2.0")


class StudentMetrics(BaseModel):
    attendance_percentage: float = Field(..., ge=0, le=100)
    internal_marks: float = Field(..., ge=0, le=50)
    assignment_completion: float = Field(..., ge=0, le=100)
    tardiness_rate: float = Field(5.0, ge=0, le=100)
    gpa_current: float = Field(2.8, ge=0.0, le=4.0)
    gpa_previous: float = Field(2.8, ge=0.0, le=4.0)
    suspensions_count: int = Field(0, ge=0, le=10)
    unexpected_transfers: int = Field(0, ge=0, le=10)
    ever_retained: int = Field(0, ge=0, le=1)


@app.get("/health")
def health():
    return {"service": "EduNexus ML Service", "status": "UP", "features": FEATURE_NAMES}


@app.get("/evaluation")
def evaluation():
    """Return Lakkaraju et al. (2015) cohort evaluation metrics."""
    return bundle["evaluation"]


@app.post("/predict-risk")
def predict_risk(metrics: StudentMetrics):
    data = metrics.model_dump()
    input_df = pd.DataFrame([[data[f] for f in FEATURE_NAMES]], columns=FEATURE_NAMES)
    pred = int(model.predict(input_df)[0])
    prob = float(model.predict_proba(input_df)[0][1])

    shap_explanation = explainer.explain_shap(input_df)
    counterfactuals = explainer.generate_counterfactuals(input_df, max_results=3)

    top_up = [c["summary"] for c in shap_explanation["contributions"] if c["shap_value"] > 0][:2]
    if pred == 1 and counterfactuals:
        advice_summary = counterfactuals[0]["message"]
    elif pred == 1:
        advice_summary = "Multiple factors contribute to risk; schedule faculty mentoring."
    else:
        advice_summary = "Student is on track. Keep up the consistent academic performance!"

    return {
        "at_risk": bool(pred == 1),
        "risk_level": "HIGH_RISK" if pred == 1 else "SAFE",
        "risk_probability": round(prob, 4),
        "shap_explanation": shap_explanation,
        "counterfactuals": counterfactuals,
        "top_reasons": top_up,
        "what_if_summary": advice_summary,
    }
