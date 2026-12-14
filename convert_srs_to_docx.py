import argparse
from pathlib import Path
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn

def set_cell_background(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)

def set_table_borders(table, color="CCCCCC", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def make_callout_box(doc, text_lines, title="NOTE", bg_hex="F8FAFC", border_hex="D97706"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)

    cell = tbl.cell(0, 0)
    set_cell_background(cell, bg_hex)
    set_cell_margins(cell, top=140, bottom=140, left=200, right=200)

    # Left border only
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_hex}"/>'
        f'<w:top w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(2)
    run_t = p.add_run(f"[{title}] ")
    run_t.bold = True
    run_t.font.name = "Calibri"
    run_t.font.size = Pt(10)
    run_t.font.color.rgb = RGBColor(180, 83, 9)

    for i, line in enumerate(text_lines):
        if i == 0:
            run = p.add_run(line)
        else:
            p2 = cell.add_paragraph()
            p2.paragraph_format.space_before = Pt(2)
            p2.paragraph_format.space_after = Pt(2)
            run = p2.add_run(line)
        run.font.name = "Calibri"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(55, 65, 81)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def make_code_box(doc, code_text, caption="DIAGRAM / CODE SPECIFICATION"):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tbl.columns[0].width = Inches(6.5)

    cell = tbl.cell(0, 0)
    set_cell_background(cell, "F1F5F9")
    set_cell_margins(cell, top=140, bottom=140, left=180, right=180)

    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:left w:val="single" w:sz="16" w:space="0" w:color="0284C7"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'<w:right w:val="single" w:sz="6" w:space="0" w:color="CBD5E1"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    run_c = p.add_run(f"📊 {caption}\n")
    run_c.bold = True
    run_c.font.name = "Segoe UI"
    run_c.font.size = Pt(9)
    run_c.font.color.rgb = RGBColor(2, 132, 199)

    run_body = p.add_run(code_text.strip())
    run_body.font.name = "Consolas"
    run_body.font.size = Pt(8.5)
    run_body.font.color.rgb = RGBColor(30, 41, 59)

    doc.add_paragraph().paragraph_format.space_after = Pt(4)

def parse_markdown_table(lines):
    # lines is a list of raw markdown table lines
    header_line = lines[0]
    headers = [c.strip() for c in header_line.split('|')[1:-1]]

    rows = []
    for line in lines[2:]:
        if not line.strip() or not line.strip().startswith('|'):
            continue
        cells = [c.strip() for c in line.split('|')[1:-1]]
        # Pad cells if needed
        while len(cells) < len(headers):
            cells.append("")
        rows.append(cells[:len(headers)])
    return headers, rows

def add_styled_table(doc, headers, rows):
    if not headers:
        return
    num_cols = len(headers)
    table = doc.add_table(rows=len(rows) + 1, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color="D1D5DB", sz="4")

    total_width = 6.5
    col_width = total_width / num_cols
    for i in range(num_cols):
        table.columns[i].width = Inches(col_width)

    # Header row
    hdr_cells = table.rows[0].cells
    for i, h in enumerate(headers):
        hdr_cells[i].width = Inches(col_width)
        set_cell_background(hdr_cells[i], "0F172A")
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=120, right=120)
        p = hdr_cells[i].paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(h)
        run.bold = True
        run.font.name = "Segoe UI"
        run.font.size = Pt(9.5)
        run.font.color.rgb = RGBColor(255, 255, 255)

    # Set header row repeat
    trPr = table.rows[0]._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    # Data rows
    for r_idx, row_data in enumerate(rows):
        row = table.rows[r_idx + 1]
        # Prevent row split across pages
        r_trPr = row._tr.get_or_add_trPr()
        r_trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

        bg_hex = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
        for c_idx, cell_value in enumerate(row_data):
            cell = row.cells[c_idx]
            cell.width = Inches(col_width)
            set_cell_background(cell, bg_hex)
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)

            # Format markdown bold in cell
            render_inline_markdown(p, cell_value, size_pt=9)

    doc.add_paragraph().paragraph_format.space_after = Pt(6)

