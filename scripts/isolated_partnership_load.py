"""Run PlaceAI's partnership workflow against a fresh, disposable SQLite database."""
import csv
import hashlib
import io
import json
import os
import random
import secrets
import time
from collections import Counter
from datetime import date, timedelta
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
if (
    os.getenv("PLACEAI_ISOLATED_LOAD_TEST") != "true"
    or os.getenv("RENDER_SERVICE_NAME") != "placeai-partnership-load"
    or os.getenv("DATABASE_URL")
):
    raise SystemExit("This seeder only runs during the isolated review service build.")
OUT = ROOT / "placeai-load-artifacts"
OUT.mkdir(exist_ok=True)
DB = OUT / "load-test.sqlite"
if DB.exists():
    raise SystemExit("Use a fresh test database for each load run.")
os.environ.update(
    ENVIRONMENT="test", DATABASE_URL=f"sqlite:///{DB}", AUTO_CREATE_SCHEMA="true",
    ENABLE_PROCESSING_QUEUE="true", HIRING_REPORT_EMAIL_ENABLED="false",
    ENABLE_ASSESSMENT_QUEUE="false", ALLOW_TALENT_POOL_SEARCH="false",
    UPLOAD_DIR="placeai-load-artifacts/uploaded-resumes", BASE_URL="http://testserver",
    ALLOWED_ORIGINS="http://testserver", JWT_SECRET_KEY=secrets.token_urlsafe(48),
    JWT_REFRESH_SECRET_KEY=secrets.token_urlsafe(48),
)
os.environ.pop("VERCEL", None)
os.environ.pop("RENDER", None)

from argon2 import PasswordHasher
from fastapi import Response, UploadFile
from fastapi.testclient import TestClient
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from starlette.requests import Request
from app import processing_queue, ranking_tasks
from app.app import app
from app.database import Base, SessionLocal, engine
from app.models import (
    AccountProtection, Application, CandidateRankingRun, Job, RecruiterProfile,
    Resume, StudentProfile, User, UserRole, utcnow,
)
from app.partnership_screening import ScreeningRubric
from app.profile_completeness import profile_completion
from app.routers import jobs, platform_screening, students
from app.schemas import ApplicationCreate, JobCreate

COUNT = 2000
ROLE = "Software Development Intern — Backend Platform"
COMPANY = "Cedarline Developer Systems (fictional test employer)"
DESCRIPTION = (
    "A 16-week paid, hybrid internship in Pune, India, with a fictional developer-tools team. "
    "Stipend: INR 25,000/month. Hours: 35/week. Start: February 2027. "
    "Own a small backend feature with a mentor, implement REST APIs and relational queries, "
    "write unit tests, and document your work in a Git pull request. Use Python, SQL, Git and Docker. "
    "Open to students graduating in 2027 or 2028. Coursework and independent projects count as evidence. "
    "Screening reviews technical evidence, followed by human shortlist approval and a practical interview. "
    "There is no application fee. Fictional load-test posting with no real hiring."
)
RUBRIC = ScreeningRubric(
    target_count=20, skills=["Python", "SQL", "unit testing | unit tests"],
    projects=["REST APIs | REST API", "database design"],
    experience=["code review | pull requests"], achievements=["hackathon"],
    tools=["Git", "Docker"],
)
FIRST = "Aditi Ananya Anika Aarav Aditya Arjun Bhavna Dev Divya Esha Farhan Gauri Harsh Ira Ishaan Jiya Kabir Kavya Kiran Lakshmi Maya Meera Mihir Naina Nikhil Noor Om Pari Rhea Rishi Rohan Riya Saanvi Sana Sid Siya Tara Varun Veer Zoya".split()
LAST = "Agrawal Ahuja Bansal Bhat Chandra Das Desai Dubey Fernandes Ghosh Gupta Iyer Jain Joshi Kapoor Khan Kulkarni Mahajan Malhotra Mehta Menon Mishra Mukherjee Nair Nayak Pandey Patil Pillai Rao Reddy Roy Sen Shah Sharma Singh Sinha Sood Thomas Verma Yadav Zaveri Deshpande Saxena Shetty Prasad Sethi Arora Bose Suri Pathak".split()
COLLEGES = ("Cedarline Institute of Technology", "Riverbend College of Engineering", "Northbridge Technical College", "Deccan Valley School of Technology")
PRODUCTS = ("placement tracker", "inventory portal", "event booking tool", "expense dashboard", "library catalog", "study planner", "issue tracker", "lab reservation service")


