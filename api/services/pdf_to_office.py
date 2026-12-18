import html
import io
import os
import tempfile
import zipfile

import fitz  # PyMuPDF


def pdf_to_images_zip(pdf_bytes: bytes, dpi: int = 150) -> io.BytesIO:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, page in enumerate(doc):
            pix = page.get_pixmap(dpi=dpi)
            zf.writestr(f"page_{idx + 1:03d}.png", pix.tobytes("png"))
    doc.close()
    zip_buffer.seek(0)
    return zip_buffer


def pdf_to_word_docx(pdf_bytes: bytes) -> io.BytesIO:
    from pdf2docx import Converter

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp_pdf:
        tmp_pdf.write(pdf_bytes)
        tmp_pdf_path = tmp_pdf.name

    tmp_docx_path = tmp_pdf_path.replace(".pdf", ".docx")
    try:
        cv = Converter(tmp_pdf_path)
        cv.convert(tmp_docx_path, start=0, end=None)
        cv.close()

        with open(tmp_docx_path, "rb") as f:
            docx_bytes = io.BytesIO(f.read())
        docx_bytes.seek(0)
        return docx_bytes
    finally:
        if os.path.exists(tmp_pdf_path):
            os.remove(tmp_pdf_path)
        if os.path.exists(tmp_docx_path):
            os.remove(tmp_docx_path)


def pdf_to_pptx_stream(pdf_bytes: bytes, dpi: int = 150) -> io.BytesIO:
    from pptx import Presentation
    from pptx.util import Inches

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank_layout = prs.slide_layouts[6]

    for page in doc:
        slide = prs.slides.add_slide(blank_layout)
        pix = page.get_pixmap(dpi=dpi)
        img_bytes = io.BytesIO(pix.tobytes("png"))

        page_ratio = pix.width / pix.height
        slide_w = prs.slide_width
        slide_h = prs.slide_height
        slide_ratio = slide_w / slide_h

        if page_ratio > slide_ratio:
            draw_w = slide_w
            draw_h = int(slide_w / page_ratio)
            left = 0
            top = int((slide_h - draw_h) / 2)
        else:
            draw_h = slide_h
            draw_w = int(slide_h * page_ratio)
            top = 0
            left = int((slide_w - draw_w) / 2)

        slide.shapes.add_picture(img_bytes, left, top, width=draw_w, height=draw_h)

        page_text = page.get_text("text").strip()
        if page_text:
            try:
                notes_slide = slide.notes_slide
                notes_slide.notes_text_frame.text = page_text
            except Exception:
                pass

    doc.close()
    output = io.BytesIO()
    prs.save(output)
    output.seek(0)
    return output


def pdf_to_excel_xlsx(pdf_bytes: bytes) -> io.BytesIO:
    import openpyxl
    from openpyxl.styles import Font, PatternFill

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    header_font = Font(bold=True, color="FFFFFF")
    header_fill = PatternFill(start_color="18181B", end_color="18181B", fill_type="solid")

    for idx, page in enumerate(doc):
        ws = wb.create_sheet(title=f"Page_{idx + 1}")
        row_cursor = 1

        tables_found = False
        try:
            tabs = page.find_tables()
            if tabs and tabs.tables:
                tables_found = True
                for table in tabs.tables:
                    extracted = table.extract()
                    for r_i, row in enumerate(extracted):
                        cleaned_row = [cell if cell is not None else "" for cell in row]
                        ws.append(cleaned_row)
                        if r_i == 0:
                            for col_i in range(1, len(cleaned_row) + 1):
                                cell_obj = ws.cell(row=row_cursor, column=col_i)
                                cell_obj.font = header_font
                                cell_obj.fill = header_fill
                        row_cursor += 1
                    ws.append([])
                    row_cursor += 1
        except Exception:
            tables_found = False

        if not tables_found:
            ws.append([f"Page {idx + 1} Extracted Content"])
            ws.cell(row=1, column=1).font = header_font
            ws.cell(row=1, column=1).fill = header_fill
            lines = page.get_text("text").splitlines()
            for line in lines:
                if line.strip():
                    cols = [c.strip() for c in line.split("  ") if c.strip()]
                    ws.append(cols if len(cols) > 1 else [line.strip()])

    if len(wb.sheetnames) == 0:
        wb.create_sheet(title="Empty_PDF")

    doc.close()
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    return output


def pdf_to_markdown_md(pdf_bytes: bytes) -> io.BytesIO:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    md_parts = ["# Extracted Document\n"]

    for idx, page in enumerate(doc):
        md_parts.append(f"\n---\n## Page {idx + 1}\n")
        blocks = page.get_text("dict").get("blocks", [])
        for b in blocks:
            if b.get("type") != 0:
                continue
            for line in b.get("lines", []):
                spans = line.get("spans", [])
                if not spans:
                    continue
                line_text = "".join(s.get("text", "") for s in spans).strip()
                if not line_text:
                    continue
                max_size = max((s.get("size", 11) for s in spans), default=11)
                if max_size >= 16:
                    md_parts.append(f"### {line_text}\n")
                else:
                    md_parts.append(f"{line_text}\n")

    doc.close()
    output = io.BytesIO("\n".join(md_parts).encode("utf-8"))
    output.seek(0)
    return output


def pdf_to_html_stream(pdf_bytes: bytes) -> io.BytesIO:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    html_pages = []

    for idx, page in enumerate(doc):
        raw_text = page.get_text("text").strip()
        paragraphs = [
            f"<p>{html.escape(p.strip())}</p>"
            for p in raw_text.split("\n\n")
            if p.strip()
        ]
        body_html = (
            "\n".join(paragraphs) if paragraphs else "<p><em>(Visual / Image Page)</em></p>"
        )
        html_pages.append(
            f'<section class="page"><div class="page-badge">PAGE {idx + 1}</div>{body_html}</section>'
        )

    doc.close()
    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>DocuForge HTML Export</title>
<style>
  body {{ font-family: system-ui, -apple-system, sans-serif; background: #F4F4F5; color: #18181B; margin: 0; padding: 32px 16px; line-height: 1.65; }}
  .container {{ max-width: 820px; margin: 0 auto; }}
  .page {{ background: #FFFFFF; border: 1px solid #E4E4E7; border-radius: 10px; padding: 36px; margin-bottom: 24px; box-shadow: 0 1px 3px rgba(0,0,0,0.04); }}
  .page-badge {{ font-family: monospace; font-size: 11px; color: #71717A; border-bottom: 1px solid #F4F4F5; padding-bottom: 8px; margin-bottom: 16px; }}
  p {{ margin: 0 0 14px 0; white-space: pre-wrap; }}
</style>
</head>
<body>
  <div class="container">
    {"".join(html_pages)}
  </div>
</body>
</html>"""
    output = io.BytesIO(full_html.encode("utf-8"))
    output.seek(0)
    return output


def pdf_to_txt_stream(pdf_bytes: bytes) -> io.BytesIO:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    txt_chunks = []
    for idx, page in enumerate(doc):
        txt_chunks.append(f"=== PAGE {idx + 1} ===\n{page.get_text('text').strip()}\n")
    doc.close()
    output = io.BytesIO("\n".join(txt_chunks).encode("utf-8"))
    output.seek(0)
    return output