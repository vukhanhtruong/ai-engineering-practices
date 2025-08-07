# 📄 Product Requirements Document (PRD)

## 📌 Product Name: **CVMatchPro**

## 🧠 Objective:

Build an AI-powered application using **AutoGen** to analyze a candidate's CV against a job description (JD), generate a **match analysis report**, and create a **tailored interview question bank** if the candidate is a potential fit.

---

## 🧑‍💻 Target Users:

- Recruiters and hiring managers
- Technical interviewers
- HR teams in tech companies
- ATS (Applicant Tracking System) integrators

---

## ✨ Key Features:

### 1. CV & JD Input

- Upload or paste a CV (PDF or text)
- Upload or paste a Job Description (JD)

---

### 2. CV-JD Matching Engine

- Extract structured data from both CV and JD
- Perform skill and experience comparison
- Return a **match percentage**
- Provide **detailed reasoning** for matches and mismatches

---

### 3. Match Analysis Report

- Display:
  - Overall match score (e.g., 82%)
  - Subscores (skills, experience, domain, leadership, etc.)
  - Matching highlights
  - Gaps & concerns
  - Recommendations (if needed)

- Output format: Web interface + downloadable PDF

---

### 4. Interview Question Bank Generator

- Generate 3–7 questions per relevant section based on JD and CV
- Sections include:
  - Behavioral
  - Coding
  - System Design
  - Object-Oriented Design
  - Relevant Programming language (either Java or NodeJS or whatever programming language)
  - ML System Design (if relevant)
  - Mobile System Design (if relevant)
  - Generative AI Design (if relevant)
  - Databases
  - DevOps

---

## ⚙️ Agents (AutoGen Architecture)

1. **InputParserAgent**
   - Extracts key data from CV and JD
   - Converts text into structured JSON

2. **MatcherAgent**
   - Compares CV and JD fields
   - Computes match scores and reasons

3. **ReportGeneratorAgent**
   - Generates formatted match report with insights

4. **InterviewQBAgent**
   - Builds custom interview questions based on match, JD, and candidate experience

5. **TechnicalAgent**
   - This agent has relevant technical skills and will do review questions bank of InterviewQBAgent
   - Modify or add new questions into the questions bank if needed

6. **ControllerAgent**
   - Manages flow between all agents

---

## ✅ Acceptance Criteria

- User can upload both CV and JD
- App returns structured report with ≥ 4 insights
- Match score is displayed clearly
- If match ≥ threshold (e.g., 70%), question bank is generated
- Questions are relevant to JD and candidate profile

---

## 🧪 Scope

- Text input only (PDF parsing optional in v1)
- Output: Plain text report and questions
- No authentication or persistent storage
- PDF parsing (preferable github.com/microsoft/markitdown) and document upload
- Integration with LinkedIn or ATS
- Multi-CV batch processing
- Recruiter dashboard with history tracking

---
