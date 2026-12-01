"""Typed records returned by document extraction."""

from __future__ import annotations

from pathlib import Path

from pydantic import BaseModel, Field

from solvex.core.models import SourceRegion


class ExtractedPage(BaseModel):
    """The text recovered from one image or PDF page."""

    number: int
    text: str
    used_ocr: bool
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)
    regions: list[SourceRegion] = Field(default_factory=list)


class ExtractedDocument(BaseModel):
    """Local extraction result shown to the user before the question is solved."""

    source_path: Path
    source_type: str
    text: str
    pages: list[ExtractedPage] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    confidence: float | None = Field(default=None, ge=0.0, le=1.0)

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def used_ocr(self) -> bool:
        return any(page.used_ocr for page in self.pages)

    @property
    def regions(self) -> list[SourceRegion]:
        return [region for page in self.pages for region in page.regions]
