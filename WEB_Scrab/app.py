from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
from urllib.parse import quote_plus
from sqlalchemy import create_engine
import pandas as pd
import os
from datetime import datetime

load_dotenv()

app = Flask(__name__)
CORS(app)

CSV_FILE = "jobs_output.csv"

_PG_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
_PG_USER     = os.getenv("DB_USER",  "postgres")
_PG_HOST     = os.getenv("DB_HOST",  "localhost")
_PG_PORT     = os.getenv("DB_PORT",  "5432")
_PG_DB       = os.getenv("DB_NAME",  "jobsdb")

DB_URL = f"postgresql://{_PG_USER}:{_PG_PASSWORD}@{_PG_HOST}:{_PG_PORT}/{_PG_DB}"


def load_jobs():
    if not os.path.exists(CSV_FILE):
        return pd.DataFrame()
    df = pd.read_csv(CSV_FILE)
    for col in df.columns:
        if df[col].dtype == object:
            df[col] = df[col].fillna("N/A")
        else:
            df[col] = df[col].fillna(0)
    return df


def build_apply_url(row):
    source  = str(row.get("source",    "")).lower().strip()
    title   = str(row.get("title",     "")).strip()
    company = str(row.get("company",   "")).strip()
    url     = str(row.get("apply_url", "N/A")).strip()

    if url and url != "N/A" and url.startswith("http"):
        return url

    query = (title + " " + company).replace(" ", "+")
    if source == "internshala":
        return f"https://internshala.com/jobs/{title.lower().replace(' ', '-')}-jobs/"
    elif source == "naukri":
        return f"https://www.naukri.com/{title.lower().replace(' ', '-')}-jobs?q={query}"
    elif source == "indeed":
        return f"https://in.indeed.com/jobs?q={query}"
    else:
        return f"https://www.google.com/search?q={query}+job+apply"


@app.route("/api/metrics")
def metrics():
    df = load_jobs()
    if df.empty:
        return jsonify({"total_jobs": 0, "companies": 0, "remote_pct": 0})

    total      = len(df)
    companies  = df["company"].nunique() if "company" in df.columns else 0
    remote_pct = 0
    if "location" in df.columns:
        remote     = df["location"].str.lower().str.contains("remote", na=False).sum()
        remote_pct = round((remote / total) * 100) if total > 0 else 0

    return jsonify({
        "total_jobs" : total,
        "companies"  : companies,
        "remote_pct" : remote_pct,
    })


@app.route("/api/skills")
def skills():
    df = load_jobs()
    if df.empty or "skills" not in df.columns:
        return jsonify([])

    skill_series = df["skills"].replace("N/A", "").dropna()
    skill_series = skill_series[skill_series != ""].str.split("|")
    all_skills   = [s.strip().lower() for sub in skill_series for s in sub if s.strip()]

    skill_counts = {}
    for s in all_skills:
        skill_counts[s] = skill_counts.get(s, 0) + 1

    top_skills = sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:8]
    max_count  = top_skills[0][1] if top_skills else 1

    return jsonify([
        {
            "name" : name.title(),
            "count": count,
            "pct"  : round((count / max_count) * 100),
        }
        for name, count in top_skills
    ])


@app.route("/api/jobs")
def jobs():
    df = load_jobs()
    if df.empty:
        return jsonify([])

    latest  = df.tail(10).iloc[::-1]
    records = []
    for _, row in latest.iterrows():
        loc = row.get("location", "N/A")
        sal = row.get("salary",   "N/A")
        records.append({
            "title"    : row.get("title",   "N/A"),
            "company"  : row.get("company", "N/A"),
            "location" : loc if loc not in ["N/A", "0", 0] else "India",
            "salary"   : sal if sal not in ["N/A", "0", 0] else "Not disclosed",
            "skills"   : row.get("skills",  ""),
            "source"   : row.get("source",  ""),
            "apply_url": build_apply_url(row),
        })
    return jsonify(records)


@app.route("/api/companies")
def companies():
    df = load_jobs()
    if df.empty or "company" not in df.columns:
        return jsonify([])

    top = df["company"].value_counts().head(6)
    return jsonify([
        {"name": name, "count": int(count)}
        for name, count in top.items()
    ])


@app.route("/api/sources")
def sources():
    df = load_jobs()
    if df.empty or "source" not in df.columns:
        return jsonify([])

    counts = df["source"].value_counts()
    return jsonify([
        {"name": name, "count": int(count)}
        for name, count in counts.items()
    ])


@app.route("/api/status")
def status():
    csv_exists  = os.path.exists(CSV_FILE)
    last_update = "Never"

    if csv_exists:
        mtime       = os.path.getmtime(CSV_FILE)
        last_update = datetime.fromtimestamp(mtime).strftime("%d %b %Y %I:%M %p")

    df    = load_jobs()
    total = len(df) if not df.empty else 0

    return jsonify({
        "csv_exists" : csv_exists,
        "last_update": last_update,
        "total_rows" : total,
    })


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "time": datetime.now().isoformat()})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)