"""Owner-only, optional corrections for the online savings draft."""
from datetime import date

from ..document_version import document_version
from ..forms.values import today
from ..models import STATUS_DRAFT, Application, Document
from ..rules.criteria import for_application, read_criteria
from ..rules.doc_types import DocType
from ..rules.facts import build_facts, parse_ymd
from ..rules.identity import compare, identity_of, nhis_subscriber_assessment
from ..rules.ocr_trust import unverified_document
from ..rules.programs import DOUBLE_SAVINGS, get_program
from ..rules.work_continuity import assess_work
from .common import checklist_for, document_fact


def form_differences(app: Application, documents: list[Document]) -> list[dict[str, str]]:
    """Only disclose conflicting scalar values, never raw OCR, people or review flags."""
    context = app.doc_context_json or {}
    identity = identity_of(app.identity_json)
    if (app.program_code != DOUBLE_SAVINGS or app.status != STATUS_DRAFT or not identity
            or (context.get("paper_forms") or {}).get("서식1")):
        return []
    form = app.form1_json or {}
    slots = {req.slot_key: req.doc_type for req in checklist_for(app)}
    differences = []
    for kind in (DocType.NHIS_QUALIFICATION, DocType.RESIDENT_ABSTRACT, DocType.INSURANCE_4):
        matches = [d for d in documents if slots.get(d.slot_key) == kind]
        if len(matches) != 1:
            continue
        doc = matches[0]
        if doc.stage1_status != "PASS" or doc.doc_type != kind or doc.expected_doc_type != kind:
            continue
        row = document_fact(doc)
        fields = row["fields"]
        if (unverified_document(row) or not isinstance(fields, dict) or fields.get("판독검증실패")
                or not isinstance(fields.get("성명"), str) or not isinstance(fields.get("생년월일"), str)):
            continue
        if compare(identity, fields) != (["성명", "생년월일"], []):
            if kind != DocType.NHIS_QUALIFICATION:
                continue
            # A confirmed dependent may be named in the member list, not the header.
            payments = [document_fact(d) for d in documents if slots.get(d.slot_key) == DocType.NHIS_PAYMENT
                        and d.doc_type == d.expected_doc_type == DocType.NHIS_PAYMENT and d.stage1_status == "PASS"]
            if len(payments) != 1 or unverified_document(payments[0]):
                continue
            assessment = nhis_subscriber_assessment(identity, kind, fields,
                [(kind, fields), (DocType.NHIS_PAYMENT, payments[0]["fields"])])
            if not assessment or assessment[0] != "NHIS_DEPENDENT_INSURED_PERSON":
                continue
        if kind == DocType.NHIS_QUALIFICATION:
            mismatch = build_facts(form, [row]).household_size_form_mismatch
            if not mismatch or not all(1 <= n <= 99 for n in mismatch):
                continue
            field = "householdSize"
            current, proposed = map(str, mismatch)
        else:
            if kind == DocType.RESIDENT_ABSTRACT:
                facts = build_facts(form, [row])
                if not facts.transfer_in_form_mismatch or fields.get("주소이력건수") == "1":
                    continue
                field = "transferIn"
                target = facts.transfer_in_date
            else:
                # This date is evidence of insurance enrollment, not necessarily hiring.
                criteria = read_criteria(for_application(app))
                work = assess_work(get_program(app.program_code), date.fromisoformat(criteria["announcement_date"]),
                                   context.get("work_category"), [row], identity)
                dates = {day for item in work.evidence for day in item.get("acquired_dates", [])}
                if len(dates) != 1 or context.get("workplace_count", 1) != 1:
                    continue
                field = "employedAt"
                target = parse_ymd(next(iter(dates)))
            entered = parse_ymd(form.get(field))
            if not entered or not target or entered == target or not identity.birth <= target <= today():
                continue
            current, proposed = entered.isoformat(), target.isoformat()
        differences.append({"field": field, "current": current, "proposed": proposed,
                            "version": document_version(doc)})
    return differences
