import numpy as np
import pandas as pd
import shap
from scipy.optimize import minimize

from train import (
    FEATURE_LABELS,
    FEATURE_NAMES,
    MUTABLE_FEATURES,
)

# Direction of actionable improvement for each mutable feature:
# +1 means increasing the feature reduces risk; -1 means decreasing reduces risk.
ACTION_DIRECTION = {
    "attendance_percentage": 1,
    "internal_marks": 1,
    "assignment_completion": 1,
    "gpa_current": 1,
    "tardiness_rate": -1,
}

FEATURE_UNITS = {
    "attendance_percentage": "%",
    "internal_marks": "/50",
    "assignment_completion": "%",
    "tardiness_rate": "%",
    "gpa_current": " GPA",
    "gpa_previous": " GPA",
    "suspensions_count": "",
    "unexpected_transfers": "",
    "ever_retained": "",
}


class RiskExplainer:
    """
    Combines Lundberg & Lee (2017) SHAP additive feature attributions
    with Wachter et al. (2017) sparse MAD-weighted L1 counterfactual explanations.
    """

    def __init__(self, bundle: dict):
        self.model = bundle["model"]
        self.feature_names = bundle["feature_names"]
        self.mad = bundle["mad"]
        self.bounds = bundle["feature_bounds"]
        self.background = bundle["background_data"]
        self.tree_explainer = shap.TreeExplainer(
            self.model,
            data=self.background,
            feature_perturbation="interventional",
            model_output="probability",
        )

    def explain_shap(self, input_df: pd.DataFrame) -> dict:
        """
        Compute exact/interventional SHAP values in probability space (Lundberg & Lee, 2017).
        Satisfies Local Accuracy: base_value + sum(phi_i) == predicted_probability.
        """
        shap_vals = self.tree_explainer.shap_values(input_df)
        # For binary classification, shap_values may be (1, M, 2) or list of 2 arrays (1, M)
        if isinstance(shap_vals, list):
            phi = np.asarray(shap_vals[1][0], dtype=float)
            base_val = float(self.tree_explainer.expected_value[1])
        elif getattr(shap_vals, "ndim", 0) == 3:
            phi = np.asarray(shap_vals[0, :, 1], dtype=float)
            ev = self.tree_explainer.expected_value
            base_val = float(ev[1] if np.ndim(ev) > 0 else ev)
        else:
            phi = np.asarray(shap_vals[0], dtype=float)
            ev = self.tree_explainer.expected_value
            base_val = float(ev[1] if np.ndim(ev) > 0 else ev)

        row = input_df.iloc[0]
        pred_prob = float(self.model.predict_proba(input_df)[0][1])

        contributions = []
        for feat, val in zip(self.feature_names, phi):
            raw_val = float(row[feat])
            impact_pct = round(float(val) * 100.0, 1)
            if abs(impact_pct) < 0.05:
                impact_pct = 0.0
            direction = "UP" if val >= 0 else "DOWN"
            label = FEATURE_LABELS[feat]
            unit = FEATURE_UNITS[feat]
            val_str = f"{int(raw_val)}" if feat in ("suspensions_count", "unexpected_transfers", "ever_retained") else f"{raw_val:g}{unit}"
            sign = "+" if impact_pct > 0 else ""
            summary = (
                f"{label} ({val_str}) pulled risk {'up' if val >= 0 else 'down'} {sign}{impact_pct}%"
            )
            contributions.append({
                "feature": feat,
                "label": label,
                "value": round(raw_val, 2),
                "shap_value": round(float(val), 4),
                "impact_pct": impact_pct,
                "direction": direction,
                "summary": summary,
            })

        contributions.sort(key=lambda c: abs(c["shap_value"]), reverse=True)

        return {
            "base_value": round(base_val, 4),
            "predicted_probability": round(pred_prob, 4),
            "local_accuracy_sum": round(base_val + float(np.sum(phi)), 4),
            "contributions": contributions,
        }

    def _mad_distance(self, x_orig: np.ndarray, x_cf: np.ndarray) -> float:
        """Wachter et al. (2017) Eq. 4: L1 norm weighted by inverse MAD."""
        dist = 0.0
        for idx, feat in enumerate(self.feature_names):
            if feat in MUTABLE_FEATURES:
                dist += abs(float(x_cf[idx]) - float(x_orig[idx])) / self.mad[feat]
        return float(dist)

    def _format_change(self, feat: str, old_val: float, new_val: float) -> dict:
        label = FEATURE_LABELS[feat]
        unit = FEATURE_UNITS[feat]
        old_r = round(float(old_val), 1 if feat != "gpa_current" else 2)
        new_r = round(float(new_val), 1 if feat != "gpa_current" else 2)
        delta = round(new_r - old_r, 2)
        verb = "raising" if delta > 0 else "reducing"
        return {
            "feature": feat,
            "label": label,
            "from_value": old_r,
            "to_value": new_r,
            "delta": delta,
            "phrase": f"{verb} {label.lower()} from {old_r}{unit} to {new_r}{unit}",
        }

    def generate_counterfactuals(self, input_df: pd.DataFrame, max_results: int = 3) -> list:
        """
        Generate sparse, actionable counterfactuals following Wachter et al. (2017):
        argmin_{x'} max_lambda lambda*(f(x') - y')^2 + d_MAD(x, x')
        with immutable features clamped and mutable features capped to training bounds.
        """
        current_prob = float(self.model.predict_proba(input_df)[0][1])
        if current_prob < 0.5:
            return []

        x_orig = input_df[self.feature_names].iloc[0].to_numpy(dtype=float)
        feat_idx = {f: i for i, f in enumerate(self.feature_names)}
        candidates = []

        # 1. Single-feature counterfactuals (sparsest possible: 1 variable changed)
        for feat in MUTABLE_FEATURES:
            idx = feat_idx[feat]
            direction = ACTION_DIRECTION[feat]
            lo, hi = self.bounds[feat]
            cur = x_orig[idx]
            target_edge = hi if direction == 1 else lo

            if (direction == 1 and cur >= target_edge - 1e-6) or (direction == -1 and cur <= target_edge + 1e-6):
                continue

            grid = np.linspace(cur, target_edge, 80)[1:]
            batch = np.tile(x_orig, (len(grid), 1))
            batch[:, idx] = grid
            probs = self.model.predict_proba(pd.DataFrame(batch, columns=self.feature_names))[:, 1]

            passing = np.where(probs < 0.5)[0]
            if len(passing) > 0:
                best_pos = int(passing[0])
                x_cf = batch[best_pos].copy()
                # Round cleanly for human readability and verify still < 0.5
                step_val = round(float(grid[best_pos]), 1 if feat != "gpa_current" else 2)
                x_cf[idx] = step_val
                new_prob = float(self.model.predict_proba(pd.DataFrame([x_cf], columns=self.feature_names))[0][1])
                if new_prob >= 0.5:
                    x_cf[idx] = float(grid[best_pos])
                    new_prob = float(probs[best_pos])

                change = self._format_change(feat, cur, x_cf[idx])
                dist = self._mad_distance(x_orig, x_cf)
                candidates.append({
                    "changes": [change],
                    "new_risk_probability": round(new_prob, 4),
                    "new_risk_level": "SAFE",
                    "distance_mad": round(dist, 3),
                    "message": (
                        f"{change['phrase'].capitalize()} removes the risk flag "
                        f"(risk drops from {current_prob * 100:.1f}% to {new_prob * 100:.1f}%)."
                    ),
                })

        # 2. Multi-feature diverse counterfactuals via Wachter Eq. 2 optimization
        mutable_indices = [feat_idx[f] for f in MUTABLE_FEATURES]
        m_lo = np.array([x_orig[i] if ACTION_DIRECTION[self.feature_names[i]] == 1 else self.bounds[self.feature_names[i]][0] for i in mutable_indices])
        m_hi = np.array([self.bounds[self.feature_names[i]][1] if ACTION_DIRECTION[self.feature_names[i]] == 1 else x_orig[i] for i in mutable_indices])
        m_orig = x_orig[mutable_indices]
        m_mad = np.array([self.mad[self.feature_names[i]] for i in mutable_indices])

        rng = np.random.default_rng(7)
        for restart in range(6):
            # Diverse initializations between current point and best bounds
            alpha = 0.25 + 0.12 * restart
            x0_m = m_orig + alpha * (np.where([ACTION_DIRECTION[self.feature_names[i]] == 1 for i in mutable_indices], m_hi, m_lo) - m_orig)
            x0_m = np.clip(x0_m + rng.normal(0, 0.05, len(mutable_indices)) * (m_hi - m_lo), m_lo, m_hi)

            def wachter_loss(z_m, lam=120.0):
                z_clipped = np.clip(z_m, m_lo, m_hi)
                full = x_orig.copy()
                full[mutable_indices] = z_clipped
                prob = float(self.model.predict_proba(pd.DataFrame([full], columns=self.feature_names))[0][1])
                target_pen = lam * max(0.0, prob - 0.46) ** 2
                dist_l1 = float(np.sum(np.abs(z_clipped - m_orig) / m_mad))
                return target_pen + dist_l1

            res = minimize(wachter_loss, x0_m, method="Nelder-Mead", options={"maxiter": 180})
            z_best = np.clip(res.x, m_lo, m_hi)
            full_cf = x_orig.copy()
            full_cf[mutable_indices] = z_best
            new_prob = float(self.model.predict_proba(pd.DataFrame([full_cf], columns=self.feature_names))[0][1])

            if new_prob < 0.5:
                # Prune tiny/negligible perturbations (< 0.15 MAD) to keep counterfactual sparse
                changes = []
                for pos, idx in enumerate(mutable_indices):
                    feat = self.feature_names[idx]
                    if abs(full_cf[idx] - x_orig[idx]) / self.mad[feat] >= 0.15:
                        changes.append(self._format_change(feat, x_orig[idx], full_cf[idx]))
                    else:
                        full_cf[idx] = x_orig[idx]

                if not changes:
                    continue
                new_prob = float(self.model.predict_proba(pd.DataFrame([full_cf], columns=self.feature_names))[0][1])
                if new_prob < 0.5:
                    dist = self._mad_distance(x_orig, full_cf)
                    phrases = " and ".join(c["phrase"] for c in changes)
                    candidates.append({
                        "changes": changes,
                        "new_risk_probability": round(new_prob, 4),
                        "new_risk_level": "SAFE",
                        "distance_mad": round(dist, 3),
                        "message": (
                            f"{phrases.capitalize()} removes the risk flag "
                            f"(risk drops from {current_prob * 100:.1f}% to {new_prob * 100:.1f}%)."
                        ),
                    })

        # Deduplicate by changed feature tuple, keeping closest MAD distance for each combination
        best_by_sig = {}
        for c in candidates:
            sig = tuple(sorted(ch["feature"] for ch in c["changes"]))
            if sig not in best_by_sig or c["distance_mad"] < best_by_sig[sig]["distance_mad"]:
                best_by_sig[sig] = c

        ranked = sorted(best_by_sig.values(), key=lambda c: (len(c["changes"]), c["distance_mad"]))
        return ranked[:max_results]