def add_user(db, identifier, email, password, role, hasher):
    user = User(id=identifier, username=identifier, email=email, hashed_password=hasher.hash(password),
                role=role, is_active=True, email_verified=False, workspace_guide_pending=False)
    db.add(user)
    db.flush()
    db.add(AccountProtection(user_id=user.id, verification_required=False))
    return user


def resume_pdf(name, email, college, cgpa, year, n):
    rng = random.Random(40149 + n)
    strong = n % 100 == 0
    product = rng.choice(PRODUCTS)
    skills = rng.choice(["Python, JavaScript, Git", "Java, HTML, SQL", "Python, TypeScript, Git", "C++, React, Git", "JavaScript, SQL, Docker"])
    if strong:
        skills = "Python, SQL, unit testing, Git, Docker"
    statements = [f"Implemented a {product} for {rng.randint(12, 145)} simulated users."]
    options = [
        "Built REST APIs for account and record management.",
        "Designed database design documentation and normalized tables.",
        "Implemented Python validation for incoming records.",
        "Optimized SQL queries for the search workflow.",
        "Developed unit tests for common and invalid inputs.",
        "Created Git branches for incremental changes.",
        "Deployed a Docker container for reproducible local development.",
    ]
    selected = rng.sample(options, rng.randint(0, 6)) if not strong else options
    statements.extend(selected)
    experience = ["Maintained a team backlog and wrote brief feature documentation."]
    if strong or rng.random() < .34:
        experience.append("Led code review on pull requests and recorded feedback.")
    achievements = ["Presented a working prototype at a student project showcase."]
    if strong or rng.random() < .13:
        achievements.append("Placed as a finalist in a campus hackathon.")
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, pageCompression=1)
    pdf.setTitle(f"{name} | Synthetic software development resume")
    pdf.setFont("Helvetica-Bold", 21)
    pdf.drawString(47, 783, name)
    pdf.setFont("Helvetica", 10)
    pdf.drawString(47, 762, f"Software Development Intern | {email}")
    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawString(47, 742, "FICTIONAL TEST PROFILE  |  PLACEAI LOAD TEST")
    y = 713
    for label, rows in (
        ("Education", [f"{college} | B.Tech, Computer Science", f"Expected graduation: {year} | CGPA: {cgpa:.2f}/10"]),
        ("Skills", [skills]), ("Projects", statements), ("Experience", experience), ("Achievements", achievements),
    ):
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(47, y, label)
        y -= 19
        pdf.setFont("Helvetica", 10)
        for line in rows:
            pdf.drawString(47, y, line)
            y -= 15
        y -= 14
    pdf.save()
    return buffer.getvalue(), skills.split(", ")


