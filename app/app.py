from __future__ import annotations

from contextlib import asynccontextmanager
import importlib
import logging
import os
from pathlib import Path
from threading import Event, Thread

from fastapi import APIRouter, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.exception_handlers import http_exception_handler
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from sqlalchemy import text
from sqlalchemy.exc import DataError, IntegrityError, SQLAlchemyError

from app.config import get_settings
from app.database import (
    Base,
    classify_database_exception,
    engine,
    engine_initialization_error_code,
    safe_database_target,
)
from app.email_delivery import transactional_email_configured
from app.public_surface import enhance_public_html, ORIGIN
from app.embedded_pages import (
    NOT_FOUND_HTML,
    ACCEPTABLE_USE_HTML,
    INDEX_HTML,
    MOCK_INTERVIEW_HTML,
    PRIVACY_HTML,
    TERMS_HTML,
)

logger = logging.getLogger("placeai")
settings = get_settings()
runtime_readiness_errors = settings.configuration_error_codes()
_router_import_failures: dict[str, str] = {}
if engine_initialization_error_code and engine_initialization_error_code not in runtime_readiness_errors:
    runtime_readiness_errors.append(engine_initialization_error_code)


def _release_sha() -> str | None:
    """Return a safe public Git commit identity from supported deployment runtimes.

    Commit SHAs are non-secret release metadata for this public repository. Keeping the
    value on /health lets production smoke checks distinguish a healthy old deployment
    from the exact revision that triggered the workflow.
    """
    for name in ("VERCEL_GIT_COMMIT_SHA", "RENDER_GIT_COMMIT", "GITHUB_SHA"):
        value = os.getenv(name, "").strip().lower()
        if 7 <= len(value) <= 64 and all(character in "0123456789abcdef" for character in value):
            return value
    return None


@asynccontextmanager
async def lifespan(_: FastAPI):
    worker_stop, worker_thread = Event(), None
    learning_thread = None
    study_recap_thread = None
    rolefit_retention_thread = None
    video_threads = []
    if runtime_readiness_errors:
        for code in runtime_readiness_errors:
            logger.error("PlaceAI runtime readiness blocked: %s", code)
    else:
        if settings.auto_create_schema:
            Base.metadata.create_all(bind=engine)
            from app.preview_student import seed_preview_student
            seed_preview_student(settings, engine)
        if not settings.uses_database_file_storage:
            settings.upload_dir.mkdir(parents=True, exist_ok=True)
    if settings.is_production and not transactional_email_configured(settings):
        logger.error(
            "PlaceAI transactional email is not configured: password recovery and operational alerts are unavailable"
        )
    if (not runtime_readiness_errors and settings.assessment_queue_enabled and settings.assessment_worker_in_process
            and os.getenv("RENDER") and not settings.running_on_vercel):
        from app.assessment_worker import run
        worker_thread = Thread(target=run, args=(worker_stop,), daemon=True, name="assessment-worker")
        worker_thread.start()
    if (not runtime_readiness_errors and settings.learning_worker_in_process
            and os.getenv("RENDER") and not settings.running_on_vercel):
        from app.learning_worker import run as run_learning
        learning_thread = Thread(target=run_learning, args=(worker_stop,), daemon=True, name="learning-worker")
        learning_thread.start()
        from app.learning_video_worker import MAX_ACTIVE_JOBS, run as run_video_learning
        for index in range(MAX_ACTIVE_JOBS):
            thread = Thread(target=run_video_learning, args=(worker_stop,), daemon=True,
                            name=f"video-learning-worker-{index + 1}")
            thread.start()
            video_threads.append(thread)
    if not runtime_readiness_errors and os.getenv("RENDER") and not settings.running_on_vercel:
        from app.study_targets import run_recaps
        study_recap_thread = Thread(target=run_recaps, args=(worker_stop,), daemon=True, name="study-recaps")
        study_recap_thread.start()
    if (not runtime_readiness_errors and os.getenv("RENDER") and not settings.running_on_vercel
            and os.getenv("PLACEAI_ROLEFIT_RETENTION_ENABLED") == "1"):
        from app.rolefit_retention import run as run_rolefit_retention
        rolefit_retention_thread = Thread(
            target=run_rolefit_retention, args=(worker_stop,), daemon=True, name="rolefit-retention",
        )
        rolefit_retention_thread.start()
    try:
        yield
    finally:
        worker_stop.set()
        if rolefit_retention_thread:
            rolefit_retention_thread.join(timeout=5)
        if study_recap_thread:
            study_recap_thread.join(timeout=5)
        if worker_thread:
            worker_thread.join(timeout=5)
        if learning_thread:
            learning_thread.join(timeout=5)
        for thread in video_threads:
            thread.join(timeout=5)


