# Learning Path Advisor — AI Tutor for Personalized Student Learning Recommendations

## The Core Idea
This system is not simply an AI chatbot. It first assesses the student's knowledge, identifies their learning gaps, creates a personalized learning path, continuously monitors their performance, and dynamically adjusts recommendations as they improve or struggle. That adaptive cycle — assess → recommend → practice → re-assess → adjust — is what differentiates it from just using a generic chatbot.

## Problem Statement
Students learn at different paces and often don't know exactly where their weak points are or what to study next. A generic, one-size-fits-all learning path leaves struggling students behind and fails to challenge stronger ones — and a plain Q&A chatbot doesn't track any of that over time.

## Feature List & Implementation Notes

| # | Feature | Status |
|---|---|---|
| 1 | AI Personalized Learning Path | Full — subject, goal, level, and hours/day generate a staged roadmap with time estimates |
| 2 | AI Student Knowledge Assessment | Full — diagnostic quiz per subject, scored per topic |
| 3 | Adaptive Learning Recommendations | Full — repeated failures on a topic escalate its priority to "Urgent" |
| 4 | Skill/Topic Gap Analyzer | Full — Strong / Weak / Missing / Recommended breakdown per subject |
| 5 | Personalized Study Plan | Full — Quick Daily Plan + Exam Countdown Plan (using exam date & hours/day) |
| 6 | AI Quiz Generator | Full — MCQ, True/False, and Scenario-based questions; adaptive difficulty option |
| 7 | AI Doubt Solver / Tutor Chatbot | Full — free-text Q&A, inline "quiz me on X", and Explain Simply / Give Example / Explain Step-by-Step modes |
| 8 | Learning Style Personalization | Full — Visual / Example-based / Practice-based / Reading-based adjusts resource phrasing |
| 9 | Progress Tracking Dashboard | Full — score-by-topic chart, score trend, study time, streak |
| 10 | AI Performance Prediction | Full — On Track / At Risk / Needs Improvement, based on recent scores + study recency |
| 11 | Smart Revision System | Full — flags weak topics and topics unrevised for 7+ days, generates a targeted quiz |
| 12 | Personalized Resource Recommendation | Full — phrasing adapts to skill level and learning style |
| 13 | AI-generated Practice Exercises | Full — Quiz Generator and Revision both target weak topics specifically |
| 14 | Achievement & Motivation System | Full — badges for quiz counts, topics mastered, and study streaks |
| 15 | Multilingual Learning (English/Urdu/Roman Urdu) | Partial — chatbot's ~15 core concepts are translated into Roman Urdu and Urdu; less common terms fall back to English (clearly noted in-app, not silently wrong) |
| 16 | Teacher/Instructor Dashboard | Full — separate teacher account type; view all students' progress, status, and common weak topics |
| 17 | AI Early-Warning System | Full — flags students with 5+ days of no study activity or two consecutive failing scores on the same topic |
| 18 | Explain My Mistake | Full — wrong answers show why it's wrong, a concept refresher, and a worked example, not just "Incorrect" |

## Technology Stack
- **Language:** Python
- **Frontend & UI:** Streamlit (multi-page app with role-based navigation, native chat interface for the tutor)
- **Data & Charts:** Pandas, Streamlit's built-in bar/line charts
- **Database:** SQLite (local file `tutor_app.db`, created automatically on first run)
- **Security:** Passwords hashed with SHA-256 before storage
- **AI Logic:** Rule-based diagnostic scoring, gap analysis, adaptive difficulty selection, performance prediction, and a keyword-matching multilingual tutor chatbot — no external API key required

## How to Run

1. **Install dependencies:**
   ```
   pip install streamlit pandas
   ```
2. **Navigate to the project folder:**
   ```
   cd ai_tutor_project
   ```
3. **Run the app:**
   ```
   streamlit run app.py
   ```
4. A browser window opens automatically. If not, copy the **Local URL** printed in the terminal (e.g. `http://localhost:8501`) into your browser.

## User Flow (Student)
1. **Sign up** as a Student (or **log in**).
2. Fill in your **student profile** (name, class, subjects, skill level, learning style, goal, exam date, hours/day).
3. Generate your **AI Learning Path**, then take the **AI Assessment** for a subject.
4. Check your **Gap Analyzer** and **Overview** for weak/strong/missing topics and the next recommended focus.
5. Practice via the **Quiz Generator**, ask the **AI Tutor**, follow your **Study Plan**, and catch up on flagged items in **Revision**.
6. Track everything on the **Progress** dashboard and unlock **Achievements**.

## User Flow (Teacher)
1. **Sign up** as a Teacher (or **log in**).
2. Enter your name.
3. View the **Instructor Dashboard**: every student's average score, performance status, weak topics, and last-active date, plus a chart of the most common weak topics across all students and a flagged list of at-risk students.

## How It Works (Technical Notes)
- Session flow uses Streamlit's `session_state`: `auth` → `details`/`teacher_details` → `app`/`teacher_app` (multi-page dashboards navigated via the sidebar for students).
- Each subject has 3 topics; each topic has 4 questions (2 MCQ, 1 True/False, 1 Scenario-based). The diagnostic assessment uses 3 core questions per topic (9 per subject); the Quiz Generator and Revision system can pull from all 4, filtered by type and difficulty.
- All quiz results are stored in the `quiz_attempts` table (tagged `assessment` or `practice`, with topic, difficulty, and question type), so recommendations, the gap analyzer, and the dashboard always reflect the latest data — even across sessions.
- **Adaptive Recommendations:** weak topics (< 50%) are prioritized; topics failed twice or more are escalated to "Urgent" priority.
- **Gap Analyzer:** compares attempted topics against the full topic list for a subject to separate Strong (≥75%), Weak (<50%), and Missing (never attempted) topics.
- **Performance Prediction:** combines the average of the last 3 quiz scores with recent study-log activity to classify a student as On Track, At Risk, or Needs Improvement.
- **Smart Revision:** flags any weak topic, plus any topic not attempted again in 7+ days, and lets the student generate a fresh quiz on it immediately.
- **Study Plan:** a "Quick Daily Plan" (30/20/15/10-minute time blocks around the current weakest topic) and an "Exam Countdown Plan" (a day-by-day table spanning until the student's exam date, cycling through weak → missing → remaining topics).
- **Early-Warning System:** derives alerts from study-log recency (5+ day gap) and repeated topic failures (2 consecutive attempts under 50%); shown on the student's Overview and aggregated on the Teacher Dashboard.
- **Achievements:** badges are computed on the fly from quiz and study-log history — no separate tracking table needed.
- **Multilingual Chatbot:** `CHATBOT_KB` stores English/Roman Urdu/Urdu text per concept; `get_kb_text()` falls back to English when a translation isn't available yet, so the bot never silently gives a wrong-language answer.

## Optional Upgrade: Connecting a Real AI Model
The chatbot currently uses rule-based keyword matching so the project runs with zero API cost or setup. To connect a real large language model for open-ended questions beyond the built-in knowledge base, `chatbot_lookup()` is the natural place to add an API call to a provider like OpenAI or Anthropic — worth mentioning as "future work" in your presentation.

## Possible Extensions
- Expand the question bank with more topics, randomized ordering, and a larger pool per difficulty.
- Full translation coverage for all chatbot concepts, plus translating UI labels themselves.
- Password reset / email verification.
- Deploy to Streamlit Community Cloud for access from any device without local setup.
- Replace the rule-based chatbot with a real LLM-backed tutor for genuinely open-ended Q&A.
