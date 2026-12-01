from __future__ import annotations

import threading
from pathlib import Path

import pytest

pytest.importorskip("PIL")
pytest.importorskip("fitz")
pytest.importorskip("rapidocr")

from PIL import Image, ImageDraw, ImageFont

from solvex.core.exceptions import SolveCancelled
from solvex.documents.service import DocumentInputError, DocumentService


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for candidate in (
        "C:/Windows/Fonts/segoeui.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ):
        if Path(candidate).is_file():
            return ImageFont.truetype(candidate, size)
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _worksheet_image(path: Path) -> None:
    image = Image.new("RGB", (1200, 480), "white")
    draw = ImageDraw.Draw(image)
    font = _font(40)
    draw.text((50, 40), "Solve the equation:", fill="black", font=font)
    draw.text((50, 120), "3x - 7 = 11", fill="black", font=font)
    draw.text((50, 240), "Denklemi çözünüz:", fill="black", font=font)
    draw.text((50, 320), "2x + 3 = 11", fill="black", font=font)
    image.save(path)


@pytest.fixture()
def service() -> DocumentService:
    pytest.importorskip("rapidocr")
    pytest.importorskip("fitz")
    return DocumentService()


def test_image_is_recognized_and_has_source_regions(
    tmp_path: Path, service: DocumentService
) -> None:
    image_path = tmp_path / "worksheet.png"
    _worksheet_image(image_path)
    extracted = service.extract(image_path)
    assert extracted.source_type == "image"
    assert extracted.page_count == 1
    assert extracted.used_ocr
    assert "3x" in extracted.text
    assert "11" in extracted.text
    assert "çöz" in extracted.text
    assert extracted.regions
    assert extracted.confidence is not None
    assert extracted.confidence > 0.5


def test_native_pdf_text_is_preferred(tmp_path: Path, service: DocumentService) -> None:
    import fitz

    pdf_path = tmp_path / "native.pdf"
    document = fitz.open()
    page = document.new_page()
    page.insert_text((60, 90), "Solve x^2 - 5x + 6 = 0", fontsize=18)
    page.insert_text((60, 130), "Use the quadratic formula.", fontsize=18)
    document.save(pdf_path)
    document.close()

    extracted = service.extract(pdf_path)
    assert extracted.source_type == "pdf"
    assert not extracted.used_ocr
    assert "x^2" in extracted.text
    assert extracted.page_count == 1


def test_scanned_pdf_page_is_ocred(tmp_path: Path, service: DocumentService) -> None:
    import fitz

    image_path = tmp_path / "scan.png"
    _worksheet_image(image_path)
    pdf_path = tmp_path / "scan.pdf"
    document = fitz.open()
    page = document.new_page(width=595, height=842)
    page.insert_image(fitz.Rect(40, 60, 555, 400), filename=str(image_path))
    document.save(pdf_path)
    document.close()

    extracted = service.extract(pdf_path)
    assert extracted.used_ocr
    assert "3x" in extracted.text
    assert extracted.regions
    assert all(region.page == 1 for region in extracted.regions)


def test_unsupported_extension_is_rejected(service: DocumentService, tmp_path: Path) -> None:
    path = tmp_path / "question.txt"
    path.write_text("3x - 7 = 11", encoding="utf-8")
    with pytest.raises(DocumentInputError, match="PNG"):
        service.extract(path)


def test_empty_file_is_rejected(service: DocumentService, tmp_path: Path) -> None:
    path = tmp_path / "empty.png"
    path.write_bytes(b"")
    with pytest.raises(DocumentInputError, match="empty"):
        service.extract(path)


def test_pdf_page_limit_is_enforced(tmp_path: Path, service: DocumentService) -> None:
    import fitz

    pdf_path = tmp_path / "long.pdf"
    document = fitz.open()
    for index in range(21):
        page = document.new_page()
        page.insert_text((60, 90), f"Question {index}", fontsize=18)
    document.save(pdf_path)
    document.close()
    with pytest.raises(DocumentInputError, match="20 pages"):
        service.extract(pdf_path)


def test_cancellation_before_reading(tmp_path: Path, service: DocumentService) -> None:
    image_path = tmp_path / "worksheet.png"
    _worksheet_image(image_path)
    event = threading.Event()
    event.set()
    with pytest.raises(SolveCancelled):
        service.extract(image_path, cancel_event=event)
