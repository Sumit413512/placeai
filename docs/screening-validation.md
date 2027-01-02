# Screening validation across internship roles

Run this evaluation offline with approved, de-identified résumé excerpts. Use a different set of applications from the examples used to develop scoring rules. Preserve the original application order in the input so score ties use the same stable order for every tool.

1. Choose several distinct internship roles. Record the job description and have the hiring team agree on the job-related criteria and shortlist size before reviewing any output.
2. Prepare a JSON file with one entry per role. Each entry contains `role_id`, `description`, a `rubric` using the platform's existing fields, and `candidates`. Each candidate contains a pseudonymous `candidate_id`, extracted `lines` with `page`, `line`, and `quote`, and optionally `availability`. Remove names, contact details, profile links, addresses, identity markers, and any information irrelevant to the rubric before creating the file.
3. Generate a shuffled packet. The packet omits tool scores and candidate ordering. Give a separate copy of the judgment CSV to each reviewer. Each role needs at least two reviewers who independently grade every candidate without access to screening scores or each other's grades.
4. Use grades 0 for no relevant evidence, 1 for limited evidence, 2 for meeting the internship criteria, and 3 for strong evidence. Enter a consistent pseudonymous `reviewer_id` in each returned file. Combine the files under a single header.
5. When a comparator is available, run it on the same candidate material and role descriptions. Map its results into a CSV with `role_id,candidate_id,score`. Include every candidate exactly once and use a blank score for an abstention. Use the comparator only through an approved data-processing path for the material under review.

```sh
python -m scripts.benchmark_partnership_screening prepare roles.json output/review
python -m scripts.benchmark_partnership_screening evaluate roles.json judgments.csv
python -m scripts.benchmark_partnership_screening evaluate roles.json judgments.csv --comparator comparator.csv
```

The evaluator compares versions 2 and 3 against the panel's mean grades. A mean grade of at least 2 counts as relevant for precision and recall at the role's target size. Precision uses the requested size as the denominator, so a short list of eligible results carries a penalty. nDCG gives more credit to stronger candidates near the top. The output reports results per role, an equal-weight average across roles, reviewer agreement, and any tie that crosses the shortlist boundary. Review ties explicitly and investigate roles with low reviewer agreement before interpreting the averages.

This measures ranking agreement with a review panel on the evaluated applications. Interview and job outcomes require separate validation. Keep the original résumés, reviewer packet, candidate identifiers, and per-candidate judgments out of version control. The command emits aggregate scores and does not contact a service.
