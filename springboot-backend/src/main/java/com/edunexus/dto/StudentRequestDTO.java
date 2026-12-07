package com.edunexus.dto;

public class StudentRequestDTO {
    private String studentName;
    private String rollNumber;
    private double attendancePercentage;
    private double internalMarks;
    private double assignmentCompletion;
    private double tardinessRate = 5.0;
    private double gpaCurrent = 2.8;
    private double gpaPrevious = 2.8;
    private int suspensionsCount = 0;
    private int unexpectedTransfers = 0;
    private int everRetained = 0;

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
}
