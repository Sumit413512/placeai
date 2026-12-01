# Verified Opportunity Intelligence

PlaceAI external opportunities follow a gated pipeline:

1. **Source permission** — only active sources with recorded approval can ingest. Social sources accept a partner API or a human-submitted post; password bots and scraping are rejected.
2. **Automated verification** — freshness, status, fee language, unsafe/shortened links, company-domain mismatch, official-career evidence and source trust are scored.
3. **Platform review** — a PlaceAI platform administrator approves or rejects every non-blocked listing.
4. **Institution publishing** — a placement team selects an approved listing and may narrow degree, branch and study-year eligibility.
5. **Student matching** — students see only fresh, open, institution-published roles for which they are eligible. Match scores explain skill overlap and missing skills; they are never hiring decisions.

## Source policy

| Source | Permitted ingestion | Default state |
|---|---|---|
| Government vacancy portal | Approved feed, API, RSS or reviewed manual import | Pending permission review |
| Employer career site | Direct employer feed or reviewed manual import | Pending permission review |
| Job-board partner | Contracted partner API/feed | Disabled until approved |
| LinkedIn/social hiring post | Approved partner API or human submission | Automated collection blocked |
| Naukri/other commercial board | Contracted API/feed | Disabled until approved |

Credentials must be stored only in deployment secrets and must never be put in the database, source record, raw payload, logs or Git.

## Hard rejection rules

- registration, application, processing, training or security-deposit fee;
- UPI/payment/top-up request before interview or joining;
- source older than 30 days, expired, closed or without a posted date;
- URL containing credentials, non-HTTPS application link, or a known link shortener;
- social automation without explicit partner access;
- inactive or unapproved source.

High-risk or automatically rejected records cannot be manually approved. Correct evidence must be re-ingested first. A “PlaceAI reviewed” badge means that the available source and risk evidence were checked; it is not a guarantee of employment or future employer conduct.

## Platform source operations

Platform Admin now has a **Source registry & intake** workspace. The operational sequence is:

1. register the source in a pending, inactive state;
2. review permission and approve or block it;
3. activate only approved sources;
4. submit an individual human-reviewed listing or data from an already approved feed/API;
5. let the existing automated risk checks place the listing in the review queue;
6. approve only listings that pass the hard safety rules.

Blocking a source automatically pauses future intake. Pausing or blocking a source does not silently delete already reviewed evidence or institution publication records.

## API workflow

- `POST /opportunity-intelligence/admin/sources`
- `PATCH /opportunity-intelligence/admin/sources/{id}`
- `POST /opportunity-intelligence/admin/ingest`
- `GET /opportunity-intelligence/admin/queue`
- `PATCH /opportunity-intelligence/admin/{id}/review`
- `GET /opportunity-intelligence/institution/pool`
- `POST|DELETE /opportunity-intelligence/institution/{id}/publish`
- `GET /opportunity-intelligence/student`
- `POST /opportunity-intelligence/student/{id}/report`

All endpoints use existing PlaceAI role authentication and tenant boundaries. Audit events record source creation, source state changes, ingestion, review, publishing, unpublishing and student reports.
