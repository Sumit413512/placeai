# Partnership screening

## Operating model

| Step | Owner | Outcome |
| --- | --- | --- |
| Define the role | Company | Verified job listing with responsibilities, required skills and any job-relevant eligibility rules |
| Confirm criteria | PlaceAI admin | Versioned rubric, approved terms and aliases, and a target shortlist size |
| Run screening | PlaceAI admin | Background screening of the application cohort with a private evidence report for each application |
| Review the draft | PlaceAI admin | Review ties, incomplete evidence and exceptions before recording individual outcomes |
| Release the shortlist | PlaceAI admin | A private shortlist of explicitly approved candidates becomes available to the verified company |
| Share development feedback | PlaceAI admin | After shortlist approval, each eligible applicant can download their own report. PlaceAI admins can queue private sign-in links for verified addresses. |

The company interviews the shortlist and makes the final hiring decision. A shortlist notice says the student has been shortlisted for the next stage. Use a selection notice when the company confirms a final selection. Student report delivery uses the verified account address and a sign-in link to the downloadable PDF. A company contact export contains the approved candidate names, email addresses, phone numbers and college names under the company’s access controls. Training enrollment remains voluntary and has no effect on the score or outcome.

## Scoring in the current implementation

| Evidence category | Starting weight | Examples of criteria |
| --- | ---: | --- |
| Required skills | 30% | SQL, test design, technical writing |
| Relevant projects | 30% | Data pipeline, REST API, accessibility audit |
| Relevant experience | 20% | Data validation, debugging, stakeholder reporting |
| Relevant achievements | 10% | A role-related competition or measurable result |
| Tools and technologies | 10% | Airflow, PostgreSQL, Git |

Skills and project criteria are required. Optional categories can be omitted when the job does not call for them. Weights are normalized over the enabled categories. Every criterion receives full credit for an affirmative applied evidence line, half credit for a mention, or zero when no support is found. An unreadable resume or one with no recognized evidence sections goes to manual review without a score. Examples are claims in submitted resumes and need human verification.

The draft uses local PDF text extraction, approved phrases and aliases, a fixed application cohort and persistent batch progress. It records resume page and line references. Candidate names, contacts, college information and raw resume text are absent from scores and draft reports. Positive scores at the review boundary are grouped together. No decision is published by a screening run. A separate approval records the final shortlist, the approving admin and the source run. The role can have one approved shortlist. Students who were not chosen at this stage retain their existing application status. Shortlisted students see their status in PlaceAI, and the verified recruiter can download contact details for the approved candidates.

## Model evaluation and release

1. Establish the reference set with independent double review using the same rubric. Include multilingual and nonstandard resumes, internships, projects, conflicting evidence and examples around the shortlist cutoff. Resolve disagreements and document the reason.
2. Evaluate local deterministic scoring as the baseline. Evaluate a private open-weight model as a proposed aid for mapping differently worded resume evidence to rubric criteria. Restrict model outputs to criterion IDs and source locations, verify every match on the server, and keep arithmetic in the scoring service. Review uncertain cases with a human.
3. Compare top-K recall, agreement with reviewer labels, unsupported evidence rate, manual-review rate, score stability under identity swaps, cost and end-to-end time per run. Measure parsed PDF workloads at 1,000 and 10,000 applications. Establish thresholds from the partner pilot before enabling any model on real resumes.
4. Require a separate audited publication action. Store approved decisions, reasons and the published report version. Test cross-company and cross-student access, withdrawals, duplicate sends, partial delivery failures, and re-opening a final decision. Keep contact exports private and verify access and retention controls.

## Reference material

- Society for Industrial and Organizational Psychology, recommendations on job relevance, reliability and validation for assessments used in employee selection. https://www.siop.org/wp-content/uploads/2024/12/Considerations-and-Recommendations-for-the-Validation-and-Use-of-AI-Based-Assessments-for-Employee-Selection-January-2023.pdf
- NIST, AI Risk Management Framework. https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf
- Ashby, criteria-based application review. https://docs.ashbyhq.com/ai-assisted-application-review
- Eightfold, criterion explanations and evidence sources. https://docs.eightfold.ai/talent-intelligence-platform/match-score-explanation
- Wilson and Caliskan, testing demographic bias in language-model resume retrieval. https://arxiv.org/abs/2407.20371
- Government of India, Digital Personal Data Protection Rules, 2025. https://www.meity.gov.in/static/uploads/2025/11/53450e6e5dc0bfa85ebd78686cadad39.pdf
- OpenAI API, endpoint data controls, including retention for Batch. https://developers.openai.com/api/docs/guides/your-data
- vLLM, structured output for private model evaluation. https://docs.vllm.ai/en/latest/features/structured_outputs/

Student reports include criterion-level scores and suggestions to strengthen evidence. Approved optional training appears in the PDF and email for students outside the shortlist. The dispatch worker only stores recipient and run references and rechecks eligibility at delivery.

## Evidence matching v2

New runs can use reviewed equivalents for unit testing, REST interfaces, relational schema design, code review and timed software competitions. Equivalent matches are category-scoped and retain the original page and line. General terms, future plans and denied experience do not count as applied evidence. Tutorials and bare mentions cannot earn full credit. There are no external model calls.

Set `ENABLE_SCREENING_EVIDENCE_V2=true` on a screening API deployment only after all processing workers support v2. The evidence version is pinned on run creation. Existing runs without a pinned version continue on v1, and changing the flag affects future runs only. Turning the flag off stops new v2 runs while already-pinned runs still complete with their original scorer.

The 2,000-PDF regression replay retained 20/20 intended results with their original wording. With equivalent wording substituted on the 20 reference resumes, recovery moved from 0/20 to 20/20. This diagnostic reuses the benchmark cohort and is not an independent hiring-accuracy evaluation.
