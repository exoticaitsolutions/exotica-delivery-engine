"""
File text extraction service.
Supports: .txt, .pdf (pdfplumber), .docx (python-docx)
"""

from loguru import logger


def extract_text_from_file(filename: str, file_bytes: bytes) -> str:
    """
    Extract plain text from an uploaded file.

    Args:
        filename: Original filename (used to detect format).
        file_bytes: Raw file content as bytes.

    Returns:
        Extracted plain text string.

    Raises:
        ValueError: If file format is not supported.
    """
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""

    if ext == "txt":
        return _extract_txt(file_bytes)
    elif ext == "pdf":
        return _extract_pdf(file_bytes)
    elif ext in ("docx", "doc"):
        return _extract_docx(file_bytes)
    else:
        raise ValueError(f"Unsupported file format: .{ext}. Supported: .txt, .pdf, .docx")


def _extract_txt(file_bytes: bytes) -> str:
    """Read plain text file."""
    try:
        return file_bytes.decode("utf-8")
    except UnicodeDecodeError:
        return file_bytes.decode("latin-1")


def _extract_pdf(file_bytes: bytes) -> str:
    """Extract text from PDF using pdfplumber."""
    import io
    import pdfplumber

    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for i, page in enumerate(pdf.pages):
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
            logger.debug(f"PDF page {i+1}: {len(page_text or '')} chars")

    full_text = "\n\n".join(text_parts)
    logger.info(f"PDF extraction: {len(pdf.pages)} pages, {len(full_text)} chars")
    return full_text


def _extract_docx(file_bytes: bytes) -> str:
    """Extract text from DOCX using python-docx."""
    import io
    from docx import Document

    doc = Document(io.BytesIO(file_bytes))
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]

    # Also extract table content
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                paragraphs.append(row_text)

    full_text = "\n\n".join(paragraphs)
    logger.info(f"DOCX extraction: {len(doc.paragraphs)} paragraphs, {len(full_text)} chars")
    return full_text
