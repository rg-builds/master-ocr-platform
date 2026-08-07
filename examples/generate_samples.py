"""Generate the synthetic sample documents used by the demo and gallery.

Run from the repository root:

    python examples/generate_samples.py

Everything produced here is fabricated. The point is to have documents that are
structurally realistic (headers, tables, key-value blocks) without containing a
single real identifier. Regenerate freely; the output is deterministic.
"""
from __future__ import annotations

import pathlib

import fitz

OUT_DIR = pathlib.Path(__file__).parent / "samples"

PAGE_W, PAGE_H = 595, 842  # A4 at 72 dpi
MARGIN = 56

TITLE_SIZE = 17
HEADING_SIZE = 11
BODY_SIZE = 10

DARK = (0.1, 0.12, 0.16)
MUTED = (0.42, 0.45, 0.5)
RULE = (0.82, 0.84, 0.87)


class Doc:
    """Thin layout helper over PyMuPDF, tracking a vertical cursor."""

    def __init__(self, watermark: str = "SPECIMEN"):
        self.pdf = fitz.open()
        self.page = self.pdf.new_page(width=PAGE_W, height=PAGE_H)
        self.y = MARGIN
        self._watermark(watermark)

    def _watermark(self, text: str) -> None:
        # insert_text only accepts rotations in multiples of 90, so this sits
        # flat rather than on the usual diagonal. Light enough not to interfere
        # with OCR of the real content.
        self.page.insert_text(
            (PAGE_W / 2 - 140, PAGE_H / 2),
            text,
            fontsize=48,
            fontname="hebo",
            color=(0.93, 0.94, 0.95),
        )

    def title(self, text: str, subtitle: str | None = None) -> Doc:
        self.page.insert_text(
            (MARGIN, self.y), text, fontsize=TITLE_SIZE, fontname="hebo", color=DARK
        )
        self.y += 20
        if subtitle:
            self.page.insert_text(
                (MARGIN, self.y), subtitle, fontsize=BODY_SIZE, fontname="helv", color=MUTED
            )
            self.y += 16
        self.rule()
        return self

    def heading(self, text: str) -> Doc:
        self.y += 10
        self.page.insert_text(
            (MARGIN, self.y), text.upper(), fontsize=HEADING_SIZE, fontname="hebo", color=DARK
        )
        self.y += 15
        return self

    def rule(self) -> Doc:
        self.y += 6
        self.page.draw_line(
            fitz.Point(MARGIN, self.y), fitz.Point(PAGE_W - MARGIN, self.y), color=RULE, width=0.8
        )
        self.y += 14
        return self

    def kv(self, label: str, value: str) -> Doc:
        self.page.insert_text(
            (MARGIN, self.y), f"{label}:", fontsize=BODY_SIZE, fontname="helv", color=MUTED
        )
        self.page.insert_text(
            (MARGIN + 165, self.y), value, fontsize=BODY_SIZE, fontname="hebo", color=DARK
        )
        self.y += 16
        return self

    def text(self, value: str) -> Doc:
        self.page.insert_text(
            (MARGIN, self.y), value, fontsize=BODY_SIZE, fontname="helv", color=DARK
        )
        self.y += 15
        return self

    def table(self, headers: list[str], rows: list[list[str]], widths: list[int]) -> Doc:
        x = MARGIN
        for header, width in zip(headers, widths, strict=True):
            self.page.insert_text(
                (x, self.y), header, fontsize=BODY_SIZE, fontname="hebo", color=DARK
            )
            x += width
        self.y += 6
        self.page.draw_line(
            fitz.Point(MARGIN, self.y), fitz.Point(PAGE_W - MARGIN, self.y), color=RULE, width=0.8
        )
        self.y += 14

        for row in rows:
            x = MARGIN
            for cell, width in zip(row, widths, strict=True):
                self.page.insert_text(
                    (x, self.y), cell, fontsize=BODY_SIZE, fontname="helv", color=DARK
                )
                x += width
            self.y += 15
        self.y += 4
        return self

    def save(self, name: str) -> None:
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        path = OUT_DIR / name
        self.pdf.save(str(path), deflate=True)
        self.pdf.close()
        print(f"wrote {path.relative_to(OUT_DIR.parent.parent)}")


