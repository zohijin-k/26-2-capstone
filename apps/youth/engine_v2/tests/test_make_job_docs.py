"""합성기 ↔ 판독기 왕복 시험. 글자층 PDF는 OCR 없이 읽히므로 정답과 그대로 맞아야 한다 (가상 값만)."""
from ..engine import EXTRACTORS, _load_pages
from ..schemas.models import DocType, DocumentInput
from ..tools import make_job_docs
from ..tools.extract_check import JOB_DOCS, _differs, _expected
import pytest


def _synthetic_template(name: str) -> bool:
    """2026-11-30 통합 저장소: 원본 기관 서식(R6, 권리 미확정)은 넣지 않고 합성 대체본(scripts/make_synthetic_assets.py)만 둔다.
    원본 서식의 인쇄 내용(글자·칸 잉크)을 전제로 하는 시험은 합성 대체본이면 건너뛴다 — 기관이 원본을 제공해 같은 경로에 두면 다시 돈다."""
    from pathlib import Path
    import pymupdf
    path = Path(__file__).resolve().parents[2] / "demo" / "fixtures" / "templates" / name
    with pymupdf.open(path) as document:
        return "합성 서식" in (document.metadata.get("subject") or "")


def test_engine_registers_package_extractors():
    for doc_type in (DocType.RECEIPT, DocType.EXAM_ADMISSION, DocType.EXAM_SCORE, DocType.INTERVIEW_CONFIRM):
        assert doc_type in EXTRACTORS


@pytest.mark.skipif(_synthetic_template("job_interview_confirmation.pdf"),
                    reason="면접확인서 합성기가 원본 서식의 인쇄 글자를 찾아 값을 채운다 — 원본 기관 서식(R6) 필요")
def test_generated_text_pdfs_read_back_exactly(tmp_path):
    manifest = make_job_docs.generate(tmp_path, n=1, seed=11, conditions=("text",))
    assert len(manifest["files"]) == len(make_job_docs.LAYOUTS)
    for entry in manifest["files"]:
        doc_type, extractor = JOB_DOCS[entry["doc"]]
        document = DocumentInput(doc_id=entry["file"], declared_type=doc_type,
                                 file_path=str(tmp_path / entry["file"]))
        pages = _load_pages(document, "off")  # 글자층이라 OCR 엔진을 부르지 않는다
        assert not isinstance(pages, str), pages
        result = extractor(pages)
        assert result.detected_type.value == entry["expect_type"], entry["file"]
        failed = {item.name for item in result.validations if not item.passed}
        assert set(entry["expect_failed"]) <= failed, (entry["file"], failed)
        for label, wanted in _expected(entry["doc"], entry["gt"]).items():
            assert label in result.fields, (entry["file"], label)
            assert not _differs(entry["doc"], result.fields[label].value, wanted), (entry["file"], label)
        if entry["expect_type"] != "unknown":
            assert failed == set(entry["expect_failed"]), (entry["file"], failed)
