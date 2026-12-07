package com.edunexus.entity;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.annotation.JsonRawValue;
import jakarta.persistence.*;

@Entity
@Table(name = "student_records")
public class StudentRecord {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String studentName;
    private String rollNumber;
    private double attendancePercentage;
    private double internalMarks;
    private double assignmentCompletion;
    private double tardinessRate;
    private double gpaCurrent;
    private double gpaPrevious;
    private int suspensionsCount;
    private int unexpectedTransfers;
    private int everRetained;
    private String riskLevel;
    private double riskProbability;

    @Column(length = 1000)
    private String aiAdvice;

    @Lob
    @Column(columnDefinition = "TEXT")
    @JsonProperty("shapExplanation")
    @JsonRawValue
    private String shapExplanationJson;

    @Lob
    @Column(columnDefinition = "TEXT")
    @JsonProperty("counterfactuals")
    @JsonRawValue
    private String counterfactualsJson;

    public StudentRecord() {}

    public Long getId() { return id; }
    public void setId(Long id) { this.id = id; }
    public String getStudentName() { return studentName; }
    public void setStudentName(String studentName) { this.studentName = studentName; }
    public String getRollNumber() { return rollNumber; }
    public void setRollNumber(String rollNumber) { this.rollNumber = rollNumber; }
    public double getAttendancePercentage() { return attendancePercentage; }
    public void setAttendancePercentage(double attendancePercentage) { this.attendancePercentage = attendancePercentage; }
    public double getInternalMarks() { return internalMarks; }
    public void setInternalMarks(double internalMarks) { this.internalMarks = internalMarks; }
    public double getAssignmentCompletion() { return assignmentCompletion; }
    public void setAssignmentCompletion(double assignmentCompletion) { this.assignmentCompletion = assignmentCompletion; }
    public double getTardinessRate() { return tardinessRate; }
    public void setTardinessRate(double tardinessRate) { this.tardinessRate = tardinessRate; }
    public double getGpaCurrent() { return gpaCurrent; }
    public void setGpaCurrent(double gpaCurrent) { this.gpaCurrent = gpaCurrent; }
    public double getGpaPrevious() { return gpaPrevious; }
    public void setGpaPrevious(double gpaPrevious) { this.gpaPrevious = gpaPrevious; }
    public int getSuspensionsCount() { return suspensionsCount; }
    public void setSuspensionsCount(int suspensionsCount) { this.suspensionsCount = suspensionsCount; }
    public int getUnexpectedTransfers() { return unexpectedTransfers; }
    public void setUnexpectedTransfers(int unexpectedTransfers) { this.unexpectedTransfers = unexpectedTransfers; }
    public int getEverRetained() { return everRetained; }
    public void setEverRetained(int everRetained) { this.everRetained = everRetained; }
    public String getRiskLevel() { return riskLevel; }
    public void setRiskLevel(String riskLevel) { this.riskLevel = riskLevel; }
    public double getRiskProbability() { return riskProbability; }
    public void setRiskProbability(double riskProbability) { this.riskProbability = riskProbability; }
    public String getAiAdvice() { return aiAdvice; }
    public void setAiAdvice(String aiAdvice) { this.aiAdvice = aiAdvice; }
    public String getShapExplanationJson() { return shapExplanationJson; }
    public void setShapExplanationJson(String shapExplanationJson) { this.shapExplanationJson = shapExplanationJson; }
    public String getCounterfactualsJson() { return counterfactualsJson; }
    public void setCounterfactualsJson(String counterfactualsJson) { this.counterfactualsJson = counterfactualsJson; }
}