app = FastAPI(
    title=f"{settings.app_name} API",
    description="AI-assisted campus placement operating system for students, recruiters, and institution teams.",
    version="3.2.0",
    docs_url=None if settings.is_production else "/docs",
    openapi_url=None if settings.is_production else "/openapi.json",
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


_DIAGNOSTIC_PATHS = {
    "/",
    "/health",
    "/favicon.ico",
    "/privacy",
    "/terms",
    "/acceptable-use",
    "/ads.txt",
    "/robots.txt",
    "/sitemap.xml",
}


@app.middleware("http")
async def security_headers(request: Request, call_next):
    path = request.url.path
    account_entry = path in {"/", "/get-started", "/sign-in", "/register"}
    # CORS prevents reading a foreign response; it does not stop a plain HTML
    # form from reaching login and setting a victim's refresh cookie.
    foreign_auth_request = False
    if path.startswith("/auth/") and request.method not in {"GET", "HEAD", "OPTIONS"}:
        trusted_origins = {*settings.allowed_origins, str(request.base_url).rstrip("/")}
        if settings.is_production:
            # Render terminates TLS before the ASGI peer. The browser's own HTTPS
            # origin remains valid even when that internal hop is HTTP.
            trusted_origins.add(f"https://{request.url.netloc}")
        origin = request.headers.get("origin")
        foreign_auth_request = ((origin is not None and origin not in trusted_origins)
                                or (origin is None and request.headers.get("sec-fetch-site") == "cross-site"))
    reset_email_unavailable = (
        settings.is_production
        and request.method == "POST"
        and path == "/auth/forgot-password"
        and not transactional_email_configured(settings)
    )
    if foreign_auth_request:
        response = JSONResponse(status_code=403, content={
            "detail": "Authentication requests must come from an approved PlaceAI origin.",
            "code": "AUTH_ORIGIN_REJECTED",
        })
    elif reset_email_unavailable:
        response = JSONResponse(
            status_code=503,
            content={
                "detail": "Password reset email is temporarily unavailable. Please try again later or contact support.",
                "code": "PASSWORD_RESET_EMAIL_UNAVAILABLE",
            },
        )
    elif runtime_readiness_errors and path not in _DIAGNOSTIC_PATHS and not path.startswith("/static/"):
        response = JSONResponse(
            status_code=503,
            content={
                "detail": "PlaceAI backend is not ready for authenticated traffic.",
                "code": "SERVICE_CONFIGURATION_ERROR",
            },
        )
    else:
        response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if path == "/" and ({"reset_token", "verify_email_token"} & set(request.query_params)):
        response.headers["Referrer-Policy"] = "no-referrer"
    # Camera/microphone remain denied platform-wide. Only the dedicated secure
    # assessment document may request media/display capture and load the pinned
    # on-device proctor runtime/model resources.
    if path == "/mock-interview":
        response.headers["Permissions-Policy"] = (
            'camera=(self "https://tavus.daily.co"), microphone=(self "https://tavus.daily.co"), '
            "display-capture=(self), geolocation=()"
        )
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' https://cdn.jsdelivr.net https://c.daily.co; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "connect-src 'self' https://cdn.jsdelivr.net https://storage.googleapis.com https://*.daily.co wss://*.daily.co; "
            "worker-src 'self' blob:; "
            "media-src 'self' blob:; "
            "frame-src https://tavus.daily.co; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
    else:
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        adsense_scripts = " https://pagead2.googlesyndication.com https://partner.googleadservices.com https://tpc.googlesyndication.com"
        google_script = " https://accounts.google.com/gsi/client" if account_entry else ""
        google_style = " https://accounts.google.com/gsi/style" if account_entry else ""
        google_frame = " https://accounts.google.com/gsi/" if account_entry else ""
        google_connect = " https://accounts.google.com/gsi/" if account_entry else ""
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            f"script-src 'self'{adsense_scripts}{google_script}; "
            f"style-src 'self' 'unsafe-inline' https://fonts.googleapis.com{google_style}; "
            "font-src 'self' https://fonts.gstatic.com; "
            "img-src 'self' data: https:; "
            "media-src 'self' blob:; "
            f"frame-src https://googleads.g.doubleclick.net https://tpc.googlesyndication.com{google_frame}; "
            f"connect-src 'self' https://pagead2.googlesyndication.com https://googleads.g.doubleclick.net https://www.google.com{google_connect}; "
            "object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
        )
    if path == "/static/proctor-worker.js":
        # WebAssembly is confined to this same-origin worker; page JS eval stays blocked.
        response.headers["Content-Security-Policy"] = "default-src 'none'; script-src 'self' 'wasm-unsafe-eval'; connect-src 'self'"
    if path.startswith("/static/vendor/proctor-v1/"):
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups" if account_entry else "same-origin"
    if request.headers.get("authorization"):
        if "no-store" not in response.headers.get("Cache-Control", "").lower():
            response.headers["Cache-Control"] = "private, no-store"
        response.headers["Pragma"] = "no-cache"
    if path.startswith(("/learning-hub", "/coding-lab", "/builder-lab")):
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Robots-Tag"] = "noindex, nofollow"
    if path == "/health" or path.startswith("/auth/") or path in {
        "/", "/get-started", "/sign-in", "/register", "/mock-interview", "/privacy", "/terms", "/acceptable-use"
    }:
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
    if settings.is_production:
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    return response


