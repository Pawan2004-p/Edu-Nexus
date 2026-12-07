package com.edunexus.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.Map;

public class MlPredictionResponseDTO {
    @JsonProperty("at_risk")
    private boolean atRisk;

    @JsonProperty("risk_level")
    private String riskLevel;

    @JsonProperty("risk_probability")
    private double riskProbability;

    @JsonProperty("shap_explanation")
    private Map<String, Object> shapExplanation;

    @JsonProperty("counterfactuals")
    private List<Map<String, Object>> counterfactuals;

    @JsonProperty("top_reasons")
    private List<String> topReasons;

    @JsonProperty("what_if_summary")
    private String whatIfSummary;

    public boolean isAtRisk() { return atRisk; }
    public void setAtRisk(boolean atRisk) { this.atRisk = atRisk; }
    public String getRiskLevel() { return riskLevel; }
    public void setRiskLevel(String riskLevel) { this.riskLevel = riskLevel; }
    public double getRiskProbability() { return riskProbability; }
    public void setRiskProbability(double riskProbability) { this.riskProbability = riskProbability; }
    public Map<String, Object> getShapExplanation() { return shapExplanation; }
    public void setShapExplanation(Map<String, Object> shapExplanation) { this.shapExplanation = shapExplanation; }
    public List<Map<String, Object>> getCounterfactuals() { return counterfactuals; }
    public void setCounterfactuals(List<Map<String, Object>> counterfactuals) { this.counterfactuals = counterfactuals; }
    public List<String> getTopReasons() { return topReasons; }
    public void setTopReasons(List<String> topReasons) { this.topReasons = topReasons; }
    public String getWhatIfSummary() { return whatIfSummary; }
    public void setWhatIfSummary(String whatIfSummary) { this.whatIfSummary = whatIfSummary; }
}