def main():
    began = time.perf_counter()
    Base.metadata.create_all(engine)
    passwords = {
        "student": os.environ["LOAD_TEST_STUDENT_PASSWORD"],
        "recruiter": os.environ["LOAD_TEST_RECRUITER_PASSWORD"],
        "admin": secrets.token_urlsafe(24),
    }
    key = os.environ["LOAD_TEST_PASSWORD_SEED"].encode()
    hasher = PasswordHasher(time_cost=1, memory_cost=8192, parallelism=1)
    assert engine.url.get_backend_name() == "sqlite"
    request = Request({"type": "http", "headers": [], "client": ("127.0.0.1", 4000), "method": "POST", "path": "/students/resume"})
    by_application = {}
    with SessionLocal() as db, ZipFile(OUT / "PlaceAI-2000-applicant-evidence.zip", "w", ZIP_DEFLATED) as bundle:
        recruiter = add_user(db, "load-recruiter", "placeai-load-recruiter@example.com", passwords["recruiter"], UserRole.recruiter, hasher)
        admin = add_user(db, "load-admin", "placeai-load-admin@example.com", passwords["admin"], UserRole.platform_admin, hasher)
        db.add(RecruiterProfile(user_id=recruiter.id, company_name=COMPANY, full_name="Demo Hiring Lead", is_verified=True,
                                agreement_reference="FICTIONAL-LOAD-2000", agreement_signed_on=date(2027, 1, 2)))
        db.commit()
        job = jobs.create_job(JobCreate(title=ROLE, description=DESCRIPTION, location="Pune, India (hybrid)",
            job_type="Internship", salary_range="INR 25,000/month", experience_required="Student projects accepted",
            required_skills=["Python", "SQL", "unit tests", "Git"], preferred_roles=["Backend Development"],
            deadline=utcnow() + timedelta(days=30), partnership_hiring=True), recruiter, db)
        job_id = job.id
        for n in range(1, COUNT + 1):
            identifier = f"applicant-{n:04d}"
            email = f"{identifier}@example.com"
            name = f"{FIRST[(n-1) % len(FIRST)]} {LAST[(n-1) // len(FIRST)]}"
            college = COLLEGES[(n-1) % len(COLLEGES)]
            cgpa = (670 + (n * 137) % 318) / 100
            year = 2027 + n % 2
            password = passwords["student"] if n in (1, 100) else hashlib.blake2b(identifier.encode(), key=key, digest_size=24).hexdigest()
            user = add_user(db, identifier, email, password, UserRole.student, hasher)
            pdf, skills = resume_pdf(name, email, college, cgpa, year, n)
            profile = StudentProfile(user_id=user.id, full_name=name, college=college, degree="B.Tech",
                branch="Computer Science", cgpa=cgpa, graduation_year=year, phone=f"000000{n:04d}",
                placement_opt_in=True, is_verified=True)
            profile.skills = skills
            profile.desired_roles = ["Software Development Intern", "Backend Development"]
            db.add(profile)
            db.flush()
            students.upload_resume(request, UploadFile(io.BytesIO(pdf), filename=f"{identifier}.pdf"), user, db)
            assert profile_completion(profile)["percent"] == 100, identifier
            application = students.apply_to_job(job_id, ApplicationCreate(), user, db)
            by_application[application.id] = dict(candidate=identifier, name=name, email=email, college=college, cgpa=cgpa, graduation_year=year)
            bundle.writestr(f"Resumes/{identifier}.pdf", pdf)
            if n % 250 == 0:
                print(f"Stored resumes and submitted applications: {n}/{COUNT}", flush=True)
        assert db.query(Resume).count() == COUNT and db.query(Application).count() == COUNT
        run = platform_screening.start_screening(job_id, RUBRIC, Response(), admin, db)
        run_id = run["id"]
        assert run["total_applicants"] == COUNT
        started_ranking = time.perf_counter()
        batches = 0
        while claim := processing_queue.claim(db, max_concurrency=1):
            assert claim[1] == "candidate_ranking_batch", claim[1]
            db.info["processing_lease"] = (claim[0], claim[4])
            ranking_tasks.handle_candidate_ranking_batch(db, claim[2], json.loads(claim[3]))
            assert processing_queue.finish(db, claim[0], claim[4], complete=True)
            db.info.pop("processing_lease", None)
            batches += 1
        rank_seconds = time.perf_counter() - started_ranking
        rows = []
        for offset in range(0, COUNT, 100):
            page = platform_screening.screening_results(job_id, run_id, Response(), 100, offset, admin, db)
            rows.extend(page["items"])
        scores = [r["score"] for r in rows]
        assert len(rows) == COUNT and all(s is not None for s in scores)
        assert scores == sorted(scores, reverse=True)
        assert len({r["application_id"] for r in rows}) == COUNT
        top = rows[:20]
        selected = {r["application_id"] for r in top}
        print(f"Scored {len(rows)} candidates in {batches} batches. Cutoff {scores[19]}/{scores[20]}.", flush=True)
        platform_screening.approve_screening_shortlist(job_id, run_id,
            platform_screening.ShortlistApproval(application_ids=[r["application_id"] for r in top]), Response(), admin, db)
        export = jobs.export_applicant_match_report(job_id, "shortlisted", 70, recruiter, db)
        assert export.body.startswith(b"%PDF")
        (OUT / "PlaceAI-top-20-shortlist.pdf").write_bytes(export.body)
        bundle.writestr("Recruiter/Approved-shortlist.pdf", export.body)
        csv_stream = io.StringIO()
        writer = csv.DictWriter(csv_stream, fieldnames=["rank", "candidate", "name", "email", "college", "cgpa", "graduation_year", "score", "outcome", "application_id"])
        writer.writeheader()
        for rank, row in enumerate(rows, 1):
            app_id = row["application_id"]
            identity = by_application[app_id]
            is_selected = app_id in selected
            user = db.get(User, identity["candidate"])
            report = students.download_screening_feedback(app_id, user, db)
            assert report.body.startswith(b"%PDF")
            directory = "Shortlisted" if is_selected else "Outside-shortlist"
            bundle.writestr(f"Student-reports/{directory}/{identity['candidate']}.pdf", report.body)
            writer.writerow(dict(rank=rank, **identity, score=row["score"], outcome=directory, application_id=app_id))
            if rank % 500 == 0:
                print(f"Verified generated reports: {rank}/{COUNT}", flush=True)
        (OUT / "PlaceAI-ranked-applicants.csv").write_text(csv_stream.getvalue(), encoding="utf-8-sig")
        bundle.writestr("Admin/Ranked-applicants.csv", csv_stream.getvalue())
        bundle.writestr("Company-posting.txt", f"{COMPANY}\n{ROLE}\n\n{DESCRIPTION}\n")
        bundle.writestr("Admin/Approved-scoring-rubric.json", json.dumps(RUBRIC.model_dump(), indent=2))
        actual_run = db.get(CandidateRankingRun, run_id)
        assert actual_run.scored_applicants == COUNT and actual_run.shortlist_approved_at
        probes = verify_logins(passwords, job_id, run_id, by_application, selected)
        summary = dict(posting=ROLE, applicants=len(rows), scored=actual_run.scored_applicants,
            shortlisted=len(selected), outside_shortlist=len(rows)-len(selected),
            rank_20=scores[19], rank_21=scores[20], candidates_at_cutoff=scores.count(scores[19]),
            score_distribution=dict(Counter(scores)), batches=batches, ranking_seconds=round(rank_seconds, 2),
            total_seconds=round(time.perf_counter()-began, 2), login_probes=probes,
            top_20=[{"rank": i, "score": row["score"], **by_application[row["application_id"]]} for i,row in enumerate(top,1)])
        (OUT / "PlaceAI-load-test-results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        bundle.writestr("Load-test-results.json", json.dumps(summary, indent=2))
        print(json.dumps({key: val for key, val in summary.items() if key != "top_20"}), flush=True)


def verify_logins(passwords, job, run, identities, selected):
    by_candidate = {v["candidate"]: k for k, v in identities.items()}
    checks = {}
    with TestClient(app) as client:
        def login(email, password):
            res = client.post("/auth/login-json", json={"email": email, "password": password})
            assert res.status_code == 200, (res.status_code, res.text[:300])
            return {"Authorization": f"Bearer {res.json()['access_token']}"}
        for candidate in ("applicant-0001", "applicant-0100"):
            h = login(f"{candidate}@example.com", passwords["student"])
            own_id = by_candidate[candidate]
            other_id = by_candidate["applicant-0100" if candidate.endswith("0001") else "applicant-0001"]
            own = client.get(f"/students/applications/{own_id}/screening-report.pdf", headers=h)
            other = client.get(f"/students/applications/{other_id}/screening-report.pdf", headers=h)
            assert own.status_code == 200 and other.status_code == 404
            assert client.get("/platform/screening/jobs", headers=h).status_code == 403
            checks[candidate] = {"own_pdf": 200, "other_pdf": 404, "admin": 403, "shortlisted": own_id in selected}
        h = login("placeai-load-recruiter@example.com", passwords["recruiter"])
        results = client.get(f"/jobs/{job}/screening", headers=h).json()
        assert {row["id"] for row in results["applicants"]} == selected
        assert client.get(f"/jobs/{job}/applicants/export.pdf?bucket=shortlisted", headers=h).status_code == 200
        assert client.get(f"/jobs/{job}/applicants/export.pdf?bucket=below", headers=h).status_code == 403
        assert client.get("/platform/screening/jobs", headers=h).status_code == 403
        checks["recruiter"] = {"visible_applicants": len(results["applicants"]), "shortlist_pdf": 200, "outside_shortlist_export": 403, "admin": 403}
        h = login("placeai-load-admin@example.com", passwords["admin"])
        summary = client.get(f"/platform/screening/jobs/{job}/runs/{run}", headers=h).json()
        assert summary["total_applicants"] == COUNT
        for app_id in (by_candidate["applicant-0001"], by_candidate["applicant-0100"]):
            response = client.get(f"/platform/screening/jobs/{job}/runs/{run}/reports/{app_id}.pdf", headers=h)
            assert response.status_code == 200 and response.content.startswith(b"%PDF")
        checks["admin"] = {"run_review_total": COUNT, "individual_pdfs_for_both_outcomes": 200}
    return checks


if __name__ == "__main__":
    main()