@app.exception_handler(DataError)
async def database_data_error_handler(request: Request, exc: DataError):
    logger.warning("Database rejected invalid input on %s", request.url.path)
    return JSONResponse(
        status_code=422,
        content={"detail": "One or more input values are invalid or too large.", "code": "INVALID_INPUT"},
    )


@app.exception_handler(IntegrityError)
async def database_integrity_error_handler(request: Request, exc: IntegrityError):
    logger.warning("Database integrity conflict on %s", request.url.path)
    return JSONResponse(
        status_code=409,
        content={"detail": "The requested change conflicts with existing data.", "code": "DATA_CONFLICT"},
    )


@app.exception_handler(SQLAlchemyError)
async def database_exception_handler(request: Request, exc: SQLAlchemyError):
    logger.exception("Database operation failed on %s", request.url.path)
    if settings.is_production:
        return JSONResponse(
            status_code=503,
            content={"detail": "Database temporarily unavailable", "code": "DATABASE_UNAVAILABLE"},
        )
    raise exc


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled PlaceAI request failure on %s", request.url.path)
    if settings.is_production:
        return JSONResponse(status_code=500, content={"detail": "Unexpected server error"})
    raise exc


def _import_router(name: str):
    """Import one router without allowing an import-time failure to kill Vercel."""
    try:
        return importlib.import_module(f"app.routers.{name}")
    except Exception as exc:
        code = f"ROUTER_IMPORT_{name.upper()}_FAILED"
        _router_import_failures[name] = f"{type(exc).__name__}: {exc}"
        logger.exception("PlaceAI router bootstrap failed: %s", name)
        if code not in runtime_readiness_errors:
            runtime_readiness_errors.append(code)
        return None


def _route_is_excluded(route, exclusions: set[tuple[str, str]]) -> bool:
    path = getattr(route, "path", "")
    methods = getattr(route, "methods", set()) or set()
    return any((path, method) in exclusions for method in methods)


def _include_router(module, exclusions: set[tuple[str, str]] | None = None) -> None:
    """Include a router without mutating its canonical module-level route registry."""
    if module is None or getattr(module, "router", None) is None:
        return
    if not exclusions:
        app.include_router(module.router)
        return
    filtered = APIRouter()
    filtered.routes.extend(
        route for route in module.router.routes if not _route_is_excluded(route, exclusions)
    )
    app.include_router(filtered)


