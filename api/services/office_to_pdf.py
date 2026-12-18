import html
import io
import re

import fitz  # PyMuPDF
from PIL import Image


def render_html_story_to_pdf(
    html_content: str,
    archive: fitz.Archive | None = None,
    page_w: float = 595.0,
    page_h: float = 842.0,
) -> io.BytesIO:
    css = """
    body { font-family: sans-serif; font-size: 11pt; line-height: 1.5; color: #18181B; }
    h1 { font-size: 18pt; font-weight: bold; color: #09090B; margin-bottom: 8pt; }
    h2 { font-size: 14pt; font-weight: bold; color: #18181B; margin-top: 10pt; margin-bottom: 6pt; }
    h3 { font-size: 12pt; font-weight: bold; color: #27272A; margin-top: 8pt; margin-bottom: 4pt; }
    p { margin-top: 0; margin-bottom: 7pt; }
    table { width: 100%; border-collapse: collapse; margin-top: 8pt; margin-bottom: 12pt; font-size: 9.5pt; }
    th { background-color: #18181B; color: #FFFFFF; font-weight: bold; padding: 5pt; border: 1px solid #27272A; text-align: left; }
    td { padding: 5pt; border: 1px solid #D4D4D8; color: #27272A; }
    img { max-width: 480pt; height: auto; margin-top: 6pt; margin-bottom: 6pt; }
    """
    try:
        story = (
            fitz.Story(html=html_content, user_css=css, archive=archive)
            if archive
            else fitz.Story(html=html_content, user_css=css)
        )
        writer_buf = io.BytesIO()
        writer = fitz.DocumentWriter(writer_buf)
        mediabox = fitz.Rect(0, 0, page_w, page_h)
        where = mediabox + (38, 38, -38, -38)

        more = 1
        page_guard = 0
        while more and page_guard < 500:
            page_guard += 1
            device = writer.begin_page(mediabox)
            more, _ = story.place(where)
            story.draw(device)
            writer.end_page()
        writer.close()
        writer_buf.seek(0)
        return writer_buf
    except Exception:
        plain = re.sub(r"<[^>]+>", "", html_content)
        return txt_to_pdf_stream(plain.encode("utf-8", errors="ignore"))


def extract_legacy_binary_office_text(
    raw_bytes: bytes, title_label: str = "Legacy Office Document"
) -> io.BytesIO:
    utf16_matches = re.findall(b"(?:[\x20-\x7E\r\n\t]\x00){5,}", raw_bytes)
    extracted_blocks = []
    for m in utf16_matches:
        try:
            s = m.decode("utf-16le", errors="ignore").strip()
            if len(s) >= 4 and not any(
                kw in s
                for kw in (
                    "Root Entry",
                    "PowerPoint Document",
                    "WordDocument",
                    "SummaryInformation",
                    "Calibri",
                    "Arial",
                )
            ):
                extracted_blocks.append(s)
        except Exception:
            continue

    if len(extracted_blocks) < 5:
        ascii_matches = re.findall(b"[\x20-\x7E\r\n]{8,}", raw_bytes)
        for m in ascii_matches:
            s = m.decode("latin-1", errors="ignore").strip()
            if len(s) >= 8 and not any(
                kw in s for kw in ("Root Entry", "Microsoft", "xml", "theme", "Content_Types")
            ):
                extracted_blocks.append(s)

    html_parts = [f"<html><body><h1>{html.escape(title_label)}</h1>"]
    if extracted_blocks:
        for block in extracted_blocks[:800]:
            for line in block.splitlines():
                clean_line = line.strip()
                if len(clean_line) > 1:
                    html_parts.append(f"<p>{html.escape(clean_line)}</p>")
    else:
        html_parts.append("<p>No readable text stream found in binary file.</p>")

    html_parts.append("</body></html>")
    return render_html_story_to_pdf("\n".join(html_parts))


