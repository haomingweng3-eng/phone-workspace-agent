"""Check source fidelity and partial-read behavior on actual document bytes.

Run with the SDK venv Python after installing requirements-demo.txt.
"""
from pathlib import Path
import sys

repo = Path(__file__).resolve().parents[1]
sdk = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else repo.parent / "research-sources/WorkAgentSDK"
sys.path.insert(0, str(sdk / "examples/showcase/openmuse/server"))
from openmuse.document_tools import document_text

fixtures = Path(__file__).parent / "fixtures/document-formats"
pdf = (fixtures / "活动通知.pdf").read_bytes()
first = document_text(pdf, "活动通知.pdf", page_end=1)
second = document_text(pdf, "活动通知.pdf", page_start=2)
assert "pages 1-1 of 2" in first and "page_start=2" in first
assert "翁13:30" not in first and "翁13:30" in second
word = document_text((fixtures / "预算与场地.docx").read_bytes(), "预算与场地.docx")
assert word.index("以下表格") < word.index("海报 | 150") < word.index("展架 | 400") < word.index("表格后的说明")
assert document_text("原有UTF-8正文".encode(), "old.txt") == "原有UTF-8正文"
try:
    document_text((fixtures / "扫描件.pdf").read_bytes(), "扫描件.pdf")
except ValueError as error:
    assert "OCR" in str(error) and "No content was read" in str(error)
else:
    raise AssertionError("Image-only PDF must not be reported as read")
print("PDF page ranges, DOCX body/table order, scan reporting and UTF-8 compatibility passed")
