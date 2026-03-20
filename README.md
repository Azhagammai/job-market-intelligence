# Job Market Intelligence — Data Engineer

A fully automated data pipeline that scrapes Data Engineer job listings
from Naukri, Indeed, and Internshala daily and displays them on a live dashboard.

## Tech Stack
- Python, BeautifulSoup, Pandas
- Flask REST API
- PostgreSQL + SQLAlchemy
- HTML/CSS/JS Dashboard
- Apache Airflow (scheduling)

## How to Run

1. Install dependencies:
   pip install -r requirements.txt

2. Create a .env file with your DB credentials (see .env.example)

3. Run the scraper:
   python job_scraper.py

4. Start the Flask server:
   python app.py

5. Open dashboard.html in your browser
```

Also create `.env.example` (safe version of `.env` to share):
```
```
DB_PASSWORD=your_password_here
DB_USER=postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=jobsdb
```
# SnapShot
<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/7cf20469-0b9a-494a-a4db-9796ff702dd2" />

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/6b7f69fb-26bc-4626-b2b7-cb82a6513bbe" />

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/5c57f07b-bb4f-4881-b757-a4089f5f8d09" />

<img width="1920" height="1080" alt="image" src="https://github.com/user-attachments/assets/db3e7931-a346-4bc5-aba1-f0f1e03c807a" />