def docx_to_pdf_stream(docx_bytes: bytes) -> io.BytesIO:
    import docx

    if not docx_bytes.startswith(b"PK"):
        return extract_legacy_binary_office_text(docx_bytes, "Word Document (.DOC)")

    try:
        document = docx.Document(io.BytesIO(docx_bytes))
    except Exception:
        return extract_legacy_binary_office_text(docx_bytes, "Word Document")

    archive = fitz.Archive()
    html_parts = ["<html><body>"]

    rel_images = {}
    try:
        for rel_id, rel in document.part.rels.items():
            if "image" in rel.reltype:
                pil_img = Image.open(io.BytesIO(rel.target_part.blob))
                if pil_img.mode not in ("RGB", "RGBA"):
                    pil_img = pil_img.convert("RGB")
                buf = io.BytesIO()
                pil_img.save(buf, format="PNG")
                img_name = f"img_{rel_id}.png"
                archive.add(buf.getvalue(), img_name)
                rel_images[rel_id] = img_name
    except Exception:
        pass

    for para in document.paragraphs:
        para_xml = para._p.xml
        embedded_rids = re.findall(r'r:embed="([^"]+)"', para_xml)
        for rid in embedded_rids:
            if rid in rel_images:
                html_parts.append(f'<div><img src="{rel_images[rid]}" /></div>')

        run_html_list = []
        for run in para.runs:
            t = html.escape(run.text)
            if not t:
                continue
            if run.bold:
                t = f"<b>{t}</b>"
            if run.italic:
                t = f"<i>{t}</i>"
            if run.underline:
                t = f"<u>{t}</u>"
            try:
                if run.font and run.font.color and run.font.color.rgb:
                    hex_col = str(run.font.color.rgb)
                    t = f'<span style="color:#{hex_col};">{t}</span>'
            except Exception:
                pass
            run_html_list.append(t)

        para_inner = "".join(run_html_list).strip()
        if not para_inner:
            continue

        style_name = (para.style.name or "").lower() if para.style else ""
        if "heading 1" in style_name or "title" in style_name:
            html_parts.append(f"<h1>{para_inner}</h1>")
        elif "heading 2" in style_name:
            html_parts.append(f"<h2>{para_inner}</h2>")
        elif "heading" in style_name:
            html_parts.append(f"<h3>{para_inner}</h3>")
        elif "list" in style_name:
            html_parts.append(f"<p>• {para_inner}</p>")
        else:
            html_parts.append(f"<p>{para_inner}</p>")

    for table in document.tables:
        html_parts.append("<table>")
        for r_idx, row in enumerate(table.rows):
            html_parts.append("<tr>")
            tag = "th" if r_idx == 0 else "td"
            for cell in row.cells:
                cell_txt = html.escape(cell.text.strip())
                html_parts.append(f"<{tag}>{cell_txt}</{tag}>")
            html_parts.append("</tr>")
        html_parts.append("</table>")

    html_parts.append("</body></html>")
    return render_html_story_to_pdf("\n".join(html_parts), archive=archive)


def _get_pptx_rgb(color_fmt, default_rgb=None):
    try:
        if color_fmt and color_fmt.rgb:
            rgb_val = color_fmt.rgb
            return (rgb_val[0] / 255.0, rgb_val[1] / 255.0, rgb_val[2] / 255.0)
    except Exception:
        pass
    return default_rgb