def invoice() -> None:
    d = Doc()
    d.title("INVOICE", "Northwind Traders Pvt Ltd")
    d.kv("Invoice Number", "INV-2026-0417")
    d.kv("Invoice Date", "14 March 2026")
    d.kv("Payment Mode", "Bank Transfer")
    d.heading("Vendor")
    d.kv("Name", "Northwind Traders Pvt Ltd")
    d.kv("GSTIN", "29ABCDE1234F1Z5")
    d.kv("Address", "44 Industrial Layout, Bengaluru 560068")
    d.heading("Line Items")
    d.table(
        ["Description", "Qty", "Unit Price", "Amount"],
        [
            ["Laptop, 14 inch", "2", "52,000.00", "104,000.00"],
            ["Docking station", "1", "22,000.00", "22,000.00"],
        ],
        [240, 60, 100, 100],
    )
    d.rule()
    d.kv("Subtotal", "126,000.00")
    d.kv("Grand Total", "INR 126,000.00")
    d.save("invoice.pdf")


def resume() -> None:
    d = Doc()
    d.title("Priya Raman", "Senior Data Engineer")
    d.kv("Email", "priya.raman@example.com")
    d.kv("Phone", "+91 90000 00000")
    d.kv("Location", "Bengaluru, India")
    d.kv("Total Experience", "6 years")
    d.heading("Skills")
    d.text("Python, PostgreSQL, Airflow, dbt")
    d.heading("Experience")
    d.text("Contoso Analytics - Senior Data Engineer")
    d.text("2022 - Present")
    d.text("Owned the batch ingestion platform and its data quality checks.")
    d.y += 8
    d.text("Fabrikam Labs - Data Engineer")
    d.text("2020 - 2022")
    d.text("Built reporting pipelines feeding the finance warehouse.")
    d.heading("Education")
    d.text("B.E. Computer Science, Specimen Institute of Technology, 2020")
    d.save("resume.pdf")


def pan() -> None:
    d = Doc()
    d.title("INCOME TAX DEPARTMENT", "GOVT. OF INDIA - SPECIMEN, NOT A REAL CARD")
    d.heading("Permanent Account Number Card")
    d.kv("Permanent Account Number", "ABCDE1234F")
    d.kv("Name", "SPECIMEN KUMAR")
    d.kv("Father's Name", "SPECIMEN RAJ")
    d.kv("Date of Birth", "15/01/1990")
    d.save("pan.pdf")


def passport() -> None:
    d = Doc()
    d.title("REPUBLIC OF INDIA", "PASSPORT - SPECIMEN, NOT A REAL DOCUMENT")
    d.kv("Type", "P")
    d.kv("Country Code", "IND")
    d.kv("Passport No", "Z1234567")
    d.kv("Surname", "SPECIMEN")
    d.kv("Given Names", "ANITA")
    d.kv("Nationality", "INDIAN")
    d.kv("Sex", "F")
    d.kv("Date of Birth", "22/07/1988")
    d.kv("Place of Birth", "PUNE")
    d.kv("Date of Issue", "22/07/2021")
    d.kv("Date of Expiry", "21/07/2031")
    d.rule()
    d.text("P<INDSPECIMEN<<ANITA<<<<<<<<<<<<<<<<<<<<<<<<")
    d.text("Z1234567<4IND8807224F3107210<<<<<<<<<<<<<<<8")
    d.save("passport.pdf")


