# EduNexus: Student-Teacher Learning Platform

Matches your exact resume stack:
- **Spring Boot + Spring Data JPA** Backend (`Port 8080`)
- **Python FastAPI + Scikit-learn Random Forest** Risk Predictor (`Port 8000`)
- **Gemini API** AI Doubt-Solving Assistant (`POST /api/doubts/ask`)

## How to Run in VS Code
1. **Terminal 1 (Python FastAPI ML Service):**
   ```bash
   cd ml-service
   pip install -r requirements.txt
   python -m uvicorn main:app --reload --port 8000
   ```
2. **Terminal 2 (Java Spring Boot Backend):**
   ```bash
   cd springboot-backend
   mvn spring-boot:run
   ```
3. Open **`http://localhost:8080`** in your browser!
