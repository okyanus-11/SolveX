"""Bounded local extraction for image and PDF questions.

Native PDF text is preferred. Scanned pages are rendered and passed to the bundled
RapidOCR/ONNX Runtime models. Extracted text is never trusted as a question until the
user has reviewed it.
"""

from __future__ import annotations

import logging
import re
import tempfile
import threading
from pathlib import Path

from solvex.core.exceptions import SolvexError
from solvex.core.models import SourceRegion
from solvex.documents.models import ExtractedDocument, ExtractedPage

logger = logging.getLogger(__name__)

IMAGE_SUFFIXES = frozenset({".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"})
MAX_FILE_BYTES = 25 * 1024 * 1024
MAX_PDF_PAGES = 20
MAX_IMAGE_PIXELS = 40_000_000
MAX_RENDER_PIXELS = 12_000_000
MAX_TEXT_CHARS = 12_000
MIN_NATIVE_TEXT = 24
LOW_CONFIDENCE = 0.70

_engine_lock = threading.Lock()
_engine = None


class DocumentInputError(SolvexError):
    """A file could not be validated or read into reviewable text."""


def _get_engine():
    """Load RapidOCR once per process; its model initialization is expensive."""

    global _engine
    with _engine_lock:
        if _engine is None:
            try:
                from rapidocr import RapidOCR
            except ImportError as error:
                raise DocumentInputError(
                    "Image and PDF recognition is not installed in this build. "
                    "Reinstall SOLVEX with the OCR support package."
                ) from error
            _engine = RapidOCR()
        return _engine


def _normalize_ocr_line(value: str) -> str:
    line = value.replace("\x00", " ").replace("\ufeff", "")
    return re.sub(r"[ \t]+", " ", line).strip()


def _clean_text(value: str) -> str:
    lines = [_normalize_ocr_line(line) for line in value.replace("\r\n", "\n").split("\n")]
    return "\n".join(line for line in lines if line).strip()


def _flat_bbox(box) -> list[float] | None:
    try:
        points = list(box)
        xs = [float(point[0]) for point in points]
        ys = [float(point[1]) for point in points]
    except (TypeError, ValueError, IndexError):
        return None
    if not xs or not ys:
        return None
    return [min(xs), min(ys), max(xs), max(ys)]