auth = _import_router("auth")
account_security = _import_router("account_security")
account_security_secure = _import_router("account_security_secure")
access = _import_router("access")
students = _import_router("students")
recruiters = _import_router("recruiters")
jobs = _import_router("jobs")
jobs_secure = _import_router("jobs_secure")
interview_compat = _import_router("interview_compat")
ai = _import_router("ai")
ai_experience = _import_router("ai_experience")
mock_interview = _import_router("mock_interview")
mock_interview_v2 = _import_router("mock_interview_v2")
live_interview = _import_router("live_interview")
hr_recording = _import_router("hr_recording")
answer_recordings = _import_router("answer_recordings")
institutions = _import_router("institutions")
institution_secure = _import_router("institution_secure")
institution_access = _import_router("institution_access")
platform = _import_router("platform")
enterprise = _import_router("enterprise")
enterprise_secure = _import_router("enterprise_secure")
student_workspace_v2 = _import_router("student_workspace_v2")
telemetry = _import_router("telemetry")
billing = _import_router("billing")
career_roadmap = _import_router("career_roadmap")
learning_hub = _import_router("learning_hub")
study_tracker = _import_router("study_tracker")
coding_lab = _import_router("coding_lab")
builder_lab = _import_router("builder_lab")
rolefit = _import_router("rolefit")
learning_video = _import_router("learning_video")
array_readiness = _import_router("array_readiness")
institution_readiness = _import_router("institution_readiness")
product_intelligence = _import_router("product_intelligence")
opportunity_intelligence = _import_router("opportunity_intelligence")

ACCOUNT_SECURITY_REPLACEMENTS = {
    ("/auth/change-password", "POST"),
}
JOB_REPLACEMENTS = {
    ("/jobs", "GET"),
    ("/jobs/{job_id}", "GET"),
}
AI_REPLACEMENTS = {
    ("/ai/parse-resume", "POST"),
    ("/ai/generate-summary", "POST"),
}
MOCK_INTERVIEW_REPLACEMENTS = {
    ("/mock-interview/start", "POST"),
    ("/mock-interview/evaluate", "POST"),
}
INSTITUTION_REPLACEMENTS = {
    ("/institutions/dashboard", "GET"),
    ("/institutions/jobs/{job_id}/approval", "PATCH"),
    ("/institutions/drives", "POST"),
    ("/institutions/drives/{drive_id}", "PUT"),
    ("/institutions/applications", "GET"),
}
ENTERPRISE_REPLACEMENTS = {
    ("/enterprise/drives", "GET"),
    ("/enterprise/drives/{drive_id}/pipeline", "GET"),
    ("/enterprise/drives/{drive_id}/eligibility", "GET"),
    ("/enterprise/communications", "GET"),
    ("/enterprise/attendance/sessions", "GET"),
    ("/enterprise/attendance/check-in", "POST"),
    ("/enterprise/search", "GET"),
    ("/enterprise/calendar", "GET"),
    ("/enterprise/announcements", "GET"),
    ("/enterprise/custom-fields", "GET"),
}
ENTERPRISE_SECURE_EXCLUSIONS = {
    ("/enterprise/announcements", "GET"),
    ("/enterprise/calendar", "GET"),
}

_include_router(auth)
_include_router(account_security, ACCOUNT_SECURITY_REPLACEMENTS)
_include_router(account_security_secure)
from app.auth_protection import router as auth_protection_router
app.include_router(auth_protection_router)
_include_router(access)
_include_router(students)
_include_router(recruiters)
_include_router(jobs, JOB_REPLACEMENTS)
_include_router(jobs_secure)
_include_router(interview_compat)
_include_router(ai, AI_REPLACEMENTS)
_include_router(ai_experience)
_include_router(mock_interview, MOCK_INTERVIEW_REPLACEMENTS)
_include_router(mock_interview_v2)
_include_router(live_interview)
_include_router(hr_recording)
_include_router(answer_recordings)
_include_router(institutions, INSTITUTION_REPLACEMENTS)
_include_router(institution_secure)
_include_router(institution_access)
_include_router(platform)
_include_router(enterprise, ENTERPRISE_REPLACEMENTS)
_include_router(enterprise_secure, ENTERPRISE_SECURE_EXCLUSIONS)
_include_router(student_workspace_v2)
_include_router(telemetry)
_include_router(billing)
_include_router(career_roadmap)
_include_router(learning_video)
_include_router(array_readiness)
_include_router(institution_readiness)
_include_router(learning_hub)
_include_router(study_tracker)
_include_router(coding_lab)
_include_router(builder_lab)
_include_router(rolefit)
_include_router(product_intelligence)
_include_router(opportunity_intelligence)