def gst_invoice() -> None:
    d = Doc()
    d.title("TAX INVOICE", "Specimen Consulting LLP")
    d.kv("Invoice Number", "GST/2026/0088")
    d.kv("Invoice Date", "05 February 2026")
    d.kv("Place of Supply", "Karnataka (29)")
    d.heading("Parties")
    d.kv("Supplier GSTIN", "27AAECS1234K1ZP")
    d.kv("Buyer GSTIN", "29AAFCT5678M1ZQ")
    d.heading("Particulars")
    d.table(
        ["Description", "HSN/SAC", "Amount"],
        [["Consulting services", "998311", "100,000.00"]],
        [280, 110, 110],
    )
    d.rule()
    d.kv("Taxable Value", "100,000.00")
    d.kv("CGST @ 9%", "9,000.00")
    d.kv("SGST @ 9%", "9,000.00")
    d.kv("Invoice Total", "INR 118,000.00")
    d.save("gst_invoice.pdf")


def bank_statement() -> None:
    d = Doc()
    d.title("STATEMENT OF ACCOUNT", "Specimen Bank Ltd - Not a real statement")
    d.kv("Account Holder", "Specimen Holder")
    d.kv("Account Number", "XXXXXXXX4321")
    d.kv("Statement Period", "01 Feb 2026 - 29 Feb 2026")
    d.kv("Opening Balance", "24,750.75")
    d.heading("Transactions")
    d.table(
        ["Date", "Narration", "Debit", "Credit", "Balance"],
        [
            ["03/02/2026", "SALARY CREDIT", "", "85,000.00", "109,750.75"],
            ["07/02/2026", "RENT PAYMENT", "32,000.00", "", "77,750.75"],
            ["14/02/2026", "CARD SPEND", "9,500.00", "", "68,250.75"],
            ["22/02/2026", "UTILITIES", "20,000.00", "", "48,250.75"],
        ],
        [80, 160, 90, 90, 90],
    )
    d.rule()
    d.kv("Closing Balance", "48,250.75")
    d.save("bank_statement.pdf")


def insurance_claim() -> None:
    d = Doc()
    d.title("CLAIM FORM", "Specimen General Insurance - Sample only")
    d.kv("Claim Number", "CLM-2026-55120")
    d.kv("Policy Number", "POL-99881122")
    d.kv("Claimant Name", "Specimen Claimant")
    d.kv("Contact", "+91 90000 00000")
    d.heading("Incident")
    d.kv("Date of Incident", "28 January 2026")
    d.kv("Nature of Claim", "Motor - own damage")
    d.kv("Amount Claimed", "INR 47,500.00")
    d.heading("Claim Type")
    d.text("[ ] Health    [X] Motor    [ ] Property    [ ] Travel")
    d.heading("Declaration")
    d.kv("Supporting Documents Attached", "Yes")
    d.text("I declare the information given above is true to the best of my knowledge.")
    d.save("insurance_claim.pdf")


def medical_report() -> None:
    d = Doc()
    d.title("LABORATORY REPORT", "Specimen Diagnostics - Sample report")
    d.kv("Patient Name", "Specimen Patient")
    d.kv("Patient ID", "SP-0099")
    d.kv("Age / Sex", "34 / F")
    d.kv("Report Date", "19 February 2026")
    d.kv("Referring Doctor", "Dr. A. Specimen")
    d.heading("Results")
    d.table(
        ["Analyte", "Value", "Unit", "Reference Range"],
        [
            ["Haemoglobin", "13.4", "g/dL", "12.0 - 15.5"],
            ["Fasting glucose", "92", "mg/dL", "70 - 100"],
            ["Total cholesterol", "178", "mg/dL", "< 200"],
        ],
        [170, 70, 70, 150],
    )
    d.rule()
    d.text("Results reviewed and electronically signed.")
    d.save("medical_report.pdf")


BUILDERS = [
    invoice,
    resume,
    pan,
    passport,
    gst_invoice,
    bank_statement,
    insurance_claim,
    medical_report,
]


def main() -> None:
    for build in BUILDERS:
        build()


if __name__ == "__main__":
    main()
