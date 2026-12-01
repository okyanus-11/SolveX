# Third-party notices

SOLVEX is distributed under the GNU Affero General Public License, version 3. The
following direct dependencies retain their own licenses. This summary is not a substitute
for the license texts shipped by each package.

| Component | Purpose | License |
|---|---|---|
| PySide6 / Qt for Python | Desktop interface | LGPL-3.0 |
| SymPy | Symbolic mathematics | BSD-3-Clause |
| Pydantic | Data validation | MIT |
| PyMuPDF | PDF text extraction and page rendering | AGPL-3.0 |
| RapidOCR | Local OCR inference | Apache-2.0 |
| ONNX Runtime | OCR model runtime | MIT |
| Pillow | Image decoding | HPND |
| NumPy | OCR numerical dependency | BSD-3-Clause |
| OpenCV (headless) | OCR image preprocessing | Apache-2.0 |
| PyInstaller bootloader | Packaging runtime | GPL-2.0 with a special exception |

The project source, including the exact dependency versions used for a release, is
available at <https://github.com/okyanus-11/SolveX>. PyMuPDF is AGPL-licensed; this is why
the distributed application as a whole is offered under AGPL-3.0. If you need a different
distribution license, replace or separately license the PDF component before
redistributing.

OCR model files are bundled from RapidOCR and remain subject to their upstream notices.