STATIC_DIR = Path(__file__).resolve().parent / "static"
TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


def _public_base(request: Request) -> str:
    if settings.is_production and settings.base_url:
        return ORIGIN
    return str(request.base_url).rstrip("/")


def _template_html(name: str, fallback: str) -> str:
    """Read the editable template, with an imported fallback for serverless bundles."""
    try:
        return enhance_public_html((TEMPLATE_DIR / name).read_text(encoding="utf-8"), name)
    except OSError as exc:
        logger.warning("Using embedded PlaceAI page for %s: %s", name, type(exc).__name__)
        return enhance_public_html(fallback, name)


@app.exception_handler(StarletteHTTPException)
async def public_http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404 and request.method in {"GET", "HEAD"} and "text/html" in request.headers.get("accept", ""):
        page = _template_html("404.html", NOT_FOUND_HTML)
        return HTMLResponse(page, status_code=404, headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"})
    return await http_exception_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def safe_validation_error(request: Request, exc: RequestValidationError):
    # Pydantic's default errors echo submitted input, including passwords and codes.
    return JSONResponse(status_code=422, content={"detail": [
        {"loc": list(error["loc"]), "msg": str(error["msg"]), "type": error["type"]}
        for error in exc.errors()
    ]})


@app.get("/sign-in", include_in_schema=False)
@app.get("/register", include_in_schema=False)
@app.get("/get-started", include_in_schema=False)
@app.get("/", include_in_schema=False)
def root(request: Request):
    """Serve the production workspace shell with the role-aware access layer."""
    html = _template_html("index.html", INDEX_HTML)
    if request.url.path != "/":
        # Keep AdSense ownership metadata available while preventing the ad
        # runtime from loading on sign-in/register/account-entry screens.
        html = html.replace(
            '<script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-3766744090640137" crossorigin="anonymous"></script>',
            "",
        )
    assets = (
        '<link rel="stylesheet" href="/static/api-errors.css">\n'
        '<link rel="stylesheet" href="/static/access-portal.css?v=20261202-sidebar-art">\n'
        '<link rel="stylesheet" href="/static/ui-fixes.css">\n'
        '<link rel="stylesheet" href="/static/account-security.css?v=20261202-authenticator-button">\n'
        '<link rel="stylesheet" href="/static/workspace-experience.css?v=20261127-role-prep1">\n'
        '<script src="/static/workspace-runtime.js?v=20261124-workspace-guide1" defer></script>\n'
        '<script src="/static/api-errors.js" defer></script>\n'
        '<script src="/static/auth-protection.js?v=20261202-authenticator-button" defer></script>\n'
        '<script src="/static/access-portal.js?v=20261202-login-art" defer></script>\n'
        '<script src="/static/ui-state-fixes.js?v=20261202-account-routing" defer></script>\n'
        '<script src="/static/account-security.js" defer></script>\n'
        '<script src="/static/provisioning-password-fix.js" defer></script>\n'
        '<script src="/static/release-ux-fixes.js" defer></script>\n'
        '<script src="/static/integration-readiness.js" defer></script>\n'
        '<script src="/static/ai-readiness.js" defer></script>\n'
        '<script src="/static/workspace-experience.js?v=20261123-student-guidance1" defer></script>\n'
        '<script src="/static/career-roadmap.js?v=20261123-student-guidance1" defer></script>\n'
        '<script src="/static/legal-links.js?v=20261202-account-routing" defer></script>\n'
    )
    if "/static/access-portal.js" not in html:
        html = html.replace("</head>", f"{assets}</head>", 1)
    if "/static/privacy-preferences.js" not in html:
        html = html.replace("</head>", '<link rel="stylesheet" href="/static/privacy-preferences.css?v=20261202-blue-surfaces"><script src="/static/privacy-preferences.js" defer></script></head>', 1)
    headers = {"X-Robots-Tag": "noindex, follow"} if request.url.path != "/" else None
    return HTMLResponse(html, headers=headers)


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    icon = (STATIC_DIR / "favicon.ico").read_bytes()
    return Response(
        content=icon,
        media_type="image/x-icon",
        headers={"Cache-Control": "public, max-age=86400"},
    )


@app.get("/mock-interview", include_in_schema=False)
def mock_interview_page() -> HTMLResponse:
    return HTMLResponse(_template_html("mock-interview.html", MOCK_INTERVIEW_HTML))


@app.api_route("/privacy", methods=["GET", "HEAD"], include_in_schema=False)
def privacy_page() -> HTMLResponse:
    return HTMLResponse(_template_html("privacy.html", PRIVACY_HTML))


@app.api_route("/terms", methods=["GET", "HEAD"], include_in_schema=False)
def terms_page() -> HTMLResponse:
    return HTMLResponse(_template_html("terms.html", TERMS_HTML))


@app.api_route("/acceptable-use", methods=["GET", "HEAD"], include_in_schema=False)
def acceptable_use_page() -> HTMLResponse:
    return HTMLResponse(_template_html("acceptable-use.html", ACCEPTABLE_USE_HTML))


@app.api_route("/ads.txt", methods=["GET", "HEAD"], include_in_schema=False)
def ads_txt() -> Response:
    return Response(content="google.com, pub-3766744090640137, DIRECT, f08c47fec0942fa0\n", media_type="text/plain", headers={"Cache-Control": "public, max-age=300"})


@app.get("/robots.txt", include_in_schema=False)
def robots(request: Request) -> Response:
    private_paths = ("/auth/", "/students/", "/recruiters/", "/institutions/", "/platform/", "/enterprise/", "/billing/", "/telemetry/", "/sign-in", "/register", "/get-started", "/mock-interview", "/learning-hub", "/coding-lab", "/builder-lab")
    body = "User-agent: *\nAllow: /\n" + "".join(f"Disallow: {path}\n" for path in private_paths)
    body += f"Sitemap: {_public_base(request)}/sitemap.xml\n"
    return Response(content=body, media_type="text/plain")


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap(request: Request) -> Response:
    base = _public_base(request)
    urls = ["/", "/privacy", "/terms", "/acceptable-use"]
    urls += ["/static/" + name for name in ("about.html", "contact.html", "help.html", "pricing.html", "service-delivery.html", "refund-cancellation.html", "resources.html", "campus-placement-readiness-guide.html", "ats-resume-evidence-guide.html", "mock-interview-practice-guide.html", "campus-hiring-shortlisting-guide.html")]
    body = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    body += "\n".join(f"  <url><loc>{base}{path}</loc></url>" for path in urls)
    body += "\n</urlset>\n"
    return Response(content=body, media_type="application/xml")


@app.get("/health", tags=["System"])
def health_check():
    service_name = settings.app_name or "PlaceAI"
    release_sha = _release_sha()
    if runtime_readiness_errors:
        content = {
            "status": "degraded",
            "service": service_name,
            "version": "3.2.0",
            "database": "not_checked",
            "configuration": "invalid",
            "configuration_errors": runtime_readiness_errors,
        }
        if release_sha:
            content["release_sha"] = release_sha
        return JSONResponse(status_code=503, content=content)

    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        database = "ok"
        database_error = None
    except Exception as exc:
        logger.exception("PlaceAI health database probe failed")
        database = "degraded"
        database_error = classify_database_exception(exc)

    payload = {
        "status": "healthy" if database == "ok" else "degraded",
        "service": service_name,
        "version": "3.2.0",
        "database": database,
        "configuration": "ok",
        "transactional_email": "ok" if transactional_email_configured(settings) else "not_configured",
        "assessment_queue": "enabled" if settings.assessment_queue_enabled else "disabled",
        "assessment_worker": (
            "in_process" if settings.assessment_queue_enabled and settings.assessment_worker_in_process
            and os.getenv("RENDER") and not settings.running_on_vercel
            else "external_or_not_applicable" if settings.assessment_queue_enabled
            else "disabled"
        ),
    }
    if release_sha:
        payload["release_sha"] = release_sha
    if not settings.is_production:
        payload["database_target"] = safe_database_target(settings.database_url)
        from app.preview_student import preview_student_ready
        demo_ready = preview_student_ready(settings, engine)
        if demo_ready is not None:
            payload["preview_student_ready"] = demo_ready
    if database_error:
        payload["database_error"] = database_error
    if database != "ok":
        return JSONResponse(status_code=503, content=payload)
    return payload
