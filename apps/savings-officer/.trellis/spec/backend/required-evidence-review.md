# Required evidence and diagnostic warnings (2026-11-30)

The former fresh28 youth missing-interview-date PDF produced interview_date_found=false, .9 confidence and a review warning but stored PASS: the active requirement had no required fields. Preserve its original failed evaluation; it is now regression data.

Youth interview evidence requires observed name, company and a full valid interview day. Missing, invalid, unreadable or competing interview dates request NEEDS_REVIEW, never invented dates or automatic administrative FAIL. Repeated equal dates are consistent. Issue/confirmation/birth dates cannot fill interview day. Exam mandatory-date absence retains its existing policy; ambiguous dates are unconfirmed and request review. Warning prose is diagnostic; do not turn every warning/failed optional check into review.

The shared job adapter propagates confidence of any emitted identity evidence and its source words (including an unlocated RRN fallback), even when outside its mandatory-field tuple. Preserve raw fields for original inspection; uncertain values cannot establish downstream facts/confirmed identity failures. Bounded top-right page folios are evidence; arbitrary body fractions are not.

Unsupported actual evidence remains original review: youth photo copy, savings farm/fishery certificate and labor contract. These are app-specific reader coverage sets, not a merged program policy or a new rejection rule.

Engine required_evidence_review carries a review request separately from OCR confidence. Upload and database reuse must both apply required evidence/coverage predicates, including historical cached PASS without rewriting snapshots. Never erase independent certain FAIL by lowering its confidence. Existing receipt manual route, resident hold, file quality, FixtureOcr isolation, common parity, access/CAS/file recovery are unchanged. Tests: test_interview_required_evidence, test_interview_api_consistency (youth); test_job_evidence_trust and test_manual_evidence_review (both); required CI lists include them.