def render_inline_markdown(paragraph, text, size_pt=10.5, default_color=RGBColor(31, 41, 55)):
    # Simple regex parser for `code`, **bold**, *italic*
    # Remove HTML <br> tags with newline
    text = text.replace("<br>", "\n").replace("<br/>", "\n").replace("<br />", "\n")
    tokens = re.split(r'(\*\*.*?\*\*|\*.*?\*|`.*?`)', text)

    for token in tokens:
        if not token:
            continue
        if token.startswith("**") and token.endswith("**"):
            run = paragraph.add_run(token[2:-2])
            run.bold = True
            run.font.name = "Calibri"
            run.font.size = Pt(size_pt)
            run.font.color.rgb = default_color
        elif token.startswith("*") and token.endswith("*"):
            run = paragraph.add_run(token[1:-1])
            run.italic = True
            run.font.name = "Calibri"
            run.font.size = Pt(size_pt)
            run.font.color.rgb = default_color
        elif token.startswith("`") and token.endswith("`"):
            run = paragraph.add_run(token[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt(size_pt - 1)
            run.font.color.rgb = RGBColor(194, 65, 12) # Rust/Orange
        else:
            run = paragraph.add_run(token)
            run.font.name = "Calibri"
            run.font.size = Pt(size_pt)
            run.font.color.rgb = default_color

def convert_md_to_docx(md_path, docx_path):
    print(f"Reading markdown from: {md_path}")
    with open(md_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    doc = Document()

    # Set standard 1-inch margins
    sections = doc.sections
    for section in sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)

    i = 0
    total_lines = len(lines)

    while i < total_lines:
        line = lines[i].rstrip('\r\n')
        s_line = line.strip()

        # 1. Blank line
        if not s_line:
            i += 1
            continue

        # 2. Horizontal divider
        if s_line in ['---', '***', '___']:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            p_border = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="E2E8F0"/></w:pBdr>')
            p._p.get_or_add_pPr().append(p_border)
            i += 1
            continue

        # 3. Headings
        if s_line.startswith("# ") and not s_line.startswith("## "):
            heading_text = s_line[2:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(16)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(heading_text)
            run.bold = True
            run.font.name = "Segoe UI"
            run.font.size = Pt(20)
            run.font.color.rgb = RGBColor(15, 23, 42) # Slate 900
            i += 1
            continue

        if s_line.startswith("## "):
            heading_text = s_line[3:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(heading_text)
            run.bold = True
            run.font.name = "Segoe UI"
            run.font.size = Pt(14.5)
            run.font.color.rgb = RGBColor(2, 132, 199) # Sky 600
            i += 1
            continue

        if s_line.startswith("### "):
            heading_text = s_line[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(heading_text)
            run.bold = True
            run.font.name = "Segoe UI"
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(51, 65, 85) # Slate 700
            i += 1
            continue

        # 4. Blockquotes / Alerts (> [!NOTE] or > [!WARNING])
        if s_line.startswith(">"):
            alert_lines = []
            alert_type = "NOTE"
            alert_border = "D97706"
            while i < total_lines and lines[i].strip().startswith(">"):
                clean = lines[i].strip()[1:].strip()
                if clean.startswith("[!NOTE]"):
                    alert_type = "NOTE"
                    alert_border = "0284C7" # Blue
                    clean = clean[7:].strip()
                elif clean.startswith("[!WARNING]"):
                    alert_type = "WARNING"
                    alert_border = "DC2626" # Red
                    clean = clean[10:].strip()
                elif clean.startswith("[!TIP]"):
                    alert_type = "TIP"
                    alert_border = "16A34A" # Green
                    clean = clean[6:].strip()
                if clean:
                    alert_lines.append(clean)
                i += 1
            make_callout_box(doc, alert_lines, title=alert_type, border_hex=alert_border)
            continue

        # 5. Code blocks or Mermaid blocks
        if s_line.startswith("```"):
            block_tag = s_line[3:].strip()
            code_lines = []
            i += 1
            while i < total_lines and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i].rstrip('\r\n'))
                i += 1
            if i < total_lines and lines[i].strip().startswith("```"):
                i += 1 # skip closing

            caption = "MERMAID DIAGRAM ARCHITECTURE" if "mermaid" in block_tag else f"CODE SPECIFICATION ({block_tag or 'TEXT'})"
            make_code_box(doc, "\n".join(code_lines), caption=caption)
            continue

        # 6. Tables
        if s_line.startswith("|") and s_line.endswith("|"):
            tbl_lines = []
            while i < total_lines and lines[i].strip().startswith("|") and lines[i].strip().endswith("|"):
                tbl_lines.append(lines[i].strip())
                i += 1
            if len(tbl_lines) >= 2:
                headers, rows = parse_markdown_table(tbl_lines)
                add_styled_table(doc, headers, rows)
            continue

        # 7. Unordered list (- or *)
        if re.match(r'^[\*\-]\s+', s_line):
            list_text = re.sub(r'^[\*\-]\s+', '', s_line)
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            render_inline_markdown(p, list_text, size_pt=10.5)
            i += 1
            continue

        # 8. Numbered list (1., 2., etc.)
        if re.match(r'^\d+\.\s+', s_line):
            num_text = re.sub(r'^\d+\.\s+', '', s_line)
            p = doc.add_paragraph(style='List Number')
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            render_inline_markdown(p, num_text, size_pt=10.5)
            i += 1
            continue

        # 9. Math blocks ($$...$$)
        if s_line.startswith("$$") and s_line.endswith("$$") and len(s_line) > 2:
            formula = s_line[2:-2].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(f"📐  {formula}")
            run.font.name = "Cambria Math"
            run.italic = True
            run.font.size = Pt(11)
            run.font.color.rgb = RGBColor(15, 23, 42)
            i += 1
            continue

        # 10. Standard Paragraph
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.15
        render_inline_markdown(p, s_line, size_pt=10.5)
        i += 1

    print(f"Saving Word document to: {docx_path}")
    doc.save(docx_path)
    print("Document successfully created!")

if __name__ == '__main__':
    default_source = Path(__file__).resolve().parent / "docs" / "SRS_Zone_Sport_Center.md"
    parser = argparse.ArgumentParser(description="Convert the SRS Markdown to a Word document.")
    parser.add_argument("source", type=Path, nargs="?", default=default_source)
    parser.add_argument("output", type=Path, nargs="?")
    args = parser.parse_args()
    output = args.output or args.source.with_suffix(".docx")
    if args.source.resolve() == output.resolve():
        parser.error("Use a different path for the output document.")
    convert_md_to_docx(args.source, output)
