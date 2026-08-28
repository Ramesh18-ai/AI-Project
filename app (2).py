import streamlit as st
import sqlite3
import hashlib
import random
import pandas as pd
from datetime import datetime, date, timedelta
from collections import Counter

# ----------------------------------------------------------------------------
# PAGE CONFIG
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Learning Path Advisor", page_icon="📘", layout="wide")

DB_PATH = "tutor_app.db"

# ----------------------------------------------------------------------------
# SUBMISSION DETAILS — fill in your own info here
# ----------------------------------------------------------------------------
STUDENT_NAME = "Your Name"
ROLL_NUMBER = "Your Roll Number"
COURSE_NAME = "Your Course / Class"

# ----------------------------------------------------------------------------
# CUSTOM STYLING
# ----------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
    #MainMenu, footer, header {visibility: hidden;}
    .block-container { padding-top: 2rem; max-width: 1180px; }
    .app-header {
        display: flex; align-items: center; gap: 14px;
        padding: 1.4rem 1.8rem;
        background: linear-gradient(135deg, #1e3a5f 0%, #2c5282 100%);
        border-radius: 12px; margin-bottom: 1.6rem;
        box-shadow: 0 4px 14px rgba(30, 58, 95, 0.25);
    }
    .app-header h1 { color: #ffffff; font-size: 1.55rem; font-weight: 700; margin: 0; letter-spacing: -0.3px; }
    .app-header p { color: #cfe0f2; margin: 0; font-size: 0.92rem; font-weight: 400; }
    div[data-testid="stForm"] {
        background-color: #f8fafc; padding: 1.6rem 1.8rem;
        border-radius: 10px; border: 1px solid #e2e8f0;
    }
    .stButton > button, .stFormSubmitButton > button {
        background-color: #1e3a5f; color: white; border-radius: 6px; border: none;
        padding: 0.5rem 1.2rem; font-weight: 600; transition: background-color 0.15s ease;
    }
    .stButton > button:hover, .stFormSubmitButton > button:hover { background-color: #2c5282; color: white; }
    div[data-testid="stMetric"] {
        background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 0.8rem;
    }
    .plan-item {
        background-color: #f8fafc; border-left: 4px solid #2c5282;
        padding: 0.7rem 1rem; margin-bottom: 0.6rem; border-radius: 4px;
    }
    .path-step {
        background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px;
        padding: 0.9rem 1.1rem; margin-bottom: 0.5rem;
    }
    .badge-card {
        display: inline-block; background-color: #f0fff4; border: 1px solid #9ae6b4;
        border-radius: 8px; padding: 0.6rem 1rem; margin: 0.25rem; text-align: center;
    }
    .badge-locked {
        background-color: #f7fafc; border: 1px dashed #cbd5e0; color: #a0aec0;
    }
    .alert-box {
        background-color: #fff5f5; border-left: 4px solid #c53030;
        padding: 0.6rem 1rem; margin-bottom: 0.5rem; border-radius: 4px; color: #742a2a;
    }
    .tag-weak { color: #c53030; font-weight: 600; }
    .tag-strong { color: #2f855a; font-weight: 600; }
    .tag-neutral { color: #b7791f; font-weight: 600; }
    .tag-missing { color: #718096; font-weight: 600; }
    .footer-note {
        text-align: center; color: #94a3b8; font-size: 0.78rem;
        margin-top: 3rem; padding-top: 1rem; border-top: 1px solid #e2e8f0;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# DATABASE SETUP
# ----------------------------------------------------------------------------
def get_conn():
    return sqlite3.connect(DB_PATH, check_same_thread=False)

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("""CREATE TABLE IF NOT EXISTS users (
        username TEXT PRIMARY KEY, password_hash TEXT NOT NULL, role TEXT DEFAULT 'student')""")
    c.execute("""CREATE TABLE IF NOT EXISTS profiles (
        username TEXT PRIMARY KEY, full_name TEXT, education_class TEXT,
        subjects TEXT, primary_subject TEXT, skill_level TEXT, learning_goals TEXT,
        learning_style TEXT, exam_date TEXT, hours_per_day REAL,
        FOREIGN KEY(username) REFERENCES users(username))""")
    c.execute("""CREATE TABLE IF NOT EXISTS quiz_attempts (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, subject TEXT, topic TEXT,
        quiz_type TEXT, qtype TEXT, difficulty TEXT, correct INTEGER, total INTEGER,
        score REAL, taken_at TEXT,
        FOREIGN KEY(username) REFERENCES users(username))""")
    c.execute("""CREATE TABLE IF NOT EXISTS study_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT, subject TEXT,
        minutes INTEGER, log_date TEXT,
        FOREIGN KEY(username) REFERENCES users(username))""")
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password, role="student"):
    conn = get_conn(); c = conn.cursor()
    try:
        c.execute("INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)",
                   (username, hash_password(password), role))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False
    finally:
        conn.close()

def verify_user(username, password):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT password_hash FROM users WHERE username = ?", (username,))
    row = c.fetchone(); conn.close()
    return row is not None and row[0] == hash_password(password)

def get_user_role(username):
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT role FROM users WHERE username = ?", (username,))
    row = c.fetchone(); conn.close()
    return row[0] if row else "student"

def get_all_students():
    conn = get_conn(); c = conn.cursor()
    c.execute("SELECT username FROM users WHERE role = 'student'")
    rows = c.fetchall(); conn.close()
    return [r[0] for r in rows]

def save_profile(username, full_name, education_class, subjects, primary_subject,
                  skill_level, learning_goals, learning_style, exam_date, hours_per_day):
    conn = get_conn(); c = conn.cursor()
    c.execute("""INSERT INTO profiles (username, full_name, education_class, subjects, primary_subject,
                 skill_level, learning_goals, learning_style, exam_date, hours_per_day)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(username) DO UPDATE SET
            full_name=excluded.full_name, education_class=excluded.education_class,
            subjects=excluded.subjects, primary_subject=excluded.primary_subject,
            skill_level=excluded.skill_level, learning_goals=excluded.learning_goals,
            learning_style=excluded.learning_style, exam_date=excluded.exam_date,
            hours_per_day=excluded.hours_per_day""",
        (username, full_name, education_class, subjects, primary_subject,
         skill_level, learning_goals, learning_style, exam_date, hours_per_day))
    conn.commit(); conn.close()

def save_teacher_profile(username, full_name):
    conn = get_conn(); c = conn.cursor()
    c.execute("""INSERT INTO profiles (username, full_name) VALUES (?, ?)
        ON CONFLICT(username) DO UPDATE SET full_name=excluded.full_name""",
        (username, full_name))
    conn.commit(); conn.close()

def get_profile(username):
    conn = get_conn(); c = conn.cursor()
    c.execute("""SELECT full_name, education_class, subjects, primary_subject, skill_level,
                 learning_goals, learning_style, exam_date, hours_per_day
                 FROM profiles WHERE username = ?""", (username,))
    row = c.fetchone(); conn.close()
    return row

def save_quiz_attempt(username, subject, topic, quiz_type, qtype, difficulty, correct, total):
    score = round((correct / total) * 100, 1) if total else 0
    conn = get_conn(); c = conn.cursor()
    c.execute("""INSERT INTO quiz_attempts (username, subject, topic, quiz_type, qtype, difficulty,
                 correct, total, score, taken_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (username, subject, topic, quiz_type, qtype, difficulty, correct, total, score,
         datetime.now().strftime("%Y-%m-%d %H:%M")))
    conn.commit(); conn.close()
    return score

def get_attempts_df(username):
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM quiz_attempts WHERE username = ? ORDER BY taken_at", conn, params=(username,))
    conn.close()
    return df

def get_latest_topic_scores(username, subject, quiz_type=None):
    df = get_attempts_df(username)
    if df.empty:
        return {}
    df = df[df.subject == subject]
    if quiz_type:
        df = df[df.quiz_type == quiz_type]
    if df.empty:
        return {}
    latest = df.sort_values("taken_at").groupby("topic").tail(1)
    return dict(zip(latest.topic, latest.score))

def get_topic_fail_counts(username, subject):
    df = get_attempts_df(username)
    if df.empty:
        return {}
    df = df[(df.subject == subject) & (df.score < 50)]
    return df.groupby("topic").size().to_dict()

def log_study_time(username, subject, minutes, log_date):
    conn = get_conn(); c = conn.cursor()
    c.execute("INSERT INTO study_log (username, subject, minutes, log_date) VALUES (?, ?, ?, ?)",
               (username, subject, minutes, log_date))
    conn.commit(); conn.close()

def get_study_df(username):
    conn = get_conn()
    df = pd.read_sql_query("SELECT * FROM study_log WHERE username = ?", conn, params=(username,))
    conn.close()
    return df

init_db()

# ----------------------------------------------------------------------------
# CONTENT: SUBJECTS, TOPICS, QUESTION BANK, RESOURCES
# ----------------------------------------------------------------------------
SUBJECTS = ["Python Programming", "Data Science", "Web Development", "Mathematics"]
SKILL_LEVELS = ["Beginner", "Intermediate", "Advanced"]
LEARNING_STYLES = ["Visual", "Example-based", "Practice-based", "Reading-based"]
LANGUAGES = {"English": "en", "Roman Urdu": "roman_ur", "Urdu": "ur"}

TOPICS = {
    "Python Programming": ["Basics & Loops", "Functions & OOP", "Data Structures & Algorithms"],
    "Data Science": ["Data Wrangling (Pandas)", "Exploratory Data Analysis", "Machine Learning Basics"],
    "Web Development": ["HTML & CSS", "JavaScript", "Frameworks & Backend"],
    "Mathematics": ["Algebra", "Calculus", "Linear Algebra"],
}

RESOURCES = {
    "Python Programming": {
        "Basics & Loops": "Review variables, data types, if/else, and for/while loops. Practice writing small scripts.",
        "Functions & OOP": "Learn to write reusable functions and build classes/objects with attributes and methods.",
        "Data Structures & Algorithms": "Study lists, dicts, sets, stacks/queues, and basic sorting/searching algorithms.",
    },
    "Data Science": {
        "Data Wrangling (Pandas)": "Practice loading, cleaning, filtering, and transforming data using Pandas DataFrames.",
        "Exploratory Data Analysis": "Learn to summarize data statistically and visualize it with Matplotlib/Seaborn.",
        "Machine Learning Basics": "Study train/test splits, model fitting, and evaluation metrics using Scikit-learn.",
    },
    "Web Development": {
        "HTML & CSS": "Practice page structure with HTML and styling/layout with CSS (flexbox, grid).",
        "JavaScript": "Learn variables, functions, DOM manipulation, and event handling in JavaScript.",
        "Frameworks & Backend": "Explore a frontend framework (e.g. React) and a backend framework (Flask/Django/Node).",
    },
    "Mathematics": {
        "Algebra": "Revise algebraic manipulation, solving linear equations, and graphing.",
        "Calculus": "Learn limits, derivatives, and their real-world applications.",
        "Linear Algebra": "Study matrices, vectors, and operations relevant to machine learning.",
    },
}

# Concept keyword used to pull chatbot explanations for a given topic (used in
# "Explain My Mistake", Gap Analyzer suggestions, and Study Plan concept notes).
TOPIC_CONCEPT_KEYWORD = {
    ("Python Programming", "Basics & Loops"): "loop",
    ("Python Programming", "Functions & OOP"): "function",
    ("Python Programming", "Data Structures & Algorithms"): "list",
    ("Data Science", "Data Wrangling (Pandas)"): "pandas",
    ("Data Science", "Exploratory Data Analysis"): "eda",
    ("Data Science", "Machine Learning Basics"): "machine learning",
    ("Web Development", "HTML & CSS"): "html",
    ("Web Development", "JavaScript"): "javascript",
    ("Web Development", "Frameworks & Backend"): "api",
    ("Mathematics", "Algebra"): "algebra",
    ("Mathematics", "Calculus"): "derivative",
    ("Mathematics", "Linear Algebra"): "matrix",
}

# Each question: q, options (a-d), answer letter, difficulty, qtype, explanation
QUESTION_BANK = {
    "Python Programming": {
        "Basics & Loops": [
            {"q": "Which keyword starts a loop that repeats while a condition is true?", "options": ["a) for", "b) while", "c) loop", "d) repeat"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "The 'while' keyword repeats a block as long as its condition stays true."},
            {"q": "What does range(5) produce?", "options": ["a) 1 to 5", "b) 0 to 4", "c) 0 to 5", "d) 1 to 4"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "range(5) generates 0, 1, 2, 3, 4 — five values starting at 0."},
            {"q": "True or False: In Python, indentation is used to define code blocks.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Python uses indentation (not braces) to define the scope of loops, functions, and conditionals."},
            {"q": "Scenario: You need to print numbers 0, 1, 2 with no spaces between them. What is the output of: for i in range(3): print(i, end='')?", "options": ["a) 123", "b) 012", "c) 0123", "d) 321"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "The loop prints 0, 1, 2 concatenated as '012' since end='' removes the newline."},
        ],
        "Functions & OOP": [
            {"q": "Which keyword defines a function in Python?", "options": ["a) func", "b) def", "c) function", "d) lambda"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "'def' is used to define a function."},
            {"q": "What is 'self' used for inside a class method?", "options": ["a) Refers to the class itself", "b) Refers to the current instance", "c) A reserved variable with no use", "d) Refers to the parent class"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "'self' refers to the specific object (instance) the method is being called on."},
            {"q": "True or False: A class can have multiple methods.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Classes commonly define many methods, each representing a different behavior."},
            {"q": "Scenario: You're building a BankAccount class and need code to run automatically when a new account object is created. Which method should you use?", "options": ["a) __str__", "b) __init__", "c) __main__", "d) __del__"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "__init__ is the constructor, run automatically when a new object is created."},
        ],
        "Data Structures & Algorithms": [
            {"q": "Which data structure uses key-value pairs?", "options": ["a) list", "b) tuple", "c) dictionary", "d) set"], "answer": "c", "difficulty": "Easy", "qtype": "MCQ", "explanation": "A dictionary stores data as key-value pairs."},
            {"q": "What is the time complexity of binary search on a sorted list?", "options": ["a) O(n)", "b) O(n^2)", "c) O(log n)", "d) O(1)"], "answer": "c", "difficulty": "Medium", "qtype": "MCQ", "explanation": "Binary search halves the search space each step, giving O(log n)."},
            {"q": "True or False: A queue follows First-In-First-Out (FIFO) order.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "A queue processes items in the order they arrived — first in, first out."},
            {"q": "Scenario: You need undo functionality where the most recent action is undone first. Which structure fits best?", "options": ["a) Queue", "b) Stack", "c) Dictionary", "d) Sorted list"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "A stack removes the most recently added item first (LIFO) — ideal for undo functionality."},
        ],
    },
    "Data Science": {
        "Data Wrangling (Pandas)": [
            {"q": "Which library provides the DataFrame structure?", "options": ["a) NumPy", "b) Pandas", "c) Flask", "d) Matplotlib"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "Pandas provides the DataFrame, a table-like data structure."},
            {"q": "Which method removes rows with missing values in Pandas?", "options": ["a) drop()", "b) dropna()", "c) removeNull()", "d) clean()"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "dropna() removes rows or columns containing missing (NaN) values."},
            {"q": "True or False: A Pandas Series is a 2-dimensional data structure.", "options": ["a) True", "b) False"], "answer": "b", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "A Series is 1-dimensional; a DataFrame (made of multiple Series) is 2-dimensional."},
            {"q": "Scenario: You want the average sales per region from a sales DataFrame. Which approach is correct?", "options": ["a) df.sort_values('region')", "b) df.groupby('region')['sales'].mean()", "c) df.drop('region')", "d) df.head('region')"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "groupby() groups rows sharing a value, then mean() aggregates each group's values."},
        ],
        "Exploratory Data Analysis": [
            {"q": "What does EDA stand for?", "options": ["a) Extended Data Array", "b) Exploratory Data Analysis", "c) Efficient Data Algorithm", "d) External Data Access"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "EDA stands for Exploratory Data Analysis — summarizing and visualizing data before modeling."},
            {"q": "Which chart best shows the distribution of a single numeric variable?", "options": ["a) Pie chart", "b) Histogram", "c) Bar chart", "d) Scatter plot"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "A histogram shows how values of one numeric variable are distributed."},
            {"q": "True or False: Boxplots can help identify outliers.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Boxplots visually flag points far outside the typical range as potential outliers."},
            {"q": "Scenario: Your dataset's average income is much higher than its median income. What does this suggest?", "options": ["a) Data is perfectly symmetric", "b) A few very high incomes are skewing the mean", "c) The data has no variation", "d) The median is wrong"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "The mean is pulled by extreme values (outliers); a large mean-median gap suggests skew from high outliers."},
        ],
        "Machine Learning Basics": [
            {"q": "Which library is commonly used to build ML models in Python?", "options": ["a) Scikit-learn", "b) BeautifulSoup", "c) Requests", "d) Streamlit"], "answer": "a", "difficulty": "Easy", "qtype": "MCQ", "explanation": "Scikit-learn provides ready-made tools for building and evaluating ML models."},
            {"q": "What is 'overfitting'?", "options": ["a) Model performs well on new data", "b) Model is too simple", "c) Model memorizes training data but performs poorly on new data", "d) Model has no parameters"], "answer": "c", "difficulty": "Medium", "qtype": "MCQ", "explanation": "Overfitting means the model has learned the training data too specifically to generalize well."},
            {"q": "True or False: More training data always guarantees a better model.", "options": ["a) True", "b) False"], "answer": "b", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Data quality, relevant features, and correct modeling matter too — more data alone doesn't guarantee improvement."},
            {"q": "Scenario: Your model scores 98% on training data but only 60% on test data. What is the likely issue?", "options": ["a) Underfitting", "b) Overfitting", "c) Perfect model", "d) Data leakage prevention"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "A big gap between training and test performance is the classic sign of overfitting."},
        ],
    },
    "Web Development": {
        "HTML & CSS": [
            {"q": "What does HTML stand for?", "options": ["a) HyperText Markup Language", "b) HighText Machine Language", "c) HyperTransfer Markup Language", "d) HyperText Modern Language"], "answer": "a", "difficulty": "Easy", "qtype": "MCQ", "explanation": "HTML stands for HyperText Markup Language."},
            {"q": "Which CSS property controls spacing outside an element's border?", "options": ["a) padding", "b) margin", "c) border", "d) spacing"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "'margin' controls space outside an element's border; 'padding' is inside it."},
            {"q": "True or False: CSS can be written inside a <style> tag in HTML.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "CSS can be embedded directly in a <style> block, linked externally, or applied inline."},
            {"q": "Scenario: You need three boxes evenly spaced in a row that adjust automatically to screen size. Which CSS approach fits best?", "options": ["a) Flexbox", "b) <table> tags only", "c) Fixed pixel widths", "d) No layout needed"], "answer": "a", "difficulty": "Hard", "qtype": "Scenario", "explanation": "Flexbox is designed for flexible, aligned, responsive row/column layouts."},
        ],
        "JavaScript": [
            {"q": "Which keyword declares a variable that can be reassigned in modern JS?", "options": ["a) const", "b) let", "c) var only", "d) static"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "'let' declares a block-scoped variable that can be reassigned."},
            {"q": "What does the DOM represent?", "options": ["a) A database format", "b) The structure of a webpage as objects", "c) A CSS framework", "d) A server-side language"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "The DOM (Document Object Model) represents the page as a tree of objects JS can manipulate."},
            {"q": "True or False: JavaScript and Java are the same language.", "options": ["a) True", "b) False"], "answer": "b", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Despite similar names, JavaScript and Java are unrelated languages with different design and use cases."},
            {"q": "Scenario: You want to fetch data from a server without freezing the page while waiting. What should you use?", "options": ["a) A synchronous infinite loop", "b) An asynchronous function (async/await or Promises)", "c) CSS animations", "d) HTML forms only"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "Async functions let long-running tasks like network calls run without blocking the rest of the program."},
        ],
        "Frameworks & Backend": [
            {"q": "Which of these is a JavaScript UI library?", "options": ["a) Django", "b) Laravel", "c) React", "d) Pandas"], "answer": "c", "difficulty": "Easy", "qtype": "MCQ", "explanation": "React is a JavaScript library for building user interfaces."},
            {"q": "Which HTTP method is typically used to retrieve data from a server?", "options": ["a) POST", "b) GET", "c) DELETE", "d) PUT"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "GET requests are used to retrieve data without modifying it."},
            {"q": "True or False: REST APIs commonly use JSON to exchange data.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "JSON is the most common data format used by REST APIs to send and receive structured data."},
            {"q": "Scenario: Your frontend needs to create a new user record on the server. Which HTTP method fits best?", "options": ["a) GET", "b) POST", "c) HEAD", "d) OPTIONS"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "POST is used to submit new data to be created on the server."},
        ],
    },
    "Mathematics": {
        "Algebra": [
            {"q": "Solve for x: 2x + 4 = 10", "options": ["a) 2", "b) 3", "c) 4", "d) 5"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "2x = 6, so x = 3."},
            {"q": "What is the value of π (pi) rounded to 2 decimal places?", "options": ["a) 3.14", "b) 3.41", "c) 3.12", "d) 3.16"], "answer": "a", "difficulty": "Medium", "qtype": "MCQ", "explanation": "π ≈ 3.14159..., rounded to 3.14."},
            {"q": "True or False: The equation x + 5 = 5 has x = 0 as its solution.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "x + 5 = 5 means x = 0, which checks out."},
            {"q": "Scenario: Simplify (x^2 - 9) / (x - 3) for a physics formula you're deriving.", "options": ["a) x - 3", "b) x + 3", "c) x^2", "d) x - 9"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "x^2 - 9 factors to (x-3)(x+3); dividing by (x-3) leaves x+3."},
        ],
        "Calculus": [
            {"q": "What is the derivative of x²?", "options": ["a) x", "b) 2x", "c) x²", "d) 2"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "Using the power rule, the derivative of x^2 is 2x."},
            {"q": "What does a derivative represent geometrically?", "options": ["a) Area under a curve", "b) Slope of the tangent line", "c) The curve's maximum value", "d) The curve's length"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "The derivative at a point gives the slope of the tangent line there."},
            {"q": "True or False: The derivative of a constant is always zero.", "options": ["a) True", "b) False"], "answer": "a", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "A constant doesn't change, so its rate of change (derivative) is always zero."},
            {"q": "Scenario: A car's position function is s(t) = t^3. What does s'(t) tell you at any moment?", "options": ["a) Total distance traveled", "b) The car's instantaneous velocity", "c) The car's color", "d) Nothing useful"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "The derivative of a position function gives velocity — the rate of change of position over time."},
        ],
        "Linear Algebra": [
            {"q": "A matrix with equal rows and columns is called a:", "options": ["a) Rectangular matrix", "b) Square matrix", "c) Identity matrix", "d) Null matrix"], "answer": "b", "difficulty": "Easy", "qtype": "MCQ", "explanation": "A square matrix has the same number of rows and columns."},
            {"q": "What is the result of multiplying any matrix by the identity matrix?", "options": ["a) Zero matrix", "b) The original matrix unchanged", "c) Its transpose", "d) Undefined"], "answer": "b", "difficulty": "Medium", "qtype": "MCQ", "explanation": "The identity matrix acts like '1' in multiplication — it leaves the matrix unchanged."},
            {"q": "True or False: Matrix multiplication is always commutative (A×B = B×A).", "options": ["a) True", "b) False"], "answer": "b", "difficulty": "Easy", "qtype": "TrueFalse", "explanation": "Matrix multiplication is generally NOT commutative — order matters."},
            {"q": "Scenario: In a machine learning model, eigenvectors of the covariance matrix are used for PCA. What do they represent?", "options": ["a) Random noise in the data", "b) Directions of maximum variance in the data", "c) The dataset's row count", "d) Missing values"], "answer": "b", "difficulty": "Hard", "qtype": "Scenario", "explanation": "In PCA, eigenvectors of the covariance matrix point along directions of maximum variance in the data."},
        ],
    },
}

# Questions used for the fixed diagnostic assessment (first 3 per topic: 2 MCQ + 1 Scenario)
def get_assessment_questions(subject, topic):
    qs = QUESTION_BANK[subject][topic]
    core = [q for q in qs if q["qtype"] in ("MCQ", "Scenario")]
    return core[:3] if len(core) >= 3 else qs[:3]

# ----------------------------------------------------------------------------
# CHATBOT KNOWLEDGE BASE (rule-based — no external API required)
# Multilingual: English, Roman Urdu, Urdu. Less common terms fall back to English.
# ----------------------------------------------------------------------------
CHATBOT_KB = {
    "recursion": {
        "en": "Recursion is when a function calls itself to solve a smaller version of the same problem, until it hits a 'base case' that stops it.",
        "roman_ur": "Recursion tab hota hai jab koi function khud ko dobara call kare taake wahi problem chhoti shakal mein hal ho, jab tak 'base case' na aa jaye jo ise rok de.",
        "ur": "ری کرژن اس وقت ہوتا ہے جب کوئی فنکشن خود کو دوبارہ کال کرے تاکہ وہی مسئلہ چھوٹی شکل میں حل ہو، جب تک 'بیس کیس' نہ آ جائے جو اسے روک دے۔",
    },
    "loop": {
        "en": "A loop repeats a block of code. 'for' loops iterate over a known sequence; 'while' loops repeat as long as a condition stays true.",
        "roman_ur": "Loop code ke ek hisse ko baar baar chalata hai. 'for' loop ek maloom sequence par chalta hai; 'while' loop tab tak chalta hai jab tak condition sach ho.",
        "ur": "لوپ کوڈ کے ایک حصے کو بار بار چلاتا ہے۔ 'فار' لوپ ایک معلوم سیکوئنس پر چلتا ہے؛ 'وائل' لوپ اس وقت تک چلتا ہے جب تک شرط سچ ہو۔",
    },
    "function": {
        "en": "A function is a reusable block of code that takes inputs (parameters), performs an action, and can return a result.",
        "roman_ur": "Function code ka ek reusable hissa hota hai jo input (parameters) leta hai, koi kaam karta hai, aur result wapas de sakta hai.",
        "ur": "فنکشن کوڈ کا ایک ایسا حصہ ہے جسے دوبارہ استعمال کیا جا سکتا ہے، جو ان پٹ لیتا ہے، کوئی کام کرتا ہے، اور نتیجہ واپس دے سکتا ہے۔",
    },
    "oop": {
        "en": "Object-Oriented Programming (OOP) organizes code into 'classes' (blueprints) and 'objects' (instances), bundling data and behavior together.",
        "roman_ur": "OOP code ko 'classes' (blueprint) aur 'objects' (instances) mein organize karta hai, jisme data aur behavior ek sath hote hain.",
        "ur": "او او پی کوڈ کو 'کلاسز' (خاکے) اور 'آبجیکٹس' میں منظم کرتا ہے، جس میں ڈیٹا اور رویہ ایک ساتھ ہوتے ہیں۔",
    },
    "class": {
        "en": "A class is a blueprint for creating objects. It defines attributes (data) and methods (functions) that its objects will have.",
        "roman_ur": "Class ek blueprint hai objects banane ke liye. Ye attributes (data) aur methods (functions) define karti hai jo uske objects ke paas hongi.",
    },
    "list": {
        "en": "A list in Python is an ordered, changeable collection, e.g. [1, 2, 3]. You can add, remove, and access items by index.",
        "roman_ur": "Python mein list ek ordered aur changeable collection hoti hai, jaise [1, 2, 3]. Aap index se items add, remove aur access kar sakte hain.",
    },
    "dictionary": {
        "en": "A dictionary stores data as key-value pairs, e.g. {'name': 'Alex'}. You look up values by their key instead of a numeric index.",
        "roman_ur": "Dictionary data ko key-value pairs mein store karti hai. Aap value ko uski key se dhoondte hain, number index se nahi.",
    },
    "sql join": {
        "en": "A SQL JOIN combines rows from two or more tables based on a related column.",
    },
    "join": {
        "en": "A SQL JOIN combines rows from two or more tables based on a related column, e.g. matching customer_id between two tables.",
    },
    "pandas": {
        "en": "Pandas is a Python library for working with tabular data using a structure called a DataFrame — like a programmable spreadsheet.",
        "roman_ur": "Pandas ek Python library hai jo tabular data ke sath kaam karti hai, DataFrame ke zariye — jaise ek programmable spreadsheet.",
    },
    "dataframe": {
        "en": "A DataFrame is Pandas' main data structure — a table with labeled rows and columns you can filter, group, and transform.",
    },
    "eda": {
        "en": "Exploratory Data Analysis (EDA) is the process of summarizing and visualizing a dataset to understand its patterns before modeling.",
        "roman_ur": "EDA (Exploratory Data Analysis) data ko samajhne ke liye usko summarize aur visualize karne ka process hai, modeling se pehle.",
    },
    "overfitting": {
        "en": "Overfitting happens when a model learns the training data too closely — including its noise — so it performs poorly on new data.",
    },
    "machine learning": {
        "en": "Machine learning is a way of building models that learn patterns from data instead of being explicitly programmed with rules.",
        "roman_ur": "Machine learning aik tareeqa hai jisme model data se patterns seekhta hai, iske bajaye ke usay rules ke sath likha jaye.",
        "ur": "مشین لرننگ ایک طریقہ ہے جس میں ماڈل ڈیٹا سے پیٹرن سیکھتا ہے، اس کے بجائے کہ اسے قوانین کے ساتھ لکھا جائے۔",
    },
    "html": {
        "en": "HTML (HyperText Markup Language) defines the structure and content of a webpage using elements like <p>, <div>, and <h1>.",
        "roman_ur": "HTML webpage ka structure aur content define karti hai, elements jaise <p>, <div>, aur <h1> ka istemal karke.",
    },
    "css": {
        "en": "CSS (Cascading Style Sheets) controls how HTML elements look — colors, spacing, layout, fonts — separate from the page's content.",
    },
    "javascript": {
        "en": "JavaScript is a programming language that runs in the browser to make webpages interactive — responding to clicks, updating content.",
    },
    "api": {
        "en": "An API (Application Programming Interface) is a defined way for two pieces of software to communicate and exchange data.",
    },
    "algebra": {
        "en": "Algebra deals with manipulating symbols and equations to solve for unknown values, e.g. solving 2x + 4 = 10 for x.",
        "roman_ur": "Algebra symbols aur equations ko solve karke unknown values maloom karne ka tareeqa hai, jaise 2x + 4 = 10 mein x maloom karna.",
    },
    "derivative": {
        "en": "A derivative measures how a function's output changes as its input changes — geometrically, it's the slope of the tangent line at a point.",
        "roman_ur": "Derivative batata hai ke function ka output kitna badalta hai jab input badalta hai — geometrically ye tangent line ka slope hai.",
    },
    "matrix": {
        "en": "A matrix is a rectangular grid of numbers used to represent and transform data, widely used in graphics, statistics, and machine learning.",
        "roman_ur": "Matrix numbers ki ek rectangular grid hoti hai jo data represent aur transform karne ke liye istemal hoti hai.",
    },
    "eigenvector": {
        "en": "An eigenvector of a matrix is a direction that the matrix only stretches or shrinks, without rotating.",
    },
    "variable": {
        "en": "A variable is a named container that stores a value in memory, which your program can read or change later.",
        "roman_ur": "Variable ek naam wala container hota hai jo memory mein value store karta hai, jisay program baad mein parh ya badal sakta hai.",
    },
    "exception": {
        "en": "An exception is an error during program execution. Python lets you catch and handle these using try/except blocks.",
    },
}

# Curated examples & step-by-step breakdowns for common concepts (used by
# "Give Example" and "Explain Step-by-Step" chatbot modes)
CONCEPT_EXAMPLES = {
    "recursion": "Example: factorial(n) = n * factorial(n-1), with factorial(0) = 1 as the base case. factorial(3) = 3 * 2 * 1 = 6.",
    "loop": "Example: for i in range(3): print(i)  →  prints 0, 1, 2 on separate lines.",
    "function": "Example: def add(a, b): return a + b   →   add(2, 3) returns 5.",
    "oop": "Example: class Dog: def bark(self): return 'Woof!'   →   Dog().bark() returns 'Woof!'.",
    "pandas": "Example: df[df['score'] > 50] returns only the rows where the 'score' column is above 50.",
    "eda": "Example: df.describe() instantly shows the mean, min, max, and spread of every numeric column.",
    "machine learning": "Example: showing a model thousands of labeled emails (spam/not spam) so it learns to classify new emails on its own.",
    "derivative": "Example: if f(x) = x^2, then f'(x) = 2x, so at x = 3 the slope of the curve is 6.",
    "matrix": "Example: [[1, 0], [0, 1]] is a 2x2 identity matrix — multiplying any matrix by it leaves the matrix unchanged.",
    "html": "Example: <h1>Hello</h1> displays 'Hello' as a large heading on the page.",
}

CONCEPT_STEPS = {
    "recursion": ["Identify the base case (when to stop).", "Identify how the problem shrinks each call.", "Have the function call itself with the smaller input.", "Combine the results as the calls return."],
    "loop": ["Decide the starting point.", "Define the condition that keeps it running.", "Write the code to repeat.", "Make sure something changes each iteration so it eventually stops."],
    "function": ["Choose a descriptive function name.", "Define the inputs (parameters) it needs.", "Write the logic inside the function body.", "Use 'return' to send back a result."],
    "oop": ["Define a class as the blueprint.", "Add attributes to store data.", "Add methods to define behavior.", "Create objects (instances) from the class to use them."],
    "derivative": ["Identify the function f(x).", "Apply the relevant differentiation rule (e.g. power rule).", "Simplify the resulting expression.", "Interpret it as the slope/rate of change."],
    "machine learning": ["Collect and clean labeled data.", "Split it into training and test sets.", "Train a model on the training set.", "Evaluate it on the test set to check generalization."],
}

def get_kb_text(key, lang_code):
    entry = CHATBOT_KB.get(key)
    if not entry:
        return None
    text = entry.get(lang_code)
    if text:
        return text
    return entry.get("en", None)

def chatbot_lookup(message, lang_code="en"):
    msg = message.lower()
    matches = [k for k in CHATBOT_KB if k in msg]
    if matches:
        best = max(matches, key=len)
        return get_kb_text(best, lang_code), best
    return None, None

def find_topic_for_quiz_request(message):
    msg = message.lower()
    for subject, topics in TOPICS.items():
        if subject.lower() in msg:
            return subject, random.choice(topics)
        for topic in topics:
            key_words = topic.lower().replace("&", " ").split()
            if any(w in msg for w in key_words if len(w) > 3):
                return subject, topic
    return None, None

# ----------------------------------------------------------------------------
# CORE LOGIC: RECOMMENDATIONS, GAP ANALYSIS, STUDY PLAN, PREDICTION, STREAKS
# ----------------------------------------------------------------------------
def get_personalized_resource(subject, topic, skill_level, learning_style):
    base = RESOURCES[subject][topic]
    style_prefix = {
        "Visual": "Look for diagrams or short videos while you study this: ",
        "Example-based": "Focus on worked examples for this: ",
        "Practice-based": "Prioritize hands-on exercises for this: ",
        "Reading-based": "Read documentation/articles carefully on this: ",
    }.get(learning_style, "")
    level_note = {
        "Beginner": " Start with the basic explanation before attempting exercises.",
        "Intermediate": " Pair this with a short tutorial and several practice exercises.",
        "Advanced": " Apply this directly in a small project or problem set.",
    }.get(skill_level, "")
    return style_prefix + base + level_note

def build_recommendation(username, subject, skill_level, learning_style):
    topics_order = TOPICS[subject]
    topic_scores = get_latest_topic_scores(username, subject)
    fail_counts = get_topic_fail_counts(username, subject)
    weak = [t for t, s in topic_scores.items() if s < 50]
    strong = [t for t, s in topic_scores.items() if s >= 75]
    missing = [t for t in topics_order if t not in topic_scores]

    focus_topic = None
    for t in topics_order:
        if t in weak:
            focus_topic = t
            break
    if focus_topic is None:
        for t in missing:
            focus_topic = t
            break
    if focus_topic is None:
        for t in topics_order:
            if t not in strong:
                focus_topic = t
                break
    if focus_topic is None:
        focus_topic = topics_order[-1]

    score = topic_scores.get(focus_topic, 0)
    if score < 50:
        difficulty = "Beginner"
    elif score < 75:
        difficulty = "Intermediate"
    else:
        difficulty = "Advanced"

    fails = fail_counts.get(focus_topic, 0)
    if fails >= 2:
        priority = "Urgent — repeated struggle detected, extra practice strongly recommended"
    elif focus_topic in weak:
        priority = "High"
    elif focus_topic in missing:
        priority = "Medium — not yet assessed"
    else:
        priority = "Standard"

    resource = get_personalized_resource(subject, focus_topic, skill_level, learning_style)
    return {
        "focus_topic": focus_topic, "difficulty": difficulty, "priority": priority,
        "resource": resource, "weak": weak, "strong": strong, "missing": missing,
        "fails": fails, "topic_scores": topic_scores,
    }

def generate_learning_path(subject, current_level, hours_per_day):
    topics_order = TOPICS[subject]
    start_index = {"Beginner": 0, "Intermediate": 1, "Advanced": 2}.get(current_level, 0)
    path_topics = topics_order[start_index:] + ["Capstone Project / Real-world Practice"]
    hours_per_day = hours_per_day if hours_per_day and hours_per_day > 0 else 1
    steps = []
    cumulative_days = 0
    for t in path_topics:
        est_hours = 6 if t != "Capstone Project / Real-world Practice" else 10
        days = max(1, round(est_hours / hours_per_day))
        cumulative_days += days
        steps.append({"topic": t, "est_days": days, "cumulative_days": cumulative_days})
    return steps

def generate_daily_plan(subject, topic_scores):
    topics_order = TOPICS[subject]
    weak = [t for t, s in topic_scores.items() if s < 50]
    strong = [t for t, s in topic_scores.items() if s >= 75]
    focus_topic = None
    for t in topics_order:
        if t in weak:
            focus_topic = t
            break
    if focus_topic is None:
        for t in topics_order:
            if t not in strong:
                focus_topic = t
                break
    if focus_topic is None:
        focus_topic = topics_order[-1]
    revision_topic = next((t for t in topics_order if t != focus_topic), topics_order[0])
    plan = [
        ("30 min", f"Concept review — {focus_topic}", RESOURCES[subject][focus_topic]),
        ("20 min", f"Practice questions — {focus_topic}", "Use the Quiz Generator to practice targeted questions on this topic."),
        ("15 min", f"Self-test quiz — {focus_topic}", "Take a short quiz to check retention and identify any remaining gaps."),
        ("10 min", f"Revision — {revision_topic}", "Quickly revisit a previously covered topic to keep it fresh."),
    ]
    return plan, focus_topic

def generate_exam_countdown_plan(subject, topic_scores, exam_date_val, hours_per_day):
    topics_order = TOPICS[subject]
    weak = [t for t, s in topic_scores.items() if s < 50]
    missing = [t for t in topics_order if t not in topic_scores]
    rest = [t for t in topics_order if t not in weak and t not in missing]
    priority_topics = []
    for t in weak + missing + rest:
        if t not in priority_topics:
            priority_topics.append(t)
    if not priority_topics:
        priority_topics = topics_order

    if exam_date_val:
        days_available = max((exam_date_val - date.today()).days, 1)
    else:
        days_available = 7
    days_available = min(days_available, 14)

    hours_per_day = hours_per_day if hours_per_day and hours_per_day > 0 else 1
    rows = []
    for offset in range(days_available):
        topic = priority_topics[offset % len(priority_topics)]
        rows.append({
            "Day": (date.today() + timedelta(days=offset)).strftime("%a, %b %d"),
            "Focus Topic": topic,
            "Plan": f"{hours_per_day}h — concept review + practice + short quiz",
        })
    return rows

def get_gap_analysis(username, subject):
    topics_order = TOPICS[subject]
    topic_scores = get_latest_topic_scores(username, subject)
    strong = [t for t in topics_order if topic_scores.get(t, -1) >= 75]
    weak = [t for t in topics_order if t in topic_scores and topic_scores[t] < 50]
    missing = [t for t in topics_order if t not in topic_scores]
    recommended = weak + missing
    return {"strong": strong, "weak": weak, "missing": missing, "recommended": recommended, "scores": topic_scores}

def predict_status(username, subject):
    df = get_attempts_df(username)
    df = df[df.subject == subject] if not df.empty else df
    if df.empty:
        return "Not enough data yet"
    df_sorted = df.sort_values("taken_at")
    avg_recent = df_sorted.tail(3)["score"].mean()
    study_df = get_study_df(username)
    study_df = study_df[study_df.subject == subject] if not study_df.empty else study_df
    recently_studied = False
    if not study_df.empty:
        last_log = pd.to_datetime(study_df["log_date"]).max().date()
        recently_studied = (date.today() - last_log).days <= 3
    if avg_recent >= 70 and recently_studied:
        return "On Track"
    elif avg_recent < 50 or not recently_studied:
        return "At Risk"
    else:
        return "Needs Improvement"

def get_revision_queue(username, subject):
    topic_scores = get_latest_topic_scores(username, subject)
    df = get_attempts_df(username)
    due = []
    for topic, score in topic_scores.items():
        if score < 50:
            due.append((topic, "Weak topic — needs reinforcement"))
            continue
        topic_df = df[(df.subject == subject) & (df.topic == topic)] if not df.empty else df
        if not topic_df.empty:
            last_date = pd.to_datetime(topic_df["taken_at"]).max().date()
            days_since = (date.today() - last_date).days
            if days_since >= 7:
                due.append((topic, f"Not revised in {days_since} days"))
    return due

def compute_streak(study_df):
    if study_df.empty:
        return 0
    dates = sorted(set(pd.to_datetime(study_df["log_date"]).dt.date))
    date_set = set(dates)
    today = date.today()
    streak = 0
    day = today
    while day in date_set:
        streak += 1
        day -= timedelta(days=1)
    if streak == 0:
        day = today - timedelta(days=1)
        while day in date_set:
            streak += 1
            day -= timedelta(days=1)
    return streak

def get_alerts(username, subject_list):
    alerts = []
    study_df = get_study_df(username)
    if not study_df.empty:
        last_log = pd.to_datetime(study_df["log_date"]).max().date()
        gap = (date.today() - last_log).days
        if gap >= 5:
            alerts.append(f"No study time logged in {gap} days — consider getting back on track.")
    attempts = get_attempts_df(username)
    if not attempts.empty:
        for topic in attempts["topic"].unique():
            tdf = attempts[attempts.topic == topic].sort_values("taken_at").tail(2)
            if len(tdf) == 2 and (tdf["score"] < 50).all():
                alerts.append(f"Repeated low scores in '{topic}' — extra practice recommended.")
    return alerts

def get_achievements(username):
    attempts = get_attempts_df(username)
    study_df = get_study_df(username)
    badges = []
    total_quizzes = len(attempts)
    badges.append(("First Quiz Completed", total_quizzes >= 1, "Complete your first quiz."))
    badges.append(("5 Quizzes Completed", total_quizzes >= 5, "Complete 5 quizzes (assessment or practice)."))
    badges.append(("10 Quizzes Completed", total_quizzes >= 10, "Complete 10 quizzes."))
    mastered = attempts[attempts.score >= 75]["topic"].nunique() if not attempts.empty else 0
    badges.append(("First Topic Mastered", mastered >= 1, "Score 75%+ on any topic."))
    badges.append(("3 Topics Mastered", mastered >= 3, "Score 75%+ on three different topics."))
    streak = compute_streak(study_df)
    badges.append(("3-Day Streak", streak >= 3, "Log study time 3 days in a row."))
    badges.append(("7-Day Streak", streak >= 7, "Log study time 7 days in a row."))
    week_ago = date.today() - timedelta(days=7)
    weekly_minutes = 0
    if not study_df.empty:
        recent = study_df[pd.to_datetime(study_df["log_date"]).dt.date >= week_ago]
        weekly_minutes = int(recent["minutes"].sum())
    badges.append(("Weekly Goal (150 min)", weekly_minutes >= 150, "Log 150+ study minutes in the last 7 days."))
    return badges, streak

# ----------------------------------------------------------------------------
# SESSION STATE INIT
# ----------------------------------------------------------------------------
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = None
if "role" not in st.session_state:
    st.session_state.role = "student"
if "stage" not in st.session_state:
    st.session_state.stage = "auth"
if "page" not in st.session_state:
    st.session_state.page = "Overview"
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "pending_chat_quiz" not in st.session_state:
    st.session_state.pending_chat_quiz = None
if "chat_lang" not in st.session_state:
    st.session_state.chat_lang = "English"

def logout():
    st.session_state.logged_in = False
    st.session_state.username = None
    st.session_state.role = "student"
    st.session_state.stage = "auth"
    st.session_state.page = "Overview"
    st.session_state.chat_history = []
    st.session_state.pending_chat_quiz = None

# ----------------------------------------------------------------------------
# HEADER
# ----------------------------------------------------------------------------
st.markdown(
    f"""
    <div class="app-header">
        <div>
            <h1>Learning Path Advisor</h1>
            <p>Adaptive AI-assisted assessment, personalized roadmaps, and progress analytics</p>
        </div>
    </div>
    <div style="text-align:right; color:#64748b; font-size:0.82rem; margin-top:-1.2rem; margin-bottom:1.2rem;">
        {STUDENT_NAME} &nbsp;·&nbsp; {ROLL_NUMBER} &nbsp;·&nbsp; {COURSE_NAME}
    </div>
    """,
    unsafe_allow_html=True,
)

STUDENT_PAGES = ["Overview", "Learning Path", "Take Assessment", "Gap Analyzer", "Quiz Generator",
                  "Ask Tutor", "Study Plan", "Revision", "Progress", "Achievements"]

if st.session_state.logged_in:
    with st.sidebar:
        st.markdown("### Account")
        st.write(f"Signed in as **{st.session_state.username}** ({st.session_state.role})")
        if st.session_state.role == "student":
            profile_sidebar = get_profile(st.session_state.username)
            if profile_sidebar:
                st.caption(profile_sidebar[0])
                st.caption(f"Primary subject: {profile_sidebar[3]}")
        st.markdown("---")
        if st.session_state.stage == "app" and st.session_state.role == "student":
            st.markdown("### Navigate")
            st.session_state.page = st.radio(
                "Go to", STUDENT_PAGES,
                index=STUDENT_PAGES.index(st.session_state.page) if st.session_state.page in STUDENT_PAGES else 0,
                label_visibility="collapsed",
            )
            if st.button("Edit Profile"):
                st.session_state.stage = "details"
                st.rerun()
        st.markdown("---")
        if st.button("Log out"):
            logout()
            st.rerun()

# ----------------------------------------------------------------------------
# STAGE: AUTH
# ----------------------------------------------------------------------------
if st.session_state.stage == "auth":
    tab_login, tab_signup = st.tabs(["Login", "Create Account"])

    with tab_login:
        st.subheader("Login to your account")
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        if st.button("Login"):
            if verify_user(login_user, login_pass):
                st.session_state.logged_in = True
                st.session_state.username = login_user
                role = get_user_role(login_user)
                st.session_state.role = role
                if role == "teacher":
                    st.session_state.stage = "teacher_details" if not get_profile(login_user) else "teacher_app"
                else:
                    st.session_state.stage = "details" if not get_profile(login_user) else "app"
                st.rerun()
            else:
                st.error("Invalid username or password.")

    with tab_signup:
        st.subheader("Create a new account")
        signup_user = st.text_input("Choose a Username", key="signup_user")
        signup_pass = st.text_input("Choose a Password", type="password", key="signup_pass")
        signup_pass2 = st.text_input("Confirm Password", type="password", key="signup_pass2")
        signup_role = st.radio("Account type", ["Student", "Teacher"], horizontal=True)
        if st.button("Sign Up"):
            if not signup_user or not signup_pass:
                st.error("Username and password cannot be empty.")
            elif signup_pass != signup_pass2:
                st.error("Passwords do not match.")
            elif create_user(signup_user, signup_pass, signup_role.lower()):
                st.success("Account created! Please log in using the Login tab.")
            else:
                st.error("That username is already taken.")

# ----------------------------------------------------------------------------
# STAGE: TEACHER PROFILE (minimal)
# ----------------------------------------------------------------------------
elif st.session_state.stage == "teacher_details":
    st.subheader("Instructor Profile")
    existing = get_profile(st.session_state.username)
    with st.form("teacher_form"):
        full_name = st.text_input("Full Name", value=existing[0] if existing else "")
        submitted = st.form_submit_button("Save & Continue")
    if submitted:
        if not full_name:
            st.error("Please enter your name.")
        else:
            save_teacher_profile(st.session_state.username, full_name)
            st.session_state.stage = "teacher_app"
            st.rerun()

# ----------------------------------------------------------------------------
# STAGE: STUDENT PROFILE DETAILS
# ----------------------------------------------------------------------------
elif st.session_state.stage == "details":
    st.subheader("Student Profile")
    st.caption("This information is used to tailor your assessment, recommendations, and study plan.")
    existing = get_profile(st.session_state.username)

    with st.form("details_form"):
        full_name = st.text_input("Full Name", value=existing[0] if existing else "")
        education_class = st.text_input("Education / Class (e.g. 'BSc Computer Science, Year 2')",
                                         value=existing[1] if existing else "")
        existing_subjects = existing[2].split(",") if existing and existing[2] else []
        subjects = st.multiselect("Subjects you're interested in", SUBJECTS,
                                   default=[s for s in existing_subjects if s in SUBJECTS] or [SUBJECTS[0]])
        primary_subject = st.selectbox("Primary subject to focus on right now", subjects or SUBJECTS, index=0)
        skill_level = st.select_slider("Current self-rated skill level", SKILL_LEVELS,
                                        value=existing[4] if existing and existing[4] in SKILL_LEVELS else "Beginner")
        learning_style = st.selectbox("Preferred learning style", LEARNING_STYLES,
                                       index=LEARNING_STYLES.index(existing[6]) if existing and existing[6] in LEARNING_STYLES else 0)
        learning_goals = st.text_area("What do you want to achieve? (career / learning goal)",
                                       value=existing[5] if existing else "")
        colx, coly = st.columns(2)
        with colx:
            exam_date_val = st.date_input("Target exam / deadline date (optional)",
                                           value=datetime.strptime(existing[7], "%Y-%m-%d").date() if existing and existing[7] else date.today() + timedelta(days=14))
        with coly:
            hours_per_day = st.number_input("Available study hours per day", min_value=0.5, max_value=12.0,
                                             value=float(existing[8]) if existing and existing[8] else 1.0, step=0.5)
        submitted = st.form_submit_button("Save & Continue")

    if submitted:
        if not full_name or not subjects:
            st.error("Please enter your name and select at least one subject.")
        else:
            save_profile(st.session_state.username, full_name, education_class, ",".join(subjects),
                         primary_subject, skill_level, learning_goals, learning_style,
                         str(exam_date_val), hours_per_day)
            st.session_state.stage = "app"
            st.session_state.page = "Overview"
            st.rerun()

# ----------------------------------------------------------------------------
# STAGE: MAIN STUDENT APP (multi-page)
# ----------------------------------------------------------------------------
elif st.session_state.stage == "app":
    profile = get_profile(st.session_state.username)
    (full_name, education_class, subjects_str, primary_subject, skill_level,
     learning_goals, learning_style, exam_date_str, hours_per_day) = profile
    subject_list = subjects_str.split(",") if subjects_str else [SUBJECTS[0]]
    exam_date_val = datetime.strptime(exam_date_str, "%Y-%m-%d").date() if exam_date_str else None
    page = st.session_state.page

    # ---------------- OVERVIEW ----------------
    if page == "Overview":
        st.subheader(f"Welcome back, {full_name.split()[0] if full_name else st.session_state.username}")

        alerts = get_alerts(st.session_state.username, subject_list)
        for a in alerts:
            st.markdown(f"<div class='alert-box'>⚠ {a}</div>", unsafe_allow_html=True)

        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Skill Level", skill_level or "Not set")
        col2.metric("Primary Subject", primary_subject or "-")
        attempts_df = get_attempts_df(st.session_state.username)
        col3.metric("Quizzes Completed", len(attempts_df))
        status = predict_status(st.session_state.username, primary_subject)
        col4.metric("Performance Status", status)

        st.markdown("---")
        st.markdown("#### Personalized Recommendation")
        rec = build_recommendation(st.session_state.username, primary_subject, skill_level, learning_style)
        if not rec["topic_scores"]:
            st.info(f"You haven't taken an assessment for **{primary_subject}** yet. Go to **Take Assessment** to unlock your personalized roadmap.")
        else:
            st.markdown(f"**Next Focus Topic:** {rec['focus_topic']}")
            st.markdown(f"**Suggested Difficulty:** {rec['difficulty']}  ·  **Priority:** {rec['priority']}")
            st.markdown(f"**Recommended Approach:** {rec['resource']}")

            st.markdown("##### Topic Breakdown")
            for topic, score in rec["topic_scores"].items():
                tag = "tag-strong" if score >= 75 else ("tag-weak" if score < 50 else "tag-neutral")
                label = "Strong" if score >= 75 else ("Weak" if score < 50 else "Developing")
                st.markdown(f"- **{topic}**: {score}% — <span class='{tag}'>{label}</span>", unsafe_allow_html=True)
            for m in rec["missing"]:
                st.markdown(f"- **{m}**: <span class='tag-missing'>Not yet assessed</span>", unsafe_allow_html=True)

        if learning_goals:
            st.markdown("---")
            st.markdown(f"**Your goal:** {learning_goals}")

    # ---------------- LEARNING PATH ----------------
    elif page == "Learning Path":
        st.subheader("AI Personalized Learning Path")
        st.caption("Tell us your subject, goal, current level, and available time — we'll generate an individual roadmap.")

        with st.form("path_form"):
            path_subject = st.selectbox("Subject", subject_list if subject_list else SUBJECTS)
            path_goal = st.text_input("Your goal", value=learning_goals or "Become job-ready")
            path_level = st.select_slider("Current level", SKILL_LEVELS,
                                           value=skill_level if skill_level in SKILL_LEVELS else "Beginner")
            path_hours = st.number_input("Available hours per day", min_value=0.5, max_value=12.0,
                                          value=float(hours_per_day) if hours_per_day else 1.0, step=0.5)
            path_submit = st.form_submit_button("Generate My Learning Path")

        if path_submit:
            st.session_state.generated_path = generate_learning_path(path_subject, path_level, path_hours)
            st.session_state.generated_path_subject = path_subject
            st.session_state.generated_path_goal = path_goal

        if st.session_state.get("generated_path"):
            st.markdown(f"#### Roadmap for {st.session_state.get('generated_path_subject')}")
            st.caption(f"Goal: {st.session_state.get('generated_path_goal')}")
            for i, step in enumerate(st.session_state.generated_path, start=1):
                st.markdown(
                    f"<div class='path-step'><b>Step {i}: {step['topic']}</b><br>"
                    f"<span style='color:#475569; font-size:0.88rem;'>Estimated {step['est_days']} day(s) — "
                    f"cumulative day {step['cumulative_days']}</span></div>",
                    unsafe_allow_html=True,
                )

    # ---------------- TAKE ASSESSMENT ----------------
    elif page == "Take Assessment":
        st.subheader("AI Learning Assessment")
        subject = st.selectbox("Select a subject to assess", subject_list if subject_list else SUBJECTS)
        st.caption("You'll answer questions covering each core topic in this subject. Results identify your knowledge and weakness profile.")

        if st.button("Start Assessment"):
            st.session_state.assessment_subject = subject
            st.session_state.assessment_started = True

        if st.session_state.get("assessment_started") and st.session_state.get("assessment_subject") == subject:
            topics = TOPICS[subject]
            with st.form("assessment_form"):
                all_answers = {}
                for topic in topics:
                    st.markdown(f"**Topic: {topic}**")
                    for i, q in enumerate(get_assessment_questions(subject, topic)):
                        st.write(q["q"])
                        choice = st.radio("Select one:", q["options"], key=f"assess_{topic}_{i}", label_visibility="collapsed")
                        all_answers[(topic, i)] = choice
                    st.markdown("---")
                submitted = st.form_submit_button("Submit Assessment")

            if submitted:
                for topic in topics:
                    questions = get_assessment_questions(subject, topic)
                    correct = 0
                    for i, q in enumerate(questions):
                        selected = all_answers[(topic, i)].split(")")[0].strip()
                        if selected == q["answer"]:
                            correct += 1
                    save_quiz_attempt(st.session_state.username, subject, topic, "assessment", "Mixed", "Mixed", correct, len(questions))
                st.session_state.assessment_started = False
                st.success("Assessment submitted! View your knowledge/weakness profile on **Overview** or **Gap Analyzer**.")
                st.session_state.page = "Overview"
                st.rerun()

    # ---------------- GAP ANALYZER ----------------
    elif page == "Gap Analyzer":
        st.subheader("Skill / Topic Gap Analyzer")
        subject = st.selectbox("Subject", subject_list if subject_list else SUBJECTS, key="gap_subject")
        gap = get_gap_analysis(st.session_state.username, subject)

        colA, colB, colC, colD = st.columns(4)
        with colA:
            st.markdown("**Strong Topics**")
            for t in gap["strong"]:
                st.markdown(f"<span class='tag-strong'>✔ {t}</span>", unsafe_allow_html=True)
            if not gap["strong"]:
                st.caption("None yet")
        with colB:
            st.markdown("**Weak Topics**")
            for t in gap["weak"]:
                st.markdown(f"<span class='tag-weak'>✖ {t}</span>", unsafe_allow_html=True)
            if not gap["weak"]:
                st.caption("None")
        with colC:
            st.markdown("**Missing (Not Assessed)**")
            for t in gap["missing"]:
                st.markdown(f"<span class='tag-missing'>? {t}</span>", unsafe_allow_html=True)
            if not gap["missing"]:
                st.caption("None")
        with colD:
            st.markdown("**Recommended Next**")
            for t in gap["recommended"]:
                st.markdown(f"→ {t}")
            if not gap["recommended"]:
                st.caption("You're on track!")

        st.markdown("---")
        if gap["recommended"]:
            top_pick = gap["recommended"][0]
            keyword = TOPIC_CONCEPT_KEYWORD.get((subject, top_pick))
            concept_text, _ = chatbot_lookup(keyword, "en") if keyword else (None, None)
            st.info(f"**Suggested starting point:** {top_pick}" + (f" — {concept_text}" if concept_text else ""))

    # ---------------- QUIZ GENERATOR ----------------
    elif page == "Quiz Generator":
        st.subheader("AI Quiz Generator")
        colA, colB, colC, colD = st.columns(4)
        with colA:
            subject = st.selectbox("Subject", SUBJECTS, key="pq_subject")
        with colB:
            topic = st.selectbox("Topic", TOPICS[subject], key="pq_topic")
        with colC:
            qtype_filter = st.selectbox("Question Type", ["Any", "MCQ", "TrueFalse", "Scenario"], key="pq_qtype")
        with colD:
            last_score = get_latest_topic_scores(st.session_state.username, subject).get(topic)
            difficulty = st.selectbox("Difficulty", ["Auto (Adaptive)", "Easy", "Medium", "Hard"], key="pq_difficulty")

        if st.button("Generate Quiz"):
            pool = QUESTION_BANK[subject][topic]
            if qtype_filter != "Any":
                pool = [q for q in pool if q["qtype"] == qtype_filter] or pool

            if difficulty == "Auto (Adaptive)":
                if last_score is None:
                    effective_difficulty = "Medium"
                elif last_score < 50:
                    effective_difficulty = "Easy"
                elif last_score < 75:
                    effective_difficulty = "Medium"
                else:
                    effective_difficulty = "Hard"
                st.caption(f"Adaptive difficulty selected: **{effective_difficulty}** (based on your last score of {last_score if last_score is not None else 'N/A'}%)")
            else:
                effective_difficulty = difficulty

            filtered = [q for q in pool if q["difficulty"] == effective_difficulty]
            final_pool = filtered if filtered else pool
            st.session_state.pq_questions = final_pool
            st.session_state.pq_active = (subject, topic, qtype_filter, difficulty)

        if st.session_state.get("pq_active") == (subject, topic, qtype_filter, difficulty) and st.session_state.get("pq_questions"):
            questions = st.session_state.pq_questions
            with st.form("practice_quiz_form"):
                answers = []
                for i, q in enumerate(questions):
                    st.markdown(f"**Q{i+1} ({q['difficulty']} · {q['qtype']}). {q['q']}**")
                    choice = st.radio("Select one:", q["options"], key=f"pq_{i}", label_visibility="collapsed")
                    answers.append(choice)
                submitted = st.form_submit_button("Submit Quiz")

            if submitted:
                correct = 0
                st.markdown("---")
                st.markdown("#### Results")
                keyword = TOPIC_CONCEPT_KEYWORD.get((subject, topic))
                for i, q in enumerate(questions):
                    selected = answers[i].split(")")[0].strip()
                    is_correct = selected == q["answer"]
                    if is_correct:
                        correct += 1
                        st.markdown(f"**Q{i+1}: Correct** ✔")
                    else:
                        st.markdown(f"**Q{i+1}: Incorrect** — correct answer was **{q['answer']}**")
                        st.caption(f"Why: {q['explanation']}")
                        if keyword:
                            concept_text, _ = chatbot_lookup(keyword, "en")
                            example_text = CONCEPT_EXAMPLES.get(keyword)
                            if concept_text:
                                st.caption(f"Concept refresher: {concept_text}")
                            if example_text:
                                st.caption(example_text)
                        st.caption("Practice more via the Revision page or by regenerating this quiz.")
                score = save_quiz_attempt(st.session_state.username, subject, topic, "practice",
                                          questions[0]["qtype"] if len(set(q["qtype"] for q in questions)) == 1 else "Mixed",
                                          effective_difficulty, correct, len(questions))
                st.markdown("---")
                st.metric("Score", f"{score}%")

    # ---------------- ASK TUTOR (CHATBOT) ----------------
    elif page == "Ask Tutor":
        st.subheader("AI Doubt Solver / Tutor Chat")
        st.caption("Ask about a concept, or say 'quiz me on Python loops'. Use the quick actions for a specific style of explanation.")

        colL, colM = st.columns([1, 2])
        with colL:
            st.session_state.chat_lang = st.selectbox("Language", list(LANGUAGES.keys()),
                                                        index=list(LANGUAGES.keys()).index(st.session_state.chat_lang))
        lang_code = LANGUAGES[st.session_state.chat_lang]

        st.markdown("**Quick actions** — pick a concept keyword (e.g. loop, recursion, function, pandas, derivative) and a mode:")
        colX, colY, colZ, colW = st.columns([2, 1, 1, 1])
        with colX:
            quick_keyword = st.text_input("Concept keyword", key="quick_kw", placeholder="e.g. recursion")
        with colY:
            simple_click = st.button("Explain Simply")
        with colZ:
            example_click = st.button("Give Example")
        with colW:
            steps_click = st.button("Explain Step-by-Step")

        if quick_keyword and (simple_click or example_click or steps_click):
            key = quick_keyword.strip().lower()
            base_text, matched_key = chatbot_lookup(key, lang_code)
            if simple_click:
                reply = f"In simple terms: {base_text}" if base_text else "I don't have that concept in my knowledge base yet — try recursion, loop, function, oop, pandas, eda, machine learning, html, css, javascript, algebra, derivative, or matrix."
            elif example_click:
                example = CONCEPT_EXAMPLES.get(matched_key) if matched_key else None
                reply = f"{base_text}\n\n{example}" if base_text and example else (base_text or "No example available for that concept yet.")
            else:
                steps = CONCEPT_STEPS.get(matched_key) if matched_key else None
                if steps:
                    reply = f"{base_text}\n\nStep-by-step:\n" + "\n".join(f"{i+1}. {s}" for i, s in enumerate(steps))
                else:
                    reply = base_text or "No step-by-step breakdown available for that concept yet."
            st.session_state.chat_history.append(("user", f"[{simple_click and 'Explain Simply' or example_click and 'Give Example' or 'Explain Step-by-Step'}] {quick_keyword}"))
            st.session_state.chat_history.append(("assistant", reply))

        st.markdown("---")
        for role, text in st.session_state.chat_history:
            with st.chat_message(role):
                st.write(text)

        user_msg = st.chat_input("Ask your tutor a question...")
        if user_msg:
            st.session_state.chat_history.append(("user", user_msg))

            if st.session_state.pending_chat_quiz:
                pending = st.session_state.pending_chat_quiz
                selected_letter = user_msg.strip().lower().replace(")", "")[:1]
                if selected_letter == pending["answer"]:
                    reply = f"Correct! {pending['explanation']}"
                else:
                    reply = f"Not quite — the correct answer was **{pending['answer']}**. {pending['explanation']}"
                st.session_state.pending_chat_quiz = None
                st.session_state.chat_history.append(("assistant", reply))

            elif "quiz" in user_msg.lower() or "test me" in user_msg.lower():
                subj, top = find_topic_for_quiz_request(user_msg)
                if not subj:
                    subj = primary_subject or SUBJECTS[0]
                    top = random.choice(TOPICS[subj])
                question = random.choice(QUESTION_BANK[subj][top])
                st.session_state.pending_chat_quiz = question
                options_text = "\n".join(question["options"])
                reply = f"Quick question on **{top}** ({subj}):\n\n{question['q']}\n\n{options_text}\n\nReply with the letter (a/b/c/d)."
                st.session_state.chat_history.append(("assistant", reply))

            else:
                answer, _ = chatbot_lookup(user_msg, lang_code)
                if answer:
                    reply = answer
                else:
                    reply = ("I don't have a canned explanation for that yet. Try asking about topics like "
                              "recursion, loops, functions, OOP, pandas, EDA, machine learning, HTML, CSS, "
                              "JavaScript, APIs, algebra, derivatives, or matrices — or say 'quiz me on <topic>'.")
                st.session_state.chat_history.append(("assistant", reply))

            st.rerun()

    # ---------------- STUDY PLAN ----------------
    elif page == "Study Plan":
        st.subheader("Personalized Study Plan")
        subject = st.selectbox("Subject", subject_list if subject_list else SUBJECTS, key="plan_subject")
        topic_scores = get_latest_topic_scores(st.session_state.username, subject)

        tab_daily, tab_exam = st.tabs(["Quick Daily Plan", "Exam Countdown Plan"])

        with tab_daily:
            scores_for_plan = topic_scores if topic_scores else {t: 0 for t in TOPICS[subject]}
            if not topic_scores:
                st.info(f"No assessment data yet for **{subject}** — showing a general starting plan.")
            plan, focus_topic = generate_daily_plan(subject, scores_for_plan)
            st.markdown(f"#### Today's Plan — {subject}")
            for duration, activity, detail in plan:
                st.markdown(
                    f"<div class='plan-item'><b>{duration} — {activity}</b><br><span style='color:#475569; font-size:0.88rem;'>{detail}</span></div>",
                    unsafe_allow_html=True,
                )

        with tab_exam:
            st.caption(f"Target date: {exam_date_val.strftime('%b %d, %Y') if exam_date_val else 'Not set (edit your profile to add one)'} · {hours_per_day or 1} hrs/day available")
            rows = generate_exam_countdown_plan(subject, topic_scores, exam_date_val, hours_per_day)
            plan_df = pd.DataFrame(rows)
            st.dataframe(plan_df, use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("#### Log Today's Study Time")
        with st.form("study_log_form"):
            log_subject = st.selectbox("Subject studied", SUBJECTS, key="log_subject")
            minutes = st.number_input("Minutes studied", min_value=5, max_value=480, value=30, step=5)
            log_date = st.date_input("Date", value=date.today())
            log_submitted = st.form_submit_button("Log Study Time")
        if log_submitted:
            log_study_time(st.session_state.username, log_subject, int(minutes), str(log_date))
            st.success(f"Logged {minutes} minutes of {log_subject} on {log_date}.")

    # ---------------- SMART REVISION ----------------
    elif page == "Revision":
        st.subheader("Smart Revision System")
        subject = st.selectbox("Subject", subject_list if subject_list else SUBJECTS, key="rev_subject")
        due = get_revision_queue(st.session_state.username, subject)

        if not due:
            st.success("Nothing urgently due for revision. Keep up the good work, or take a new assessment to refresh your profile.")
        else:
            st.markdown("#### Due for Revision")
            for topic, reason in due:
                st.markdown(f"<div class='plan-item'><b>{topic}</b><br><span style='color:#475569; font-size:0.88rem;'>{reason}</span></div>", unsafe_allow_html=True)

            revise_topic = st.selectbox("Generate a quick revision quiz for:", [t for t, _ in due])
            if st.button("Generate Revision Quiz"):
                st.session_state.rev_questions = QUESTION_BANK[subject][revise_topic]
                st.session_state.rev_active_topic = revise_topic

            if st.session_state.get("rev_active_topic") == revise_topic and st.session_state.get("rev_questions"):
                questions = st.session_state.rev_questions
                with st.form("revision_quiz_form"):
                    answers = []
                    for i, q in enumerate(questions):
                        st.markdown(f"**Q{i+1}. {q['q']}**")
                        choice = st.radio("Select one:", q["options"], key=f"rev_{i}", label_visibility="collapsed")
                        answers.append(choice)
                    submitted = st.form_submit_button("Submit Revision Quiz")
                if submitted:
                    correct = 0
                    for i, q in enumerate(questions):
                        selected = answers[i].split(")")[0].strip()
                        if selected == q["answer"]:
                            correct += 1
                    score = save_quiz_attempt(st.session_state.username, subject, revise_topic, "practice", "Mixed", "Mixed", correct, len(questions))
                    st.metric("Revision Score", f"{score}%")

    # ---------------- PROGRESS DASHBOARD ----------------
    elif page == "Progress":
        st.subheader("Learning Progress Dashboard")
        attempts_df = get_attempts_df(st.session_state.username)
        study_df = get_study_df(st.session_state.username)
        badges, streak = get_achievements(st.session_state.username)

        col1, col2, col3, col4, col5 = st.columns(5)
        col1.metric("Assessments Taken", len(attempts_df[attempts_df.quiz_type == "assessment"]) if not attempts_df.empty else 0)
        col2.metric("Practice Quizzes", len(attempts_df[attempts_df.quiz_type == "practice"]) if not attempts_df.empty else 0)
        mastered = attempts_df[attempts_df.score >= 75]["topic"].nunique() if not attempts_df.empty else 0
        col3.metric("Topics Mastered", mastered)
        total_minutes = int(study_df["minutes"].sum()) if not study_df.empty else 0
        col4.metric("Study Minutes Logged", total_minutes)
        col5.metric("Current Streak", f"{streak} day(s)")

        if attempts_df.empty:
            st.info("No quiz data yet. Take an assessment or practice quiz to see your progress here.")
        else:
            st.markdown("---")
            st.markdown("#### Average Score by Topic")
            topic_avg = attempts_df.groupby("topic")["score"].mean().sort_values()
            st.bar_chart(topic_avg)

            st.markdown("#### Score Trend Over Time")
            trend_df = attempts_df.copy()
            trend_df["taken_at"] = pd.to_datetime(trend_df["taken_at"])
            trend_df = trend_df.sort_values("taken_at").set_index("taken_at")["score"]
            st.line_chart(trend_df)

            st.markdown("#### Weak vs Strong Topics (Latest Assessment)")
            for subject in subject_list:
                scores = get_latest_topic_scores(st.session_state.username, subject)
                if scores:
                    weak = [t for t, s in scores.items() if s < 50]
                    strong = [t for t, s in scores.items() if s >= 75]
                    st.markdown(f"**{subject}**")
                    st.markdown(f"- Strong: {', '.join(strong) if strong else 'None yet'}")
                    st.markdown(f"- Weak: {', '.join(weak) if weak else 'None'}")

        if not study_df.empty:
            st.markdown("---")
            st.markdown("#### Study Time by Subject")
            study_summary = study_df.groupby("subject")["minutes"].sum()
            st.bar_chart(study_summary)

        st.markdown(
            f'<div class="footer-note">{STUDENT_NAME} &nbsp;·&nbsp; {ROLL_NUMBER} &nbsp;·&nbsp; {COURSE_NAME}</div>',
            unsafe_allow_html=True,
        )

    # ---------------- ACHIEVEMENTS ----------------
    elif page == "Achievements":
        st.subheader("Achievements & Motivation")
        badges, streak = get_achievements(st.session_state.username)
        st.metric("Current Study Streak", f"{streak} day(s)")
        st.markdown("---")
        cols = st.columns(3)
        for i, (name, earned, desc) in enumerate(badges):
            with cols[i % 3]:
                css_class = "badge-card" if earned else "badge-card badge-locked"
                icon = "🏅" if earned else "🔒"
                st.markdown(
                    f"<div class='{css_class}'>{icon} <b>{name}</b><br><span style='font-size:0.78rem;'>{desc}</span></div>",
                    unsafe_allow_html=True,
                )

# ----------------------------------------------------------------------------
# STAGE: TEACHER DASHBOARD
# ----------------------------------------------------------------------------
elif st.session_state.stage == "teacher_app":
    teacher_profile = get_profile(st.session_state.username)
    teacher_name = teacher_profile[0] if teacher_profile else st.session_state.username
    st.subheader(f"Instructor Dashboard — {teacher_name}")

    students = get_all_students()
    if not students:
        st.info("No student accounts have been created yet.")
    else:
        rows = []
        all_weak_topics = []
        for s_username in students:
            s_profile = get_profile(s_username)
            if not s_profile:
                continue
            (s_name, s_class, s_subjects, s_primary, s_level, s_goals,
             s_style, s_exam, s_hours) = s_profile
            attempts = get_attempts_df(s_username)
            study_df = get_study_df(s_username)
            avg_score = round(attempts["score"].mean(), 1) if not attempts.empty else None
            status = predict_status(s_username, s_primary) if s_primary else "No data"
            alerts = get_alerts(s_username, (s_subjects or "").split(","))
            last_active = None
            if not attempts.empty:
                last_active = pd.to_datetime(attempts["taken_at"]).max().strftime("%Y-%m-%d")
            if s_primary:
                scores = get_latest_topic_scores(s_username, s_primary)
                weak = [t for t, sc in scores.items() if sc < 50]
                all_weak_topics.extend(weak)
            else:
                weak = []
            rows.append({
                "Student": s_name or s_username,
                "Class": s_class or "-",
                "Primary Subject": s_primary or "-",
                "Avg Score": avg_score if avg_score is not None else "No data",
                "Status": status,
                "Weak Topics": ", ".join(weak) if weak else "None",
                "Alerts": len(alerts),
                "Last Active": last_active or "Never",
            })

        df_students = pd.DataFrame(rows)
        st.markdown("#### Student Overview")
        st.dataframe(df_students, use_container_width=True, hide_index=True)

        at_risk = df_students[df_students["Status"] == "At Risk"]
        if not at_risk.empty:
            st.markdown("---")
            st.markdown("#### Students At Risk")
            for _, row in at_risk.iterrows():
                st.markdown(f"<div class='alert-box'>⚠ <b>{row['Student']}</b> — {row['Primary Subject']} — Weak: {row['Weak Topics']}</div>", unsafe_allow_html=True)

        if all_weak_topics:
            st.markdown("---")
            st.markdown("#### Common Weak Topics Across Students")
            counts = Counter(all_weak_topics)
            weak_series = pd.Series(counts).sort_values(ascending=False)
            st.bar_chart(weak_series)

    st.markdown(
        f'<div class="footer-note">{STUDENT_NAME} &nbsp;·&nbsp; {ROLL_NUMBER} &nbsp;·&nbsp; {COURSE_NAME}</div>',
        unsafe_allow_html=True,
    )
