import re
import pandas as pd
from pathlib import Path
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from app.database.models import Document
from app.ai.gemini_service import gemini_service

class SpreadsheetService:
    def get_spreadsheet_documents(self, db: Session) -> List[Document]:
        """Find all uploaded spreadsheet documents (csv, xlsx, xls)."""
        return db.query(Document).filter(
            Document.file_type.in_(["xlsx", "xls", "csv"]),
            Document.processing_status == "completed"
        ).all()

    def load_dataframe(self, doc: Document) -> Dict[str, pd.DataFrame]:
        """Load spreadsheet file into a dictionary of {sheet_name: DataFrame}."""
        p = Path(doc.file_path)
        if not p.exists():
            return {}

        sheets = {}
        if doc.file_type == "csv":
            sheets["Sheet1"] = pd.read_csv(str(p))
        else:
            excel = pd.ExcelFile(str(p))
            for name in excel.sheet_names:
                sheets[name] = excel.parse(name)
        return sheets

    def safe_analyze(self, query: str, db: Session) -> Optional[Dict[str, Any]]:
        """
        Analyze spreadsheet datasets deterministically using Pandas.
        Calculates exact sums, averages, counts, max/min, groupbys, and missing values.
        """
        spreadsheets = self.get_spreadsheet_documents(db)
        if not spreadsheets:
            return None

        # Inspect all spreadsheets and sheets
        all_datasets = {}
        for doc in spreadsheets:
            dfs = self.load_dataframe(doc)
            for sname, df in dfs.items():
                dataset_key = f"{doc.filename} [{sname}]"
                all_datasets[dataset_key] = {
                    "document": doc,
                    "sheet_name": sname,
                    "df": df
                }

        if not all_datasets:
            return None

        # Find best matching dataset based on query mentions or default to first
        selected_key = list(all_datasets.keys())[0]
        for key in all_datasets:
            # If doc name mentioned in query
            doc_name = all_datasets[key]["document"].filename.lower()
            if any(part in query.lower() for part in doc_name.split(".")[0].split("_") if len(part) > 2):
                selected_key = key
                break

        chosen = all_datasets[selected_key]
        df = chosen["df"].copy()
        doc = chosen["document"]
        sheet_name = chosen["sheet_name"]

        # Clean column names for matching
        clean_cols = {str(c).lower().strip(): c for c in df.columns}
        q_lower = query.lower()

        analysis_result = {
            "dataset": selected_key,
            "filename": doc.filename,
            "sheet_name": sheet_name,
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns": [str(c) for c in df.columns],
            "computed_insights": []
        }

        # 1. Row / Column dimension question
        if any(w in q_lower for w in ["how many rows", "row count", "how many columns", "dimensions", "dataset size"]):
            analysis_result["computed_insights"].append(
                f"The dataset '{selected_key}' contains exactly **{len(df)} rows** and **{len(df.columns)} columns**."
            )

        # 2. Column names question
        if any(w in q_lower for w in ["what are the columns", "column names", "list of columns"]):
            cols_formatted = ", ".join(f"`{c}`" for c in df.columns)
            analysis_result["computed_insights"].append(
                f"Columns in '{selected_key}': {cols_formatted}."
            )

        # 3. Missing values analysis
        if any(w in q_lower for w in ["missing value", "null", "empty cell", "nan"]):
            null_counts = df.isna().sum().to_dict()
            total_nulls = sum(null_counts.values())
            null_summary = [f"`{k}`: {v} missing" for k, v in null_counts.items() if v > 0]
            if null_summary:
                analysis_result["computed_insights"].append(
                    f"Found {total_nulls} missing values across columns: {', '.join(null_summary)}."
                )
            else:
                analysis_result["computed_insights"].append("No missing or null values found in this dataset.")

        # 4. Duplicate rows
        if any(w in q_lower for w in ["duplicate", "repeated rows"]):
            dup_count = int(df.duplicated().sum())
            analysis_result["computed_insights"].append(
                f"Duplicate rows detected: **{dup_count}** duplicate record(s)."
            )

        # 5. Check for Numeric aggregations (Sum, Average, Max, Min)
        numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
        
        # Identify if any numeric column is explicitly targeted
        target_numeric_col = None
        for col_lower, orig_col in clean_cols.items():
            if orig_col in numeric_cols and col_lower in q_lower:
                target_numeric_col = orig_col
                break

        # If no specific col found, check for keyword like 'sales', 'revenue', 'salary', 'price', 'amount', 'total'
        if not target_numeric_col and numeric_cols:
            for n_col in numeric_cols:
                n_lower = str(n_col).lower()
                if any(k in n_lower for k in ["sale", "rev", "budget", "cost", "price", "amount", "val", "actual", "total"]):
                    target_numeric_col = n_col
                    break
            if not target_numeric_col:
                target_numeric_col = numeric_cols[0]

        if target_numeric_col:
            # Total / Sum calculation
            if any(w in q_lower for w in ["total", "sum", "overall", "aggregate"]):
                total_val = df[target_numeric_col].sum()
                analysis_result["computed_insights"].append(
                    f"Calculated Total for `{target_numeric_col}`: **{total_val:,.2f}**"
                )

            # Average / Mean calculation
            if any(w in q_lower for w in ["average", "mean", "avg"]):
                avg_val = df[target_numeric_col].mean()
                analysis_result["computed_insights"].append(
                    f"Calculated Average for `{target_numeric_col}`: **{avg_val:,.2f}**"
                )

            # Max / Highest calculation
            if any(w in q_lower for w in ["highest", "maximum", "max", "top", "greatest", "most"]):
                max_idx = df[target_numeric_col].idxmax()
                max_row = df.loc[max_idx].to_dict()
                analysis_result["computed_insights"].append(
                    f"Highest `{target_numeric_col}` is **{df[target_numeric_col].max():,.2f}** (Row details: {max_row})."
                )

            # Min / Lowest calculation
            if any(w in q_lower for w in ["lowest", "minimum", "min", "bottom", "least"]):
                min_idx = df[target_numeric_col].idxmin()
                min_row = df.loc[min_idx].to_dict()
                analysis_result["computed_insights"].append(
                    f"Lowest `{target_numeric_col}` is **{df[target_numeric_col].min():,.2f}** (Row details: {min_row})."
                )

        # 6. GroupBy Category comparisons (e.g. sales by city / product / region)
        cat_cols = df.select_dtypes(include=['object', 'string']).columns.tolist()
        group_col = None
        for c in cat_cols:
            if c.lower() in q_lower or any(part in q_lower for part in c.lower().split("_")):
                group_col = c
                break

        if group_col and target_numeric_col and any(w in q_lower for w in ["by", "each", "per", "compare", "breakdown"]):
            grouped = df.groupby(group_col)[target_numeric_col].sum().sort_values(ascending=False)
            breakdown_lines = [f"- **{k}**: {v:,.2f}" for k, v in grouped.items()]
            analysis_result["computed_insights"].append(
                f"Breakdown of `{target_numeric_col}` by `{group_col}`:\n" + "\n".join(breakdown_lines[:10])
            )

        # If general summary requested
        if not analysis_result["computed_insights"] or any(w in q_lower for w in ["summarize", "overview", "describe", "statistical insight"]):
            desc = df.describe().round(2).to_dict()
            analysis_result["statistical_overview"] = desc
            analysis_result["computed_insights"].append(
                f"Statistical overview computed across {len(df)} rows and {len(df.columns)} columns."
            )

        return analysis_result

spreadsheet_service = SpreadsheetService()
