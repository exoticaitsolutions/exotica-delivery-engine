"""
Word document generation service.
Loads a .docx template, replaces {{PLACEHOLDER}} markers with content,
and returns the document as bytes.
"""

import io
from pathlib import Path
from loguru import logger
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH


# Template directory (relative to this file → service root → templates/)
_TEMPLATE_DIR = Path(__file__).parent.parent.parent / "templates"


def build_docx(content: dict, doc_type: str, project_id: str) -> bytes:
    """
    Generate a .docx document from content dict.

    Tries to load a template first; if not found, builds the document
    programmatically from the content dict.

    Args:
        content: Dict with document fields (from Claude or mock).
        doc_type: "sow" or "hlr".
        project_id: Used for logging.

    Returns:
        .docx file as bytes.
    """
    template_path = _TEMPLATE_DIR / f"{doc_type}-template.docx"

    if template_path.exists():
        logger.info("[{}] Using {} template: {}", project_id, doc_type.upper(), template_path)
        return _fill_template(template_path, content, doc_type, project_id)

    logger.info("[{}] No {} template found — building document programmatically", project_id, doc_type.upper())
    return _build_programmatically(content, doc_type, project_id)


def _fill_template(template_path: Path, content: dict, doc_type: str, project_id: str) -> bytes:
    """
    Load .docx template and replace {{PLACEHOLDER}} markers with content values.
    Only handles simple string replacements — complex structures are flattened.
    """
    doc = Document(str(template_path))
    replacements = _flatten_for_template(content, doc_type)

    for paragraph in doc.paragraphs:
        for key, value in replacements.items():
            if f"{{{{{key}}}}}" in paragraph.text:
                for run in paragraph.runs:
                    if f"{{{{{key}}}}}" in run.text:
                        run.text = run.text.replace(f"{{{{{key}}}}}", str(value))

    # Also replace in tables
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    for key, value in replacements.items():
                        if f"{{{{{key}}}}}" in paragraph.text:
                            for run in paragraph.runs:
                                if f"{{{{{key}}}}}" in run.text:
                                    run.text = run.text.replace(f"{{{{{key}}}}}", str(value))

    buf = io.BytesIO()
    doc.save(buf)
    logger.info("[{}] {} document built from template ({} chars of content)", project_id, doc_type.upper(), sum(len(str(v)) for v in replacements.values()))
    return buf.getvalue()


def _flatten_for_template(content: dict, doc_type: str) -> dict:
    """Flatten nested content dict into simple string replacements for template."""
    flat = {}
    for key, value in content.items():
        if isinstance(value, str):
            flat[key.upper()] = value
        elif isinstance(value, (int, float)):
            flat[key.upper()] = str(value)
        elif isinstance(value, list):
            # Join list items as bullet text
            items = []
            for item in value:
                if isinstance(item, str):
                    items.append(f"• {item}")
                elif isinstance(item, dict):
                    # Use first string value found
                    for v in item.values():
                        if isinstance(v, str):
                            items.append(f"• {v}")
                            break
            flat[key.upper()] = "\n".join(items)
    return flat


def _build_programmatically(content: dict, doc_type: str, project_id: str) -> bytes:
    """Build a structured Word document from scratch using python-docx."""
    doc = Document()

    # Title
    title = doc.add_heading(
        f"{'Statement of Work' if doc_type == 'sow' else 'High Level Response'}",
        level=0,
    )
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Client / Project header
    doc.add_paragraph(f"Client: {content.get('client_name', 'N/A')}")
    doc.add_paragraph(f"Project: {content.get('project_name', 'N/A')}")
    doc.add_paragraph(f"Date: {content.get('date', 'N/A')}")
    doc.add_paragraph(f"Prepared by: Exotica IT Solutions")
    doc.add_paragraph("")

    if doc_type == "sow":
        _build_sow_body(doc, content)
    else:
        _build_hlr_body(doc, content)

    buf = io.BytesIO()
    doc.save(buf)
    logger.info("[{}] {} document built programmatically", project_id, doc_type.upper())
    return buf.getvalue()