class DocumentService:
    """Extract reviewable text from local images and PDFs with hard resource bounds."""

    def extract(
        self,
        path: str | Path,
        *,
        cancel_event: threading.Event | None = None,
    ) -> ExtractedDocument:
        source = Path(path).expanduser()
        if not source.is_file():
            raise DocumentInputError("That file could not be found.")
        try:
            size = source.stat().st_size
        except OSError as error:
            raise DocumentInputError("That file could not be read.") from error
        if size <= 0:
            raise DocumentInputError("That file is empty.")
        if size > MAX_FILE_BYTES:
            raise DocumentInputError("Files must be 25 MB or smaller.")

        suffix = source.suffix.lower()
        if suffix in IMAGE_SUFFIXES:
            return self._extract_image(source, cancel_event)
        if suffix == ".pdf":
            return self._extract_pdf(source, cancel_event)
        raise DocumentInputError("Choose a PNG, JPEG, WebP, BMP, TIFF, or PDF file.")

    def _check_cancelled(self, cancel_event: threading.Event | None) -> None:
        if cancel_event is not None and cancel_event.is_set():
            from solvex.core.exceptions import SolveCancelled

            raise SolveCancelled

    def _extract_image(
        self,
        path: Path,
        cancel_event: threading.Event | None,
    ) -> ExtractedDocument:
        self._check_cancelled(cancel_event)
        try:
            from PIL import Image, ImageOps, UnidentifiedImageError
        except ImportError as error:
            raise DocumentInputError(
                "Image input support is not installed in this build."
            ) from error

        try:
            with Image.open(path) as probe:
                probe.verify()
            with Image.open(path) as image:
                frame_count = getattr(image, "n_frames", 1)
                width, height = image.size
                if width <= 0 or height <= 0:
                    raise DocumentInputError("That image has no readable dimensions.")
                if width * height > MAX_IMAGE_PIXELS:
                    raise DocumentInputError("That image is too large to process safely.")
                image = ImageOps.exif_transpose(image).convert("RGB")  # type: ignore
                if max(image.size) > 3000:
                    image.thumbnail((3000, 3000), Image.Resampling.LANCZOS)
                with tempfile.TemporaryDirectory(prefix="solvex-image-") as temporary:
                    prepared = Path(temporary) / "page.png"
                    image.save(prepared, format="PNG")
                    text, regions, confidence = self._ocr_file(prepared, page=1)
        except DocumentInputError:
            raise
        except (UnidentifiedImageError, OSError, ValueError) as error:
            raise DocumentInputError("That image could not be read.") from error
        except Exception as error:
            if error.__class__.__name__ == "DecompressionBombError":
                raise DocumentInputError("That image is too large to process safely.") from error
            raise

        warnings: list[str] = []
        if frame_count > 1:
            warnings.append("Only the first frame of this image was read.")
        warnings.append("Check every symbol before solving; OCR can misread notation.")
        if confidence is not None and confidence < LOW_CONFIDENCE:
            warnings.append("Recognition confidence is low. Correct the text before solving.")

        cleaned = _clean_text(text)
        if not cleaned:
            raise DocumentInputError(
                "No readable text was found in this image. Try a sharper, well-lit photo."
            )
        if len(cleaned) > MAX_TEXT_CHARS:
            cleaned = cleaned[:MAX_TEXT_CHARS]
            warnings.append("The extracted text was truncated; keep only the question to solve.")
        if len(cleaned) > 2000:
            warnings.append(
                "The extracted text is longer than the solver limit. Edit it to one question."
            )

        return ExtractedDocument(
            source_path=path,
            source_type="image",
            text=cleaned,
            pages=[
                ExtractedPage(
                    number=1,
                    text=cleaned,
                    used_ocr=True,
                    confidence=confidence,
                    regions=regions,
                )
            ],
            warnings=warnings,
            confidence=confidence,
        )

    def _extract_pdf(
        self,
        path: Path,
        cancel_event: threading.Event | None,
    ) -> ExtractedDocument:
        try:
            import fitz
        except ImportError as error:
            raise DocumentInputError("PDF input support is not installed in this build.") from error

        pages: list[ExtractedPage] = []
        warnings: list[str] = []
        try:
            document = fitz.open(path)
        except Exception as error:
            raise DocumentInputError("That PDF could not be opened.") from error

        try:
            if document.needs_pass:
                raise DocumentInputError("Password-protected PDFs are not supported.")
            if document.page_count == 0:
                raise DocumentInputError("That PDF has no pages.")
            if document.page_count > MAX_PDF_PAGES:
                raise DocumentInputError(
                    f"PDFs are limited to {MAX_PDF_PAGES} pages. "
                    "Split the file and choose the page with the question."
                )

            for index in range(document.page_count):
                self._check_cancelled(cancel_event)
                page = document.load_page(index)
                native_text = _clean_text(page.get_text("text"))
                if len(native_text) >= MIN_NATIVE_TEXT and any(
                    character.isdigit() for character in native_text
                ):
                    regions = [
                        SourceRegion(page=index + 1, text=line)
                        for line in native_text.splitlines()
                        if line.strip()
                    ]
                    pages.append(
                        ExtractedPage(
                            number=index + 1,
                            text=native_text,
                            used_ocr=False,
                            regions=regions,
                        )
                    )
                    continue

                page_text, regions, confidence = self._ocr_pdf_page(page, index + 1, fitz)
                pages.append(
                    ExtractedPage(
                        number=index + 1,
                        text=page_text,
                        used_ocr=True,
                        confidence=confidence,
                        regions=regions,
                    )
                )
                if not page_text:
                    warnings.append(f"Page {index + 1} had no readable text.")
                if confidence is not None and confidence < LOW_CONFIDENCE:
                    warnings.append(
                        f"Recognition confidence on page {index + 1} is low. "
                        "Check the extracted text carefully."
                    )
        finally:
            document.close()

        combined = "\n\n".join(page.text for page in pages if page.text).strip()
        if not combined:
            raise DocumentInputError(
                "No readable text was found in this PDF. It may be blank or a protected scan."
            )
        if len(combined) > MAX_TEXT_CHARS:
            combined = combined[:MAX_TEXT_CHARS]
            warnings.append("The extracted text was truncated; keep only the question to solve.")
        if len(combined) > 2000:
            warnings.append(
                "The extracted text is longer than the solver limit. Edit it to one question."
            )
        if any(page.used_ocr for page in pages):
            warnings.append("Check every symbol before solving; OCR can misread notation.")
        if len(pages) > 1:
            warnings.append("This PDF has multiple pages. Keep only the question you want solved.")

        scored = [page.confidence for page in pages if page.confidence is not None]
        confidence = sum(scored) / len(scored) if scored else None
        return ExtractedDocument(
            source_path=path,
            source_type="pdf",
            text=combined,
            pages=pages,
            warnings=warnings,
            confidence=confidence,
        )

    def _ocr_pdf_page(
        self, page, page_number: int, fitz_module
    ) -> tuple[str, list[SourceRegion], float | None]:
        rect = page.rect
        largest = max(float(rect.width), float(rect.height), 1.0)
        scale = min(2.0, (MAX_RENDER_PIXELS**0.5) / largest)
        scale = max(scale, 0.5)
        pixmap = page.get_pixmap(matrix=fitz_module.Matrix(scale, scale), alpha=False)
        try:
            with tempfile.TemporaryDirectory(prefix="solvex-pdf-") as temporary:
                prepared = Path(temporary) / f"page-{page_number}.png"
                pixmap.save(prepared)
                return self._ocr_file(prepared, page=page_number)
        except Exception as error:
            if isinstance(error, DocumentInputError):
                raise
            raise DocumentInputError(
                f"Page {page_number} could not be prepared for recognition."
            ) from error

    def _ocr_file(self, path: Path, *, page: int) -> tuple[str, list[SourceRegion], float | None]:
        try:
            result = _get_engine()(str(path))
        except DocumentInputError:
            raise
        except Exception as error:
            logger.exception("OCR engine failed")
            raise DocumentInputError(
                "Text recognition failed for this file. Try another image or PDF."
            ) from error

        text_items = getattr(result, "txts", None)
        if not text_items:
            return "", [], None
        boxes = getattr(result, "boxes", None)
        scores = getattr(result, "scores", None)

        lines: list[str] = []
        regions: list[SourceRegion] = []
        valid_scores: list[float] = []
        for index, item in enumerate(text_items):
            line = _normalize_ocr_line(str(item))
            if not line:
                continue
            confidence = None
            if scores is not None and index < len(scores):
                try:
                    confidence = max(0.0, min(1.0, float(scores[index])))
                except (TypeError, ValueError):
                    confidence = None
            bbox = None
            if boxes is not None and index < len(boxes):
                bbox = _flat_bbox(boxes[index])
            lines.append(line)
            regions.append(
                SourceRegion(
                    page=page,
                    bbox=bbox,
                    text=line,
                    confidence=confidence,
                )
            )
            if confidence is not None:
                valid_scores.append(confidence)

        confidence = sum(valid_scores) / len(valid_scores) if valid_scores else None
        return "\n".join(lines), regions, confidence
