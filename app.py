from flask import Flask, render_template, request, redirect, url_for, session
import sqlite3
import fitz
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import os

app = Flask(__name__)

app.secret_key = "ai_resume_secret_key"

DATABASE = "database.db"
UPLOAD_FOLDER = "uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ---------------- DATABASE ----------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


init_db()


# ---------------- SKILLS ----------------

SKILLS = [
    "python", "java", "c", "c++", "sql",
    "mysql", "machine learning", "deep learning",
    "flask", "django", "html", "css",
    "javascript", "react", "node.js",
    "git", "github", "aws", "docker",
    "data science", "pandas", "numpy",
    "scikit-learn", "nlp"
]


# ---------------- PDF EXTRACTION ----------------

def extract_pdf_text(file_path):
    text = ""

    document = fitz.open(file_path)

    for page in document:
        text += page.get_text()

    document.close()

    return text


# ---------------- SKILL EXTRACTION ----------------

def extract_skills(text):

    text = text.lower()
    found = []

    for skill in SKILLS:

        if skill in text:
            found.append(skill)

    return found


# ---------------- SIMILARITY ----------------

def calculate_similarity(resume_text, job_description):

    documents = [
        resume_text,
        job_description
    ]

    vectorizer = TfidfVectorizer(
        stop_words="english"
    )

    vectors = vectorizer.fit_transform(documents)

    similarity = cosine_similarity(
        vectors[0:1],
        vectors[1:2]
    )[0][0]

    return round(similarity * 100, 2)


# =====================================================
# LOGIN
# =====================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ? AND password = ?",
            (email, password)
        ).fetchone()

        conn.close()

        if user:

            session["user_id"] = user["id"]
            session["user_name"] = user["name"]

            return redirect(url_for("index"))

        else:

            return render_template(
                "login.html",
                error="Invalid email or password"
            )

    return render_template("login.html")


# =====================================================
# REGISTER
# =====================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db()

        try:

            conn.execute(
                """
                INSERT INTO users
                (name, email, password)
                VALUES (?, ?, ?)
                """,
                (name, email, password)
            )

            conn.commit()
            conn.close()

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            conn.close()

            return render_template(
                "register.html",
                error="Email already registered"
            )

    return render_template("register.html")


# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# =====================================================
# RESUME MATCHING
# =====================================================

@app.route("/", methods=["GET", "POST"])
def index():

    # User must login first
    if "user_id" not in session:
        return redirect(url_for("login"))

    result = None

    if request.method == "POST":

        resume = request.files["resume"]

        job_description = request.form[
            "job_description"
        ]

        if resume.filename == "":
            return "Please upload a resume."

        file_path = os.path.join(
            UPLOAD_FOLDER,
            resume.filename
        )

        resume.save(file_path)

        # Extract resume text
        resume_text = extract_pdf_text(
            file_path
        )

        # Calculate similarity
        score = calculate_similarity(
            resume_text,
            job_description
        )

        # Extract skills
        resume_skills = extract_skills(
            resume_text
        )

        job_skills = extract_skills(
            job_description
        )

        matching_skills = [
            skill
            for skill in job_skills
            if skill in resume_skills
        ]

        missing_skills = [
            skill
            for skill in job_skills
            if skill not in resume_skills
        ]

        if score >= 80:

            recommendation = "Excellent Match"

        elif score >= 65:

            recommendation = "Good Match"

        elif score >= 50:

            recommendation = "Moderate Match"

        else:

            recommendation = "Low Match"

        result = {

            "score": score,

            "recommendation": recommendation,

            "matching_skills": matching_skills,

            "missing_skills": missing_skills
        }

    return render_template(
        "index.html",
        result=result,
        user_name=session.get("user_name")
    )


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == "__main__":

    app.run(
        debug=True,
        host="0.0.0.0",
        port=5000
    )