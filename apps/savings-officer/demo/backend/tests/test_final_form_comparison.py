"""Synthetic draft comparisons, with no real documents or external services."""
import json

import pytest
from fastapi import HTTPException

from demo.backend import models
from demo.backend.api.applications import PatchRequest, patch
from demo.backend.api.review import final_check, _run_review
from demo.backend.rules.doc_types import DocType
from demo.backend.tests.test_eligibility_blockers import ready
from demo.backend.tests.test_income_review import isolated_db, make_application
from demo.backend.tests.test_portal_uploads import client
from demo.backend.tests.security_support import claim_synthetic_application
from demo.backend.tests.test_review_status_priority import alter_document


def draft(size=2):
    app = make_application(size=size, premium=0)
    app.form1_json = {**app.form1_json, "householdSize": "1인", "householdSizeCount": "",
                      "transferIn": {"y": "2021", "m": "2", "d": "3"},
                      "employedAt": {"y": "2022", "m": "4", "d": "5"}}
    with models.get_session() as s:
        s.add(app)
        s.commit()
        s.refresh(app)
    return app


def suggestions(app):
    return {item["field"]: item for item in final_check(app.id)["form_differences"]}


def test_draft_optional_comparison(isolated_db):
    app = draft()
    initial = final_check(app.id)
    choices = suggestions(app)
    assert set(choices) == {"householdSize", "transferIn", "employedAt"}
    assert all(set(item) == {"field", "current", "proposed", "version"} for item in choices.values())
    assert choices["householdSize"]["current"] == "1"
    assert choices["householdSize"]["proposed"] == "2"
    assert choices["employedAt"]["current"] == "2022-04-05"
    assert choices["transferIn"]["proposed"] == "2020-01-01"
    saved = patch(app.id, PatchRequest(form_correction=choices["householdSize"]))["form1_json"]
    assert saved == {**app.form1_json, "householdSize": "2인"}
    assert set(suggestions(app)) == {"transferIn", "employedAt"}
    for field in ("transferIn", "employedAt"):
        saved = patch(app.id, PatchRequest(form_correction=choices[field]))["form1_json"]
        assert saved[field] == {"y": "2020", "m": "1", "d": "1"}
    assert not suggestions(app)
    assert final_check(app.id)["blockers"] == initial["blockers"]
    with models.get_session() as s:
        saved_app = s.get(models.Application, app.id)
        codes = {r["code"] for r in _run_review(saved_app).review_payload_json["reasons"]}
    assert not codes.intersection({"APPLICATION_HOUSEHOLD_SIZE_DIFFERS", "APPLICATION_TRANSFER_IN_DIFFERS"})


def test_large_household_and_stale_document(isolated_db):
    app = draft(11)
    choice = suggestions(app)["householdSize"]
    alter_document(app, DocType.NHIS_QUALIFICATION, lambda d: setattr(d, "file_path", "FAKE-new.pdf"))
    for invalid in (choice, {**choice, "proposed": "3"}, {**choice, "field": "name"}):
        with pytest.raises(HTTPException) as error:
            patch(app.id, PatchRequest(form_correction=invalid))
        assert error.value.status_code == 409
    current = suggestions(app)["householdSize"]
    saved = patch(app.id, PatchRequest(form_correction=current))["form1_json"]
    assert saved["householdSize"] == "10인 이상" and saved["householdSizeCount"] == "11"
    with pytest.raises(HTTPException):
        patch(app.id, PatchRequest(form_correction=current))


def test_uncertain_or_ambiguous_documents_are_silent(isolated_db):
    app = draft()
    def two_dates(doc):
        fields = dict(doc.ocr_json["fields"])
        rows = json.loads(fields["가입내역"])
        rows[0]["자격취득일"] = "2019-12-31"
        doc.ocr_json = {**doc.ocr_json, "fields": {**fields, "가입내역": json.dumps(rows)}}
    alter_document(app, DocType.INSURANCE_4, two_dates)
    alter_document(app, DocType.NHIS_QUALIFICATION, lambda d: setattr(d, "stage1_status", "NEEDS_REVIEW"))
    alter_document(app, DocType.RESIDENT_ABSTRACT, lambda d: setattr(
        d, "ocr_json", {**d.ocr_json, "fallback_reason": "PDF_TEXT_UNVERIFIED:PROVENANCE_MISSING"}))
    assert not suggestions(app)


@pytest.mark.parametrize("status", [models.STATUS_SUBMITTED, models.STATUS_CANCELLED])
def test_no_post_submission_corrections(isolated_db, status):
    app = draft()
    choice = suggestions(app)["transferIn"]
    with models.get_session() as s:
        app.status = status
        s.add(app)
        s.commit()
        s.refresh(app)
    assert not suggestions(app)
    with pytest.raises(HTTPException):
        patch(app.id, PatchRequest(form_correction=choice))


def test_owner_can_keep_values_and_submit_or_correct_only_one_field(client):
    app = ready(draft())
    claim_synthetic_application(client, app.id)
    url = f"/api/applications/{app.id}"
    check = client.get(url + "/final-check").json()
    assert check["can_submit"]
    choice = next(x for x in check["form_differences"] if x["field"] == "householdSize")
    assert client.patch(url, json={"form_correction": {**choice, "proposed": "4"}}).status_code == 409
    assert client.patch(url, json={"form_correction": choice, "form1": {}}).status_code == 400
    assert client.patch(url, json={"form_correction": choice}).status_code == 200
    assert client.get(url + "/final-check").json()["can_submit"]
    assert client.post(url + "/submit").status_code == 200
    assert client.get(url + "/final-check").json()["form_differences"] == []
    assert client.patch(url, json={"form_correction": choice}).status_code == 409


def test_confirmed_dependent_shows_count_without_member_data(isolated_db):
    app = draft()
    def dependent(doc):
        fields = {**doc.ocr_json["fields"], "성명": "가상가입", "생년월일": "1970-01-01"}
        if doc.doc_type == DocType.NHIS_QUALIFICATION:
            fields["가구원목록"] = json.dumps([{"성명": "가상가입", "생년월일": "1970-01-01"},
                                             {"성명": "가상신청", "생년월일": "1999-01-01"}])
        doc.ocr_json = {**doc.ocr_json, "fields": fields}
    alter_document(app, DocType.NHIS_QUALIFICATION, dependent)
    assert "householdSize" not in suggestions(app)
    alter_document(app, DocType.NHIS_PAYMENT, dependent)
    assert suggestions(app)["householdSize"]["proposed"] == "2"
    assert "가상가입" not in json.dumps(suggestions(app), ensure_ascii=False)
