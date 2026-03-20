import os
import requests
import pandas as pd
import time
import random
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import quote_plus
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

SEARCH_ROLE     = "data engineer"
SEARCH_LOCATION = "india"
MAX_PAGES       = 3
DELAY_SECONDS   = 2

_PG_PASSWORD = quote_plus(os.getenv("DB_PASSWORD", ""))
_PG_USER     = os.getenv("DB_USER",     "postgres")
_PG_HOST     = os.getenv("DB_HOST",     "localhost")
_PG_PORT     = os.getenv("DB_PORT",     "5432")
_PG_DB       = os.getenv("DB_NAME",     "jobsdb")

DB_URL = f"postgresql://{_PG_USER}:{_PG_PASSWORD}@{_PG_HOST}:{_PG_PORT}/{_PG_DB}"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/122.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/121.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/120.0 Safari/537.36",
]

def get_headers():
    return {
        "User-Agent"      : random.choice(USER_AGENTS),
        "Accept-Language" : "en-US,en;q=0.9",
        "Accept-Encoding" : "gzip, deflate",
        "Accept"          : "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }


def scrape_internshala(role=SEARCH_ROLE, pages=MAX_PAGES):
    print("\n[Internshala] Starting scrape...")
    jobs      = []
    role_slug = role.replace(" ", "-")

    for page in range(1, pages + 1):
        url = f"https://internshala.com/jobs/{role_slug}-jobs/page-{page}"
        print(f"  Fetching page {page}: {url}")

        try:
            response  = requests.get(url, headers=get_headers(), timeout=10)
            response.raise_for_status()
            soup      = BeautifulSoup(response.text, "html.parser")
            job_cards = soup.find_all("div", class_="individual_internship")

            if not job_cards:
                print(f"  No more jobs on page {page}. Stopping.")
                break

            for card in job_cards:
                try:
                    title    = card.find("h3", class_="job-internship-name")
                    company  = card.find("p",  class_="company-name")
                    location = card.find("a",  class_="location_link")
                    salary   = card.find("span", class_="stipend")
                    skills   = card.find_all("span", class_="round_tabs")
                    link     = card.find("a", class_="job-internship-name")

                    jobs.append({
                        "source"     : "internshala",
                        "title"      : title.get_text(strip=True)    if title    else None,
                        "company"    : company.get_text(strip=True)  if company  else None,
                        "location"   : location.get_text(strip=True) if location else None,
                        "salary"     : salary.get_text(strip=True)   if salary   else None,
                        "skills"     : " | ".join([s.get_text(strip=True) for s in skills]) if skills else None,
                        "apply_url"  : "https://internshala.com" + link["href"] if link and link.get("href") else None,
                        "posted_date": None,
                        "scraped_at" : datetime.now(),
                    })
                except Exception:
                    continue

            print(f"  Collected {len(job_cards)} jobs from page {page}")
            time.sleep(DELAY_SECONDS + random.uniform(0, 1))

        except requests.exceptions.RequestException as e:
            print(f"  Request failed: {e}")
            break

    print(f"[Internshala] Total: {len(jobs)} jobs")
    return jobs


def scrape_naukri(role=SEARCH_ROLE, pages=MAX_PAGES):
    print("\n[Naukri] Starting scrape...")
    jobs      = []
    role_slug = role.replace(" ", "-")

    for page in range(1, pages + 1):
        url = f"https://www.naukri.com/{role_slug}-jobs-{page}"
        print(f"  Fetching page {page}: {url}")

        try:
            response  = requests.get(url, headers=get_headers(), timeout=10)
            response.raise_for_status()
            soup      = BeautifulSoup(response.text, "html.parser")
            job_cards = soup.find_all("div", class_="srp-jobtuple-wrapper")

            if not job_cards:
                job_cards = soup.find_all("div", attrs={"data-job-id": True})

            if not job_cards:
                print(f"  No job cards on page {page}. Tip: inspect naukri.com and update class name.")
                break

            for card in job_cards:
                try:
                    title_tag = card.find("a", class_="title") or card.find("a", class_="jobTitle")
                    company   = card.find("a", class_="comp-name") or card.find("span", class_="comp-name")
                    location  = card.find("span", class_="locWdth") or card.find("span", class_="location")
                    salary    = card.find("span", class_="sal") or card.find("span", class_="salary")
                    skills    = card.find("ul", class_="tags-gt") or card.find("ul", class_="tags")
                    posted    = card.find("span", class_="job-post-day")

                    jobs.append({
                        "source"     : "naukri",
                        "title"      : title_tag.get_text(strip=True)         if title_tag else None,
                        "company"    : company.get_text(strip=True)           if company   else None,
                        "location"   : location.get_text(strip=True)          if location  else None,
                        "salary"     : salary.get_text(strip=True)            if salary    else None,
                        "skills"     : skills.get_text(" | ", strip=True)     if skills    else None,
                        "apply_url"  : title_tag["href"]                      if title_tag and title_tag.get("href") else None,
                        "posted_date": posted.get_text(strip=True)            if posted    else None,
                        "scraped_at" : datetime.now(),
                    })
                except Exception:
                    continue

            print(f"  Collected {len(job_cards)} jobs from page {page}")
            time.sleep(DELAY_SECONDS + random.uniform(0, 1))

        except requests.exceptions.RequestException as e:
            print(f"  Request failed: {e}")
            break

    print(f"[Naukri] Total: {len(jobs)} jobs")
    return jobs


def scrape_indeed(role=SEARCH_ROLE, location=SEARCH_LOCATION, pages=MAX_PAGES):
    print("\n[Indeed] Starting scrape...")
    jobs  = []
    query = role.replace(" ", "+")

    for page in range(pages):
        start = page * 10
        url   = f"https://in.indeed.com/jobs?q={query}&l={location}&start={start}"
        print(f"  Fetching page {page + 1}: {url}")

        try:
            response  = requests.get(url, headers=get_headers(), timeout=10)
            response.raise_for_status()
            soup      = BeautifulSoup(response.text, "html.parser")
            job_cards = soup.find_all("div", class_="job_seen_beacon")

            if not job_cards:
                job_cards = soup.find_all("li", class_="css-1ac2h1w")

            if not job_cards:
                print(f"  No job cards on page {page + 1}.")
                break

            for card in job_cards:
                try:
                    title_tag = card.find("span", {"id": lambda x: x and x.startswith("jobTitle")})
                    company   = card.find("span", class_="companyName")
                    location  = card.find("div",  class_="companyLocation")
                    salary    = card.find("div",  class_="salary-snippet-container")
                    posted    = card.find("span", class_="date")
                    link      = card.find("a",    class_="jcs-JobTitle")

                    jobs.append({
                        "source"     : "indeed",
                        "title"      : title_tag.get_text(strip=True)  if title_tag else None,
                        "company"    : company.get_text(strip=True)    if company   else None,
                        "location"   : location.get_text(strip=True)   if location  else None,
                        "salary"     : salary.get_text(strip=True)     if salary    else None,
                        "skills"     : None,
                        "apply_url"  : "https://in.indeed.com" + link["href"] if link and link.get("href") else None,
                        "posted_date": posted.get_text(strip=True)     if posted    else None,
                        "scraped_at" : datetime.now(),
                    })
                except Exception:
                    continue

            print(f"  Collected {len(job_cards)} jobs from page {page + 1}")
            time.sleep(DELAY_SECONDS + random.uniform(0, 1))

        except requests.exceptions.RequestException as e:
            print(f"  Request failed: {e}")
            break

    print(f"[Indeed] Total: {len(jobs)} jobs")
    return jobs


def clean_data(jobs: list) -> pd.DataFrame:
    print("\n[Clean] Cleaning data...")
    df = pd.DataFrame(jobs)

    if df.empty:
        print("[Clean] No data to clean!")
        return df

    df.dropna(subset=["title", "company"], inplace=True)
    df.drop_duplicates(subset=["title", "company"], inplace=True)

    for col in ["title", "company", "location", "salary"]:
        if col in df.columns:
            df[col] = df[col].str.strip()

    if "skills" in df.columns:
        df["skills"] = df["skills"].str.lower()

    df.reset_index(drop=True, inplace=True)
    print(f"[Clean] Cleaned dataset: {len(df)} rows")
    return df


def save_to_csv(df: pd.DataFrame, filename="jobs_output.csv"):
    df.to_csv(filename, index=False)
    print(f"\n[CSV] Saved {len(df)} rows → {filename}")


def load_to_postgres(df: pd.DataFrame, table="jobs"):
    print(f"\n[DB] Connecting to PostgreSQL...")
    try:
        engine = create_engine(DB_URL)

        with engine.connect() as conn:
            conn.execute(text(f"""
                CREATE TABLE IF NOT EXISTS {table} (
                    id           SERIAL PRIMARY KEY,
                    source       VARCHAR(50),
                    title        TEXT,
                    company      TEXT,
                    location     TEXT,
                    salary       TEXT,
                    skills       TEXT,
                    apply_url    TEXT,
                    posted_date  TEXT,
                    scraped_at   TIMESTAMP
                )
            """))
            conn.commit()

        df.to_sql(table, engine, if_exists="append", index=False)
        print(f"[DB] Successfully loaded {len(df)} rows into PostgreSQL!")

    except Exception as e:
        print(f"[DB] Error: {e}")
        print("[DB] Saving to CSV as fallback...")
        save_to_csv(df)


def run_pipeline():
    print("=" * 55)
    print("  Job Market Intelligence Pipeline  v3.0")
    print(f"  Role: {SEARCH_ROLE.title()} | {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    print("=" * 55)

    all_jobs = []
    all_jobs.extend(scrape_internshala())
    all_jobs.extend(scrape_naukri())
    all_jobs.extend(scrape_indeed())

    if not all_jobs:
        print("\n[Pipeline] No jobs collected. Exiting.")
        return

    print(f"\n[Pipeline] Raw jobs collected: {len(all_jobs)}")

    df = clean_data(all_jobs)

    if df.empty:
        print("[Pipeline] Nothing left after cleaning.")
        return

    save_to_csv(df)
    load_to_postgres(df)

    print("\n[Pipeline] Completed successfully!")
    print(f"  Final records  : {len(df)}")
    print(f"  Sources        : {df['source'].value_counts().to_dict()}")
    top_loc = df['location'].value_counts().head(3).to_dict() if "location" in df else {}
    print(f"  Top locations  : {top_loc}")


if __name__ == "__main__":
    run_pipeline()