def _build_sow_body(doc: Document, c: dict) -> None:
    """Build SOW body sections."""
    # Executive Summary
    doc.add_heading("1. Executive Summary", level=1)
    doc.add_paragraph(c.get("executive_summary", ""))

    # Scope
    doc.add_heading("2. Scope of Work", level=1)
    for item in c.get("scope_items", []):
        doc.add_paragraph(f"• {item}")

    # Deliverables
    doc.add_heading("3. Deliverables", level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Deliverable"
    hdr[1].text = "Description"
    hdr[2].text = "Acceptance Criteria"
    for d in c.get("deliverables", []):
        row = table.add_row().cells
        row[0].text = d.get("name", "")
        row[1].text = d.get("description", "")
        row[2].text = d.get("acceptance_criteria", "")
    doc.add_paragraph("")

    # Timeline
    doc.add_heading(f"4. Timeline ({c.get('timeline_weeks', 'TBD')} weeks)", level=1)
    for phase in c.get("timeline_phases", []):
        doc.add_paragraph(
            f"• {phase.get('phase', '')}: {phase.get('duration_weeks', '')} week(s) — {phase.get('description', '')}"
        )

    # Team
    doc.add_heading("5. Project Team", level=1)
    for member in c.get("team", []):
        doc.add_paragraph(f"• {member.get('role', '')}: {member.get('responsibilities', '')}")

    # Cost
    doc.add_heading("6. Investment", level=1)
    low = c.get("cost_estimate_low", 0)
    high = c.get("cost_estimate_high", 0)
    doc.add_paragraph(f"Estimated investment: CAD ${low:,} – ${high:,}")
    doc.add_paragraph("")
    for milestone in c.get("payment_milestones", []):
        doc.add_paragraph(
            f"• {milestone.get('milestone', '')}: {milestone.get('percentage', '')}% — {milestone.get('trigger', '')}"
        )

    # Assumptions
    doc.add_heading("7. Assumptions", level=1)
    for item in c.get("assumptions", []):
        doc.add_paragraph(f"• {item}")

    # Exclusions
    doc.add_heading("8. Exclusions", level=1)
    for item in c.get("exclusions", []):
        doc.add_paragraph(f"• {item}")

    # Change requests
    doc.add_heading("9. Change Request Policy", level=1)
    doc.add_paragraph(c.get("change_request_policy", ""))

    # Footer note
    doc.add_paragraph("")
    footer = doc.add_paragraph("Generated by Exotica IT Solutions Autonomous Delivery Engine.")
    footer.runs[0].italic = True


def _build_hlr_body(doc: Document, c: dict) -> None:
    """Build HLR body sections."""
    # Overview
    doc.add_heading("1. Overview", level=1)
    doc.add_paragraph(c.get("overview", ""))

    # Business Requirements
    doc.add_heading("2. Business Requirements & Solution Approach", level=1)
    table = doc.add_table(rows=1, cols=2)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Requirement"
    hdr[1].text = "Solution Approach"
    for req in c.get("business_requirements", []):
        row = table.add_row().cells
        row[0].text = req.get("requirement", "")
        row[1].text = req.get("solution_approach", "")
    doc.add_paragraph("")

    # Technical Architecture
    doc.add_heading("3. Technical Architecture", level=1)
    doc.add_paragraph(c.get("technical_architecture", ""))

    # Tech Stack
    doc.add_heading("4. Technology Stack", level=1)
    table = doc.add_table(rows=1, cols=3)
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    hdr[0].text = "Component"
    hdr[1].text = "Technology"
    hdr[2].text = "Rationale"
    for item in c.get("tech_stack", []):
        row = table.add_row().cells
        row[0].text = item.get("component", "")
        row[1].text = item.get("technology", "")
        row[2].text = item.get("rationale", "")
    doc.add_paragraph("")

    # Integration Points
    if c.get("integration_points"):
        doc.add_heading("5. Integration Points", level=1)
        for item in c.get("integration_points", []):
            doc.add_paragraph(
                f"• {item.get('system', '')}: {item.get('integration_method', '')} — {item.get('notes', '')}"
            )

    # Security
    doc.add_heading("6. Security Considerations", level=1)
    for item in c.get("security_considerations", []):
        doc.add_paragraph(f"• {item}")

    # Infrastructure
    doc.add_heading("7. Infrastructure Overview", level=1)
    doc.add_paragraph(c.get("infrastructure_overview", ""))
    doc.add_paragraph(f"Scalability: {c.get('scalability_notes', '')}")

    # Timeline
    doc.add_heading("8. Timeline & Milestones", level=1)
    for ms in c.get("timeline_milestones", []):
        doc.add_paragraph(
            f"• Week {ms.get('week', '?')}: {ms.get('milestone', '')} — {ms.get('deliverable', '')}"
        )

    # Risks
    if c.get("risks"):
        doc.add_heading("9. Risk Register", level=1)
        table = doc.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        hdr = table.rows[0].cells
        hdr[0].text = "Risk"
        hdr[1].text = "Likelihood"
        hdr[2].text = "Mitigation"
        for risk in c.get("risks", []):
            row = table.add_row().cells
            row[0].text = risk.get("risk", "")
            row[1].text = risk.get("likelihood", "")
            row[2].text = risk.get("mitigation", "")
        doc.add_paragraph("")

    # Why Exotica
    doc.add_heading("10. Why Exotica IT Solutions", level=1)
    doc.add_paragraph(c.get("why_exotica", ""))

    # Footer
    doc.add_paragraph("")
    footer = doc.add_paragraph("Generated by Exotica IT Solutions Autonomous Delivery Engine.")
    footer.runs[0].italic = True
