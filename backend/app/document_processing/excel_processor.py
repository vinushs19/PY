import pandas as pd
from pathlib import Path
from typing import List, Dict, Any, Tuple

def extract_excel_content(file_path: Path) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Extract spreadsheets (.xlsx, .xls, .csv) with structural metadata:
    - Sheet names
    - Column headers & data types
    - Row count & non-null statistics
    - Markdown table representations with row coordinates
    """
    ext = file_path.suffix.lower()
    sheets_dict = {}

    if ext == ".csv":
        df = pd.read_csv(str(file_path))
        sheets_dict["Sheet1"] = df
    else:
        # Excel with multiple sheets
        excel_file = pd.ExcelFile(str(file_path))
        for sheet_name in excel_file.sheet_names:
            sheets_dict[sheet_name] = excel_file.parse(sheet_name)

    sections_data = []
    total_rows = 0
    sheets_summary = {}

    for sheet_name, df in sheets_dict.items():
        # Replace NaN with empty string for clean display
        df_clean = df.fillna("")
        num_rows, num_cols = df_clean.shape
        total_rows += num_rows
        col_names = [str(c) for c in df_clean.columns]
        
        # Summary metadata for spreadsheet service
        dtypes_info = {str(col): str(dtype) for col, dtype in df.dtypes.items()}
        sheets_summary[sheet_name] = {
            "row_count": num_rows,
            "column_count": num_cols,
            "columns": col_names,
            "data_types": dtypes_info
        }

        # 1. Structural schema block
        schema_text = (
            f"=== SPREADSHEET SHEET: '{sheet_name}' ===\n"
            f"Dimensions: {num_rows} rows x {num_cols} columns\n"
            f"Columns: {', '.join(col_names)}\n"
            f"Column Data Types: {', '.join(f'{k} ({v})' for k, v in dtypes_info.items())}\n"
        )

        # 2. Descriptive statistics for numeric columns
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        if numeric_cols:
            stats = df[numeric_cols].describe().round(2).to_dict()
            schema_text += f"Numeric Columns Summary: {numeric_cols}\n"

        sections_data.append({
            "text": schema_text,
            "page_number": None,
            "section_name": f"Sheet Schema: {sheet_name}",
            "metadata": {
                "sheet_name": sheet_name,
                "section_name": f"Schema of {sheet_name}",
                "source_location": f"Sheet: {sheet_name} (Schema)",
                "is_schema": True
            }
        })

        # 3. Data rows in structured markdown chunks (e.g. 50 rows per batch)
        batch_size = 50
        for start_idx in range(0, num_rows, batch_size):
            end_idx = min(start_idx + batch_size, num_rows)
            batch_df = df_clean.iloc[start_idx:end_idx]
            
            try:
                md_table = batch_df.to_markdown(index=True)
            except Exception:
                # Safe markdown table fallback
                headers = [str(c) for c in batch_df.columns]
                lines = ["| Index | " + " | ".join(headers) + " |", "| --- | " + " | ".join(["---"] * len(headers)) + " |"]
                for row_idx, r in batch_df.iterrows():
                    row_strs = [str(v) for v in r.values]
                    lines.append(f"| {row_idx} | " + " | ".join(row_strs) + " |")
                md_table = "\n".join(lines)
                
            batch_text = (
                f"### Sheet: {sheet_name} (Rows {start_idx + 1} to {end_idx})\n\n"
                f"{md_table}"
            )

            sections_data.append({
                "text": batch_text,
                "page_number": None,
                "section_name": f"Sheet: {sheet_name} [Rows {start_idx + 1}-{end_idx}]",
                "metadata": {
                    "sheet_name": sheet_name,
                    "section_name": f"Rows {start_idx + 1} to {end_idx}",
                    "source_location": f"Sheet: {sheet_name}, Rows {start_idx + 1}-{end_idx}",
                    "row_range": f"{start_idx + 1}-{end_idx}"
                }
            })

    summary_metadata = {
        "sheet_count": len(sheets_dict),
        "total_rows": total_rows,
        "sheets": sheets_summary
    }

    return sections_data, summary_metadata
