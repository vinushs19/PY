import openpyxl
from pathlib import Path
from typing import List, Dict, Any

def parse_excel(file_path: Path) -> List[Dict[str, Any]]:
    """
    Parse an Excel spreadsheet (.xlsx, .xlsm).
    Extracts each sheet into structured tabular representation.
    """
    sections = []
    wb = openpyxl.load_workbook(str(file_path), data_only=True)
    
    for sheet_name in wb.sheetnames:
        sheet = wb[sheet_name]
        rows = list(sheet.iter_rows(values_only=True))
        
        if not rows:
            continue
            
        # Filter out empty rows
        non_empty_rows = [row for row in rows if any(cell is not None and str(cell).strip() != "" for cell in row)]
        if not non_empty_rows:
            continue
            
        # Treat first non-empty row as headers
        header_row = non_empty_rows[0]
        headers = [str(h).strip() if h is not None else f"Column_{i+1}" for i, h in enumerate(header_row)]
        
        # Build tabular content in readable blocks
        sheet_lines = [f"=== Sheet: {sheet_name} (Total Rows: {len(non_empty_rows)-1}) ==="]
        
        # Build Markdown table header
        md_header = "| " + " | ".join(headers) + " |"
        md_separator = "| " + " | ".join(["---"] * len(headers)) + " |"
        sheet_lines.append(md_header)
        sheet_lines.append(md_separator)
        
        row_descriptions = []
        for r_idx, row in enumerate(non_empty_rows[1:], start=1):
            row_vals = [str(c).strip() if c is not None else "" for c in row]
            # Pad row if shorter than headers
            if len(row_vals) < len(headers):
                row_vals.extend([""] * (len(headers) - len(row_vals)))
            else:
                row_vals = row_vals[:len(headers)]
                
            md_row = "| " + " | ".join(row_vals) + " |"
            sheet_lines.append(md_row)
            
            # Also create key-value representation for high semantic clarity
            kv_pairs = [f"{headers[i]}: {row_vals[i]}" for i in range(len(headers)) if row_vals[i]]
            if kv_pairs:
                row_descriptions.append(f"Row {r_idx}: " + ", ".join(kv_pairs))
                
        # Combine markdown representation and row-level details
        full_text = "\n".join(sheet_lines)
        if row_descriptions:
            full_text += "\n\nRow Summary:\n" + "\n".join(row_descriptions[:100]) # top 100 rows per chunk
            
        sections.append({
            "text": full_text,
            "section": f"Sheet: {sheet_name}",
            "metadata": {
                "sheet": sheet_name,
                "rows_count": len(non_empty_rows) - 1,
                "columns": headers,
                "type": "excel_sheet"
            }
        })
        
    wb.close()
    return sections
