package com.edunexus.service;

import com.edunexus.dto.MlPredictionResponseDTO;
import com.edunexus.dto.StudentRequestDTO;
import com.edunexus.entity.StudentRecord;
import com.edunexus.repository.StudentRecordRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestTemplate;

import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

@Service
public class StudentRiskService {

    private final StudentRecordRepository repository;
    private final RestTemplate restTemplate;
    private final ObjectMapper objectMapper;

    @Value("${ml.service.url}")
    private String mlServiceUrl;

    public StudentRiskService(StudentRecordRepository repository, RestTemplate restTemplate, ObjectMapper objectMapper) {
        this.repository = repository;
        this.restTemplate = restTemplate;
        this.objectMapper = objectMapper;
    }

    public StudentRecord evaluateAndSaveStudent(StudentRequestDTO request) {
        Map<String, Object> mlPayload = new HashMap<>();
        mlPayload.put("attendance_percentage", request.getAttendancePercentage());
        mlPayload.put("internal_marks", request.getInternalMarks());
        mlPayload.put("assignment_completion", request.getAssignmentCompletion());
        mlPayload.put("tardiness_rate", request.getTardinessRate());
        mlPayload.put("gpa_current", request.getGpaCurrent());
        mlPayload.put("gpa_previous", request.getGpaPrevious());
        mlPayload.put("suspensions_count", request.getSuspensionsCount());
        mlPayload.put("unexpected_transfers", request.getUnexpectedTransfers());
        mlPayload.put("ever_retained", request.getEverRetained());

        String riskLevel;
        double riskProb;
        String aiAdvice;
        String shapJson = null;
        String cfJson = null;

        try {
            MlPredictionResponseDTO mlResponse = restTemplate.postForObject(
                    mlServiceUrl, mlPayload, MlPredictionResponseDTO.class
            );
            riskLevel = (mlResponse != null) ? mlResponse.getRiskLevel() : "SAFE";
            riskProb = (mlResponse != null) ? mlResponse.getRiskProbability() : 0.0;
            aiAdvice = (mlResponse != null && mlResponse.getWhatIfSummary() != null)
                    ? mlResponse.getWhatIfSummary()
                    : (riskLevel.startsWith("HIGH_RISK")
                        ? "Schedule faculty mentoring and raise attendance above 75%."
                        : "Keep up the consistent academic performance!");

            if (mlResponse != null && mlResponse.getShapExplanation() != null) {
                shapJson = objectMapper.writeValueAsString(mlResponse.getShapExplanation());
            }
            if (mlResponse != null && mlResponse.getCounterfactuals() != null) {
                cfJson = objectMapper.writeValueAsString(mlResponse.getCounterfactuals());
            }
        } catch (Exception ex) {
            boolean fallbackRisk = request.getAttendancePercentage() < 65 || request.getInternalMarks() < 24 || request.getGpaCurrent() < 2.0;
            riskLevel = fallbackRisk ? "HIGH_RISK (Fallback)" : "SAFE (Fallback)";
            riskProb = fallbackRisk ? 0.85 : 0.15;
            aiAdvice = fallbackRisk
                    ? "ML service unavailable. Raising attendance above 75% and internal marks above 25 is recommended."
                    : "Keep up the consistent academic performance!";
        }

        StudentRecord record = new StudentRecord();
        record.setStudentName(request.getStudentName());
        record.setRollNumber(request.getRollNumber());
        record.setAttendancePercentage(request.getAttendancePercentage());
        record.setInternalMarks(request.getInternalMarks());
        record.setAssignmentCompletion(request.getAssignmentCompletion());
        record.setTardinessRate(request.getTardinessRate());
        record.setGpaCurrent(request.getGpaCurrent());
        record.setGpaPrevious(request.getGpaPrevious());
        record.setSuspensionsCount(request.getSuspensionsCount());
        record.setUnexpectedTransfers(request.getUnexpectedTransfers());
        record.setEverRetained(request.getEverRetained());
        record.setRiskLevel(riskLevel);
        record.setRiskProbability(riskProb);
        record.setAiAdvice(aiAdvice);
        record.setShapExplanationJson(shapJson);
        record.setCounterfactualsJson(cfJson);

        return repository.save(record);
    }

    public List<StudentRecord> getAllRecords() {
        return repository.findAll();
    }

    public List<StudentRecord> getTopKAtRisk(double topPercent) {
        List<StudentRecord> sorted = repository.findAll().stream()
                .sorted(Comparator.comparingDouble(StudentRecord::getRiskProbability).reversed())
                .toList();
        if (sorted.isEmpty() || topPercent >= 100.0) {
            return sorted;
        }
        int k = Math.max(1, (int) Math.ceil(sorted.size() * (topPercent / 100.0)));
        return sorted.subList(0, Math.min(k, sorted.size()));
    }

    @SuppressWarnings("unchecked")
    public Map<String, Object> getModelEvaluation() {
        String evalUrl = mlServiceUrl.replace("/predict-risk", "/evaluation");
        try {
            return restTemplate.getForObject(evalUrl, Map.class);
        } catch (Exception ex) {
            return Map.of("error", "ML evaluation service unavailable");
        }
    }
}
