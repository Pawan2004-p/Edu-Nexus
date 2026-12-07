package com.edunexus.controller;

import com.edunexus.dto.StudentRequestDTO;
import com.edunexus.entity.StudentRecord;
import com.edunexus.service.GeminiDoubtService;
import com.edunexus.service.StudentRiskService;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@CrossOrigin(origins = "*")
public class StudentController {

    private final StudentRiskService studentRiskService;
    private final GeminiDoubtService geminiDoubtService;

    public StudentController(StudentRiskService studentRiskService, GeminiDoubtService geminiDoubtService) {
        this.studentRiskService = studentRiskService;
        this.geminiDoubtService = geminiDoubtService;
    }

    @PostMapping("/students/evaluate")
    public ResponseEntity<StudentRecord> evaluateStudent(@RequestBody StudentRequestDTO request) {
        return ResponseEntity.ok(studentRiskService.evaluateAndSaveStudent(request));
    }

    @GetMapping("/students")
    public ResponseEntity<List<StudentRecord>> getAllStudents() {
        return ResponseEntity.ok(studentRiskService.getAllRecords());
    }

    @GetMapping("/students/top-risk")
    public ResponseEntity<List<StudentRecord>> getTopRiskStudents(
            @RequestParam(defaultValue = "20") double percent) {
        return ResponseEntity.ok(studentRiskService.getTopKAtRisk(percent));
    }

    @GetMapping("/model/evaluation")
    public ResponseEntity<Map<String, Object>> getModelEvaluation() {
        return ResponseEntity.ok(studentRiskService.getModelEvaluation());
    }

    @PostMapping("/doubts/ask")
    public ResponseEntity<Map<String, String>> askDoubt(@RequestBody Map<String, String> payload) {
        String question = payload.getOrDefault("question", "");
        String answer = geminiDoubtService.solveDoubt(question);
        return ResponseEntity.ok(Map.of("question", question, "answer", answer));
    }
}
