"""Job adapter cannot promote unverified identity or omit bounded page evidence."""
from dataclasses import replace
from demo.backend.ocr.localocr import _from_job_doc
from engine_v2.tests.test_interview_confirmation import page,wd
from engine_v2.extractors.interview_confirmation import extract


def test_unverified_optional_birth_is_not_promoted_to_document_confidence():
    words=[wd(10,12,'면접확인서',30),wd(10,18,'성명 김가상',30),
           wd(10,24,'생년월일 1999-01-01',40),wd(10,30,'회사명 온잇합성',35),
           wd(10,36,'면접일 2026-11-01',40),wd(10,42,'발급일자 2026-11-22',40)]
    words[2]=replace(words[2],confidence=.1)
    pages=[page(words)]
    ex=extract(pages)
    assert ex.fields['생년월일'].confidence<.85
    result=_from_job_doc(ex,pages)
    assert result.confidence<.85
    assert result.fields['생년월일']=='1999-01-01'  # preserved as an observation


def test_bounded_job_page_marker_is_preserved():
    import json
    words=[wd(10,12,'면접확인서',30),wd(10,18,'성명 김가상',30),
           wd(10,24,'회사명 온잇합성',35),wd(10,30,'면접일 2026-11-01',40),
           wd(75,5,'1 / 2',12)]
    pages=[page(words)]
    result=_from_job_doc(extract(pages),pages)
    assert json.loads(result.fields['추가서류쪽표기자료'])['markers']==[[1,2]]
