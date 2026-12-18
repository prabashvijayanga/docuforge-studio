"""
Unified Service Façade for DocuForge Studio.
Delegates operations to specialized domain engines with lazy library loading
for optimal serverless cold-start latency.
"""

from api.services.office_to_pdf import (
    docx_to_pdf_stream,
    html_to_pdf_stream,
    md_to_pdf_stream,
    pptx_to_pdf_stream,
    txt_to_pdf_stream,
    xlsx_to_pdf_stream,
)
from api.services.pdf_core import (
    compress_pdf_stream,
    convert_images_to_pdf,
    merge_multiple_pdfs,
    process_organize_pdf,
)
from api.services.pdf_to_office import (
    pdf_to_excel_xlsx,
    pdf_to_html_stream,
    pdf_to_images_zip,
    pdf_to_markdown_md,
    pdf_to_pptx_stream,
    pdf_to_txt_stream,
    pdf_to_word_docx,
)
from api.services.study_engine import generate_study_pack_json

__all__ = [
    "compress_pdf_stream",
    "convert_images_to_pdf",
    "docx_to_pdf_stream",
    "generate_study_pack_json",
    "html_to_pdf_stream",
    "md_to_pdf_stream",
    "merge_multiple_pdfs",
    "pdf_to_excel_xlsx",
    "pdf_to_html_stream",
    "pdf_to_images_zip",
    "pdf_to_markdown_md",
    "pdf_to_pptx_stream",
    "pdf_to_txt_stream",
    "pdf_to_word_docx",
    "pptx_to_pdf_stream",
    "process_organize_pdf",
    "txt_to_pdf_stream",
    "xlsx_to_pdf_stream",
]