def _render_pptx_shape_exact(
    page: fitz.Page,
    shape,
    scale_x: float,
    scale_y: float,
    slide_w: float,
    slide_h: float,
    offset_x: float = 0.0,
    offset_y: float = 0.0,
):
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    from pptx.enum.text import PP_ALIGN

    try:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            for sub in shape.shapes:
                _render_pptx_shape_exact(
                    page, sub, scale_x, scale_y, slide_w, slide_h, offset_x, offset_y
                )
            return
    except Exception:
        pass

    x0 = max(0.0, float(getattr(shape, "left", 0) or 0) * scale_x + offset_x)
    y0 = max(0.0, float(getattr(shape, "top", 0) or 0) * scale_y + offset_y)
    w = max(12.0, float(getattr(shape, "width", 0) or 0) * scale_x)
    h = max(12.0, float(getattr(shape, "height", 0) or 0) * scale_y)

    x1 = min(slide_w, x0 + w)
    y1 = min(slide_h, y0 + h)
    if x1 <= x0 + 2 or y1 <= y0 + 2:
        return
    rect = fitz.Rect(x0, y0, x1, y1)

    bg_rgb = None
    try:
        if hasattr(shape, "fill") and shape.fill.type == 1:
            bg_rgb = _get_pptx_rgb(shape.fill.fore_color)
            if bg_rgb:
                page.draw_rect(rect, color=bg_rgb, fill=bg_rgb)
    except Exception:
        pass

    try:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE or hasattr(shape, "image"):
            blob = shape.image.blob
            pil_img = Image.open(io.BytesIO(blob))
            if pil_img.mode not in ("RGB", "RGBA"):
                pil_img = pil_img.convert("RGB")
            img_buf = io.BytesIO()
            pil_img.save(img_buf, format="PNG")
            page.insert_image(rect, stream=img_buf.getvalue(), keep_proportion=False)
            return
    except Exception:
        pass

    try:
        if getattr(shape, "has_table", False):
            html_tbl = [
                "<html><body style='margin:0;padding:0;'><table style='width:100%;border-collapse:collapse;font-family:sans-serif;font-size:10pt;'>"
            ]
            for r_i, r in enumerate(shape.table.rows):
                html_tbl.append("<tr>")
                for c in r.cells:
                    cell_text = html.escape(c.text.strip())
                    bg = "#18181B" if r_i == 0 else "#FFFFFF"
                    fg = "#FFFFFF" if r_i == 0 else "#18181B"
                    fw = "bold" if r_i == 0 else "normal"
                    html_tbl.append(
                        f"<td style='background:{bg};color:{fg};font-weight:{fw};padding:4pt;border:1px solid #D4D4D8;'>{cell_text}</td>"
                    )
                html_tbl.append("</tr>")
            html_tbl.append("</table></body></html>")

            story = fitz.Story(html="".join(html_tbl))
            writer_buf = io.BytesIO()
            writer = fitz.DocumentWriter(writer_buf)
            mediabox = fitz.Rect(0, 0, slide_w, slide_h)
            device = writer.begin_page(mediabox)
            story.place(rect)
            story.draw(device)
            writer.end_page()
            writer.close()
            writer_buf.seek(0)

            tmp_pdf = fitz.open(stream=writer_buf.read(), filetype="pdf")
            page.show_pdf_page(mediabox, tmp_pdf, 0)
            tmp_pdf.close()
            return
    except Exception:
        pass

    try:
        if getattr(shape, "has_text_frame", False):
            tf = shape.text_frame
            if not tf.text.strip():
                return

            default_hex = "#18181B"
            if bg_rgb and (bg_rgb[0] + bg_rgb[1] + bg_rgb[2]) / 3.0 < 0.45:
                default_hex = "#FFFFFF"

            is_title_box = y0 < (slide_h * 0.18)
            p_html_list = []

            for p in tf.paragraphs:
                if not p.text.strip():
                    continue

                align_css = "left"
                if p.alignment == PP_ALIGN.CENTER:
                    align_css = "center"
                elif p.alignment == PP_ALIGN.RIGHT:
                    align_css = "right"

                runs_html = []
                max_pt = 22.0 if is_title_box else 13.5

                for run in p.runs:
                    rt = html.escape(run.text)
                    if not rt:
                        continue
                    try:
                        if run.font and run.font.size:
                            max_pt = max(8.0, min(44.0, float(run.font.size.pt) * 0.85))
                    except Exception:
                        pass

                    col_hex = default_hex
                    try:
                        if run.font and run.font.color and run.font.color.rgb:
                            col_hex = f"#{run.font.color.rgb}"
                    except Exception:
                        pass

                    if getattr(run.font, "bold", False) or is_title_box:
                        rt = f"<b>{rt}</b>"
                    if getattr(run.font, "italic", False):
                        rt = f"<i>{rt}</i>"

                    runs_html.append(
                        f'<span style="color:{col_hex};font-size:{max_pt:.1f}pt;">{rt}</span>'
                    )

                if not runs_html:
                    clean_p = html.escape(p.text.strip())
                    weight = "bold" if is_title_box else "normal"
                    runs_html.append(
                        f'<span style="color:{default_hex};font-size:{max_pt:.1f}pt;font-weight:{weight};">{clean_p}</span>'
                    )

                bullet_prefix = "• " if getattr(p, "level", 0) > 0 else ""
                p_html_list.append(
                    f'<p style="text-align:{align_css};margin-top:0;margin-bottom:4pt;line-height:1.25;">{bullet_prefix}{"".join(runs_html)}</p>'
                )

            if p_html_list:
                box_html = f"<html><body style='margin:0;padding:0;font-family:sans-serif;'>{''.join(p_html_list)}</body></html>"
                story = fitz.Story(html=box_html)
                writer_buf = io.BytesIO()
                writer = fitz.DocumentWriter(writer_buf)
                mediabox = fitz.Rect(0, 0, slide_w, slide_h)
                device = writer.begin_page(mediabox)
                place_rect = fitz.Rect(rect.x0, rect.y0, rect.x1, min(slide_h - 8, rect.y1 + 36))
                story.place(place_rect)
                story.draw(device)
                writer.end_page()
                writer.close()
                writer_buf.seek(0)

                tmp_pdf = fitz.open(stream=writer_buf.read(), filetype="pdf")
                page.show_pdf_page(mediabox, tmp_pdf, 0)
                tmp_pdf.close()
    except Exception:
        pass


