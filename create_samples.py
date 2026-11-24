import fitz
import docx
import openpyxl
import csv
from pathlib import Path

sample_dir = Path("sample_documents")
sample_dir.mkdir(exist_ok=True)

# 1. Create Sample PDF
pdf_path = sample_dir / "Company_HR_Policy_2026.pdf"
doc = fitz.open()

# Page 1
p1 = doc.new_page()
p1.insert_text((50, 72), "GLOBAL TECH ENTERPRISES - HR POLICIES & BENEFITS 2026", fontsize=14)
p1.insert_text((50, 110), "1. Working Hours and Remote Work Policy:\nEmployees are expected to work 40 hours per week. Flexible working hours are allowed between 8:00 AM and 6:00 PM. Remote work is permitted up to 3 days per week with manager approval.", fontsize=11)
p1.insert_text((50, 180), "2. Leave Entitlements:\nAll full-time employees receive 24 days of paid annual leave, 12 days of sick leave, and 5 personal days. Untaken annual leave up to 10 days can be rolled over to the following calendar year.", fontsize=11)
p1.insert_text((50, 250), "3. Health and Wellness Allowance:\nThe company provides a $1,500 annual wellness stipend for gym memberships, mental health support, ergonomic home office setups, and health insurance co-pays.", fontsize=11)

# Page 2
p2 = doc.new_page()
p2.insert_text((50, 72), "4. Learning & Development Budget:\nEvery team member is entitled to a $2,500 annual education grant for certifications, professional courses, and industry conferences.", fontsize=11)
p2.insert_text((50, 140), "5. Performance Review & Bonus:\nAnnual performance reviews occur every November. Performance bonuses range from 10% to 25% of annual base salary based on individual OKR achievements.", fontsize=11)
doc.save(str(pdf_path))
doc.close()
print(f"Created: {pdf_path}")

# 2. Create Sample Excel Spreadsheet
xlsx_path = sample_dir / "Q3_Financial_Performance.xlsx"
wb = openpyxl.Workbook()

# Sheet 1: Revenue
ws1 = wb.active
ws1.title = "Revenue_by_Region"
ws1.append(["Region", "Product_Line", "Q1_Actual", "Q2_Actual", "Q3_Actual", "Growth_YoY"])
ws1.append(["North America", "Cloud Software", 1250000, 1420000, 1680000, "18.5%"])
ws1.append(["North America", "Consulting", 450000, 480000, 510000, "8.2%"])
ws1.append(["Europe", "Cloud Software", 890000, 950000, 1120000, "15.1%"])
ws1.append(["Asia Pacific", "Cloud Software", 620000, 710000, 890000, "24.0%"])
ws1.append(["Latin America", "Cloud Software", 210000, 230000, 275000, "12.3%"])

# Sheet 2: Expenses
ws2 = wb.create_sheet(title="Operational_Expenses")
ws2.append(["Expense_Category", "Monthly_Budget", "Q3_Total", "Department_Lead"])
ws2.append(["R&D and Engineering", 320000, 960000, "Dr. Sarah Chen"])
ws2.append(["Sales & Marketing", 210000, 630000, "Marcus Brody"])
ws2.append(["Cloud Infrastructure", 140000, 420000, "David Kim"])
ws2.append(["HR & Administration", 65000, 195000, "Elena Rostova"])

wb.save(str(xlsx_path))
print(f"Created: {xlsx_path}")

# 3. Create Sample Word Document
docx_path = sample_dir / "Project_Titan_Specification.docx"
wdoc = docx.Document()
wdoc.add_heading("Project Titan: Next-Generation AI Pipeline", level=1)
wdoc.add_paragraph("Author: Chief Architect\nVersion: 2.4\nStatus: Approved")

wdoc.add_heading("Executive Summary", level=2)
wdoc.add_paragraph("Project Titan aims to modernize our internal knowledge processing infrastructure by deploying a local-first RAG retrieval pipeline with zero external database dependencies.")

wdoc.add_heading("Key Milestones and Deadlines", level=2)
wdoc.add_paragraph("1. Alpha Prototype: Completed on September 15, 2026.\n2. Beta Testing: Scheduled for December 10, 2026.\n3. Production Rollout: Slated for February 1, 2027.")

wdoc.add_heading("Core Technical Requirements", level=2)
wdoc.add_paragraph("The system must maintain an end-to-end query latency under 1.5 seconds, achieve 99.9% uptime, and support simultaneous ingestion of PDF, Excel, and Word files.")

table = wdoc.add_table(rows=1, cols=3)
hdr_cells = table.rows[0].cells
hdr_cells[0].text = "Component"
hdr_cells[1].text = "Technology"
hdr_cells[2].text = "Status"

row1 = table.add_row().cells
row1[0].text = "Database"
row1[1].text = "Inbuilt SQLite + FTS5"
row1[2].text = "Production Ready"

row2 = table.add_row().cells
row2[0].text = "AI Model"
row2[1].text = "Google Gemini 2.5 Flash"
row2[2].text = "Integrated"

wdoc.save(str(docx_path))
print(f"Created: {docx_path}")

# 4. Create Sample CSV
csv_path = sample_dir / "Customer_Accounts.csv"
with open(csv_path, mode="w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["CustomerID", "AccountName", "Tier", "AnnualContractValue", "RenewalDate"])
    writer.writerow(["CUST-101", "Acme Corporation", "Enterprise", "$120,000", "2027-03-31"])
    writer.writerow(["CUST-102", "InnoTech Labs", "Professional", "$45,000", "2026-12-15"])
    writer.writerow(["CUST-103", "Starlight Media", "Enterprise", "$95,000", "2027-01-20"])
    writer.writerow(["CUST-104", "Vanguard Health", "Government", "$210,000", "2027-06-30"])
print(f"Created: {csv_path}")