def pptx_to_pdf_stream(pptx_bytes: bytes) -> io.BytesIO:
    from pptx import Presentation

    if not pptx_bytes.startswith(b"PK"):
        return extract_legacy_binary_office_text(pptx_bytes, "Presentation Slides (.PPT)")

    try:
        prs = Presentation(io.BytesIO(pptx_bytes))
    except Exception:
        return extract_legacy_binary_office_text(pptx_bytes, "Presentation Slides")

    pdf_doc = fitz.open()
    emu_w = float(prs.slide_width or 9144000)
    emu_h = float(prs.slide_height or 6858000)
    slide_w = emu_w / 12700.0
    slide_h = emu_h / 12700.0
    scale_x = slide_w / emu_w
    scale_y = slide_h / emu_h

    for slide in prs.slides:
        page = pdf_doc.new_page(width=slide_w, height=slide_h)

        bg_drawn = False
        try:
            if slide.background and slide.background.fill and slide.background.fill.type == 1:
                bg_col = _get_pptx_rgb(slide.background.fill.fore_color)
                if bg_col:
                    page.draw_rect(fitz.Rect(0, 0, slide_w, slide_h), color=bg_col, fill=bg_col)
                    bg_drawn = True
        except Exception:
            pass

        if not bg_drawn:
            page.draw_rect(fitz.Rect(0, 0, slide_w, slide_h), color=(1, 1, 1), fill=(1, 1, 1))

        for shape in slide.shapes:
            _render_pptx_shape_exact(page, shape, scale_x, scale_y, slide_w, slide_h)

    if len(pdf_doc) == 0:
        pdf_doc.new_page(width=slide_w, height=slide_h)

    output = io.BytesIO()
    pdf_doc.save(output, garbage=2, deflate=True)
    pdf_doc.close()
    output.seek(0)
    return output


def xlsx_to_pdf_stream(xlsx_bytes: bytes) -> io.BytesIO:
    import openpyxl

    if not xlsx_bytes.startswith(b"PK"):
        return extract_legacy_binary_office_text(xlsx_bytes, "Spreadsheet (.XLS)")

    try:
        wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True)
    except Exception:
        return extract_legacy_binary_office_text(xlsx_bytes, "Spreadsheet")

    html_parts = ["<html><body>"]
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        html_parts.append(f"<h2>Sheet: {html.escape(sheet_name)}</h2>")
        html_parts.append("<table>")

        rows = list(ws.iter_rows(values_only=True))
        non_empty_rows = [
            r for r in rows if any(cell is not None and str(cell).strip() != "" for cell in r)
        ]

        for r_idx, row in enumerate(non_empty_rows[:250]):
            html_parts.append("<tr>")
            tag = "th" if r_idx == 0 else "td"
            for cell in row[:15]:
                val = "" if cell is None else html.escape(str(cell))
                html_parts.append(f"<{tag}>{val}</{tag}>")
            html_parts.append("</tr>")

        html_parts.append("</table>")

    html_parts.append("</body></html>")
    return render_html_story_to_pdf("\n".join(html_parts), page_w=842.0, page_h=595.0)


def md_to_pdf_stream(md_bytes: bytes) -> io.BytesIO:
    text = md_bytes.decode("utf-8", errors="replace")
    html_lines = ["<html><body>"]

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("# "):
            html_lines.append(f"<h1>{html.escape(line[2:])}</h1>")
        elif line.startswith("## "):
            html_lines.append(f"<h2>{html.escape(line[3:])}</h2>")
        elif line.startswith("### "):
            html_lines.append(f"<h3>{html.escape(line[4:])}</h3>")
        elif line.startswith(("- ", "* ")):
            html_lines.append(f"<p>• {html.escape(line[2:])}</p>")
        else:
            html_lines.append(f"<p>{html.escape(line)}</p>")

    html_lines.append("</body></html>")
    return render_html_story_to_pdf("\n".join(html_lines))


def html_to_pdf_stream(html_bytes: bytes) -> io.BytesIO:
    raw_html = html_bytes.decode("utf-8", errors="replace")
    return render_html_story_to_pdf(raw_html)


def txt_to_pdf_stream(txt_bytes: bytes) -> io.BytesIO:
    text = txt_bytes.decode("utf-8", errors="replace")
    html_lines = ["<html><body>"]
    for line in text.splitlines():
        if line.strip():
            html_lines.append(f"<p>{html.escape(line)}</p>")
    html_lines.append("</body></html>")
    return render_html_story_to_pdf("\n".join(html_lines))