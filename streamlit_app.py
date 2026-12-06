import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from io import BytesIO
from datetime import date
import datetime
import math
import io
import re
import numpy as np
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import base64
from num2words import num2words
from weasyprint import HTML


# # ======================================================
# # Page & Google Configuration
# # ======================================================
# st.set_page_config(page_title="GIRRAJ PACKAGING", layout="wide")

# SCOPES = [
#     "https://www.googleapis.com/auth/spreadsheets",
#     "https://www.googleapis.com/auth/drive"
# ]

# # Paste the Web App URL from your standalone TDS Google Apps Script deployment
# WEB_APP_URL = "https://script.google.com/macros/s/AKfycbzLt-UvqQ6h3ObO_OkXzob92lWfZ4VnkjN5zhcbl6zxGKCgzy_8i8HI23gCGz_IXadZjA/exec"
# SPREADSHEET_ID = "1PCJ3BWAj6Wz1N-55XpuWltvfvYd7KD1q194D3N7MzIg"
# WORKSHEET_NAME = "Tds_file"

# COLUMNS = [
#     "Financial Year",
#     "Month",
#     "Payment Date",
#     "Cheque No",
#     "Bill Amount",
#     "TDS",
#     "Net Amount",
#     "Payee",
#     "Category",
#     "Remark",
#     "Invoice No",
#     "Cheque Image",
#     "Invoice PDF",
#     "Signed Paid Invoice"
# ]

# # ======================================================
# # Payee Master Details & Bill To
# # ======================================================
# PAYEE_DETAILS = {
#     "PILU MRIDHA": {
#         "address_header": "Pillu Mridha<br>Girraj Packaging, Moina Godi<br>Kolkata -700125",
#         "pan": "ALUPS2276D",
#         "bank_acc": "06210110134337",
#         "ifsc_branch": "UCBA0000621 & Rishra",
#         "theme_color": "#B3E5FC"
#     },
#     "TOTAN SARKAR": {
#         "address_header": "Totan Sarkar<br>Dharmpur, Ballavpur, Gaighata,<br>North 24 Parganas, West Bengal 743245",
#         "pan": "BPPPS1234E",
#         "bank_acc": "06210110199999",
#         "ifsc_branch": "UCBA0000621 & Rishra",
#         "theme_color": "#C8E6C9"
#     },
#     "DEBABRATA BISWAS": {
#         "address_header": "Debabrata Biswas<br>Girraj Packaging, Moina Godi<br>Kolkata -700125",
#         "pan": "CQWPB5678F",
#         "bank_acc": "06210110188888",
#         "ifsc_branch": "UCBA0000621 & Rishra",
#         "theme_color": "#D6A2AD"
#     }
# }

# BILL_TO = """
# Girraj Packaging<br>
# MAYNAGODI NOAPARA BARASAT<br>
# KOLKATA-700125<br>
# WEST BENGAL
# """

# # ======================================================
# # Google Sheets Connector
# # ======================================================
# @st.cache_resource
# def connect_sheet():
#     creds = Credentials.from_service_account_info(
#         st.secrets["gcp_service_account"],
#         scopes=SCOPES
#     )
#     client = gspread.authorize(creds)
#     return client.open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET_NAME)

# sheet = connect_sheet()

# # ======================================================
# # Helper Functions
# # ======================================================
# def get_financial_year(payment_date):
#     year = payment_date.year
#     if payment_date.month >= 4:
#         return f"{year}-{year + 1}"
#     return f"{year - 1}-{year}"

# def get_initials(name):
#     return "".join([w[0] for w in name.split() if w]).upper()

# def format_fy(fy_string):
#     parts = str(fy_string).split('-')
#     return f"{parts[0][-2:]}-{parts[1][-2:]}" if len(parts) == 2 else fy_string

# def get_next_invoice_sequence(df_existing, payee_upper):
#     if df_existing.empty or "Payee" not in df_existing.columns:
#         return "01"
#     payee_rows = df_existing[df_existing["Payee"].astype(str).str.strip().str.upper() == payee_upper]
#     next_seq = len(payee_rows) + 1
#     return f"{next_seq:02d}"

# def convert_amount_to_words(amount):
#     words = num2words(int(round(amount)), lang='en_IN').title().replace(',', '')
#     return f"{words} Only"

# def compress_file_for_upload(file_bytes, mime_type, max_dim=1400, quality=80):
#     """Compresses image uploads to lightweight JPEG; leaves PDFs intact."""
#     if "pdf" in mime_type.lower():
#         return file_bytes, "application/pdf", ".pdf"
#     try:
#         img = Image.open(BytesIO(file_bytes))
#         if img.mode in ("RGBA", "P"):
#             img = img.convert("RGB")
#         img.thumbnail((max_dim, max_dim))
#         out = BytesIO()
#         img.save(out, format="JPEG", quality=quality, optimize=True)
#         return out.getvalue(), "image/jpeg", ".jpg"
#     except Exception:
#         return file_bytes, mime_type, ".png"

# def get_cheque_preview_base64(file_bytes, mime_type):
#     """Converts either an image or the first page of a PDF into a JPEG Base64 data URI for the invoice."""
#     try:
#         if "pdf" in mime_type.lower():
#             doc = fitz.open(stream=file_bytes, filetype="pdf")
#             if len(doc) > 0:
#                 pix = doc[0].get_pixmap(dpi=150)
#                 img = Image.open(BytesIO(pix.tobytes("png"))).convert("RGB")
#                 img.thumbnail((1200, 1200))
#                 out = BytesIO()
#                 img.save(out, format="JPEG", quality=80)
#                 b64 = base64.b64encode(out.getvalue()).decode("utf-8")
#                 return f"data:image/jpeg;base64,{b64}"
#         else:
#             b64 = base64.b64encode(file_bytes).decode("utf-8")
#             return f"data:{mime_type};base64,{b64}"
#     except Exception:
#         pass
#     return ""

# def generate_tds_invoice_pdf_from_row(row_dict, cheque_bytes, cheque_mime):
#     """Generates the Landscape A4 PDF invoice from an existing sheet row + uploaded cheque file."""
#     payee_upper = str(row_dict["Payee"]).strip().upper()
#     inv_number = str(row_dict["Invoice No"]).strip()
    
#     pay_dt = row_dict["Payment Date"]
#     if isinstance(pay_dt, str):
#         try:
#             pay_dt = datetime.strptime(pay_dt.strip(), "%d/%m/%Y")
#         except ValueError:
#             pay_dt = datetime.today()
#     elif pd.isna(pay_dt):
#         pay_dt = datetime.today()

#     inv_date_str = pay_dt.strftime('%d.%m.%Y')
#     year_str = pay_dt.strftime('%Y')
#     month_str = str(row_dict["Month"]).strip().capitalize()
#     seq_part = inv_number.split("/")[2] if len(inv_number.split("/")) >= 3 else "01"

#     cheque_data_uri = get_cheque_preview_base64(cheque_bytes, cheque_mime)
#     if cheque_data_uri:
#         cheque_html = f'<img src="{cheque_data_uri}" class="cheque-img" alt="Cheque Copy"/>'
#     else:
#         cheque_html = '<div class="no-cheque-box">No Cheque Image Preview Available</div>'

#     amount = float(row_dict["Bill Amount"])
#     amount_str = f"{amount:,.2f}"
#     amount_words = convert_amount_to_words(amount)
#     category = str(row_dict["Category"]).strip().capitalize()
#     description = f"{category} fees"

#     tds = float(row_dict["TDS"])
#     tds_str = f"{tds:,.2f}"

#     net_amount = float(row_dict["Net Amount"])
#     net_amount_str = f"{net_amount:,.2f}"
#     net_amount_words = convert_amount_to_words(net_amount)

#     cheque_no_str = str(row_dict["Cheque No"]).strip()
#     details = PAYEE_DETAILS.get(payee_upper, PAYEE_DETAILS["PILU MRIDHA"])
#     theme_color = details.get("theme_color", "#B3E5FC")

#     html_content = f"""
#     <!DOCTYPE html>
#     <html>
#     <head>
#         <meta charset="utf-8">
#         <style>
#             @page {{
#                 size: A4 landscape;
#                 margin: 8mm;
#             }}
#             body {{ font-family: 'Georgia', serif; margin: 0; padding: 0; color: #000; }}
#             .left-column {{ width: 49%; float: left; padding-right: 1%; border-right: 1px dashed #888; box-sizing: border-box; }}
#             .right-column {{ width: 49%; float: right; padding-left: 1%; box-sizing: border-box; text-align: center; }}
#             .header-box {{ background-color: {theme_color}; color: black; padding: 10px 14px; display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }}
#             .header-box h1 {{ font-size: 26px; font-family: 'Times New Roman', Times, serif; margin: 0; }}
#             .header-box .payee-address {{ text-align: right; font-size: 14px; line-height: 1.3; font-family: Arial, sans-serif; }}
#             table {{ width: 100%; border-collapse: collapse; margin-bottom: 6px; font-family: Arial, sans-serif; font-size: 10px; }}
#             td, th {{ border: 1px solid #000; padding: 4px 5px; }}
#             .info-table td {{ width: 50%; vertical-align: top; padding: 0; }}
#             .inner-left {{ padding: 5px; line-height: 1.3; }}
#             .inner-right table {{ width: 100%; height: 100%; margin: 0; border: none; }}
#             .inner-right td {{ border-top: none; border-right: none; border-left: none; padding: 4px 8px; }}
#             .inner-right tr:last-child td {{ border-bottom: none; }}
#             .label-bold {{ font-weight: bold; width: 40%; }}
#             .items-table th {{ border-top: 2px solid #000; border-bottom: 2px solid #000; text-align: center; }}
#             .items-table td {{ text-align: center; border-left: none; border-right: none; padding: 8px 6px; }}
#             .items-table .desc-col {{ text-align: left; }}
#             .totals-row {{ display: flex; justify-content: flex-end; font-weight: bold; font-size: 11px; font-family: Arial, sans-serif; padding: 6px 0; border-top: 2px solid #000; margin-bottom: 2px; }}
#             .pre-tds-text {{ font-family: Arial, sans-serif; font-size: 10px; font-weight: bold; line-height: 1.3; margin-bottom: 4px; }}
#             .footer-text {{ font-family: Arial, sans-serif; font-size: 10px; font-weight: bold; line-height: 1.3; margin-bottom: 8px; }}
#             .divider {{ border-top: 1px solid #000; margin: 4px 0 5px 0; }}
#             .bottom-banner {{ background-color: {theme_color}; color: black; padding: 6px 10px; margin-top: 10px; position: relative; height: 30px; }}
#             .sig-box {{ background-color: white; width: 200px; height: 35px; position: absolute; right: 15px; bottom: 20px; border: 1px solid #000; }}
#             .sig-text {{ position: absolute; right: 10px; bottom: 2px; font-family: Arial, sans-serif; font-size: 9px; }}
#             .comp-gen {{ text-align: center; font-family: Arial, sans-serif; font-size: 9px; margin-top: 8px; }}
#             .cheque-title {{ font-family: Arial, sans-serif; font-size: 14px; font-weight: bold; margin: 10px 0 15px 0; text-decoration: underline; }}
#             .cheque-img {{ max-width: 95%; max-height: 460px; border: 1px solid #333; padding: 4px; background-color: #fff; box-shadow: 2px 2px 5px rgba(0,0,0,0.2); }}
#             .no-cheque-box {{ margin-top: 100px; padding: 50px; border: 2px dashed #aaa; color: #777; font-family: Arial, sans-serif; font-size: 14px; }}
#         </style>
#     </head>
#     <body>
#         <div class="left-column">
#             <div class="header-box">
#                 <h1>Invoice</h1>
#                 <div class="payee-address">{details['address_header']}</div>
#             </div>
#             <table class="info-table">
#                 <tr>
#                     <td>
#                         <div class="inner-left">
#                             <strong>Bill To</strong><br>{BILL_TO}
#                         </div>
#                     </td>
#                     <td style="border-left: 1px solid #000;">
#                         <table class="inner-right">
#                             <tr>
#                                 <td class="label-bold">Invoice No.:</td>
#                                 <td style="font-weight: bold;">{inv_number}</td>
#                             </tr>
#                             <tr>
#                                 <td class="label-bold">Invoice Date:</td>
#                                 <td style="font-weight: bold;">{inv_date_str}</td>
#                             </tr>
#                             <tr><td colspan="2" style="height: 100%;"></td></tr>
#                         </table>
#                     </td>
#                 </tr>
#             </table>
#             <table class="items-table">
#                 <tr>
#                     <th style="width: 15%;">SL No.</th>
#                     <th class="desc-col" style="width: 60%;">Description</th>
#                     <th style="width: 25%; text-align: left; padding-left: 15px;">Amount</th>
#                 </tr>
#                 <tr style="background-color: #f2f2f2;">
#                     <td>1</td>
#                     <td class="desc-col">{description}</td>
#                     <td style="text-align: left; padding-left: 10px;">₹ &nbsp;&nbsp; {amount_str}</td>
#                 </tr>
#             </table>
#             <div class="totals-row" style="border-top: none;">
#                 Invoice Amount &nbsp;&nbsp;&nbsp;&nbsp; ₹ <span style="margin-left: 15px;">{amount_str}</span>
#             </div>
#             <div class="pre-tds-text">
#                 Amount In Words: {amount_words}<br>
#                 <div class="divider"></div>
#                 <span style="font-weight: normal;">After 1% one percent TDS deduction</span>
#             </div>
#             <table class="items-table">
#                 <tr>
#                     <th style="width: 25%;">Cheque No</th>
#                     <th style="width: 25%;">Bill Amount</th>
#                     <th style="width: 25%;">TDS</th>
#                     <th style="width: 25%;">Net Amount</th>
#                 </tr>
#                 <tr style="background-color: #f2f2f2;">
#                     <td>{cheque_no_str}</td>
#                     <td>₹ {amount_str}</td>
#                     <td>₹ {tds_str}</td>
#                     <td>₹ {net_amount_str}</td>
#                 </tr>
#             </table>
#             <div class="totals-row">
#                 Amount after TDS deduction &nbsp;&nbsp;&nbsp;&nbsp; ₹ <span style="margin-left: 15px;">{net_amount_str}</span>
#             </div>
#             <div class="footer-text">
#                 Amount In Words: {net_amount_words}<br>
#                 <div class="divider"></div>
#                 Pan No: {details['pan']}<br>
#                 <span style="text-decoration: underline;">Bank Details:</span><br>
#                 Account No. {details['bank_acc']}<br>
#                 IFSC Code & Branch: {details['ifsc_branch']}
#             </div>
#             <div class="bottom-banner">
#                 <div class="sig-box"></div>
#                 <div class="sig-text">Authorised Signatory</div>
#             </div>
#             <div class="comp-gen">This is a Computer Generated Invoice</div>
#         </div>
#         <div class="right-column">
#             <div class="cheque-title">Attached Cheque Copy</div>
#             {cheque_html}
#         </div>
#     </body>
#     </html>
#     """

#     pdf_bytes = HTML(string=html_content).write_pdf()
#     pdf_filename = f"{payee_upper}_{month_str}_{year_str}_{seq_part}.pdf"
#     return pdf_filename, pdf_bytes


# def upload_tds_files_to_drive(comp_cheque_bytes, cheque_filename, comp_cheque_mime, pdf_bytes, pdf_filename, payee_name, invoice_no):
#     payload = {
#         "action": "upload_tds_cheque_and_invoice",
#         "payee": payee_name.strip(),
#         "invoiceNo": invoice_no.strip(),
#         "chequeFileName": cheque_filename,
#         "chequeMimeType": comp_cheque_mime,
#         "chequeFileData": base64.b64encode(comp_cheque_bytes).decode("utf-8"),
#         "pdfFileName": pdf_filename,
#         "pdfFileData": base64.b64encode(pdf_bytes).decode("utf-8")
#     }
#     try:
#         response = requests.post(WEB_APP_URL, json=payload, timeout=60)
#         if response.status_code != 200:
#             st.error(f"HTTP Error {response.status_code}: {response.text[:300]}")
#             return None, None
#         try:
#             res_json = response.json()
#         except Exception:
#             st.error(
#                 "Apps Script returned HTML instead of JSON. Ensure 'Who has access' is set to 'Anyone' "
#                 "and WEB_APP_URL matches your latest deployment."
#             )
#             return None, None

#         if res_json.get("status") == "success":
#             return res_json.get("chequeLink", ""), res_json.get("pdfLink", "")
#         st.error(f"Apps Script Error: {res_json.get('message', 'Unknown error')}")
#     except Exception as e:
#         st.error(f"Upload failed: {e}")
#     return None, None


# def upload_signed_invoice_to_drive(file_bytes, file_name, mime_type, payee_name, invoice_no):
#     comp_bytes, comp_mime, new_ext = compress_file_for_upload(file_bytes, mime_type)
#     clean_base = file_name.rsplit(".", 1)[0]
#     final_name = f"{clean_base}{new_ext}"

#     payload = {
#         "action": "upload_tds_signed_invoice",
#         "payee": payee_name.strip(),
#         "invoiceNo": invoice_no.strip(),
#         "fileName": final_name,
#         "mimeType": comp_mime,
#         "fileData": base64.b64encode(comp_bytes).decode("utf-8")
#     }
#     try:
#         response = requests.post(WEB_APP_URL, json=payload, timeout=60)
#         if response.status_code != 200:
#             st.error(f"HTTP Error {response.status_code}: {response.text[:300]}")
#             return None
#         try:
#             res_json = response.json()
#         except Exception:
#             st.error(
#                 "Apps Script returned HTML instead of JSON. Ensure 'Who has access' is set to 'Anyone' "
#                 "and WEB_APP_URL matches your latest deployment."
#             )
#             return None

#         if res_json.get("status") == "success":
#             return res_json.get("signedLink", "")
#         st.error(f"Apps Script Error: {res_json.get('message', 'Unknown error')}")
#     except Exception as e:
#         st.error(f"Upload failed: {e}")
#     return None


# def load_data():
#     records = sheet.get_all_records()

#     if not records:
#         return pd.DataFrame(columns=COLUMNS)

#     df = pd.DataFrame(records)
#     df.columns = df.columns.str.strip()

#     for col in COLUMNS:
#         if col not in df.columns:
#             df[col] = ""

#     df = df[COLUMNS]

#     df["Payment Date"] = pd.to_datetime(
#         df["Payment Date"],
#         format="%d/%m/%Y",
#         errors="coerce"
#     )

#     df["Bill Amount"] = pd.to_numeric(df["Bill Amount"], errors="coerce").fillna(0)
#     df["TDS"] = pd.to_numeric(df["TDS"], errors="coerce").fillna(0)
#     df["Net Amount"] = pd.to_numeric(df["Net Amount"], errors="coerce").fillna(0)

#     text_cols = [
#         "Financial Year", "Month", "Payee", "Category", "Remark",
#         "Cheque No", "Invoice No", "Cheque Image", "Invoice PDF", "Signed Paid Invoice"
#     ]
#     for col in text_cols:
#         df[col] = df[col].astype(str).str.strip()

#     return df


# df = load_data()

# # ======================================================
# # Session State Initialization
# # ======================================================
# if "status_banner" not in st.session_state:
#     st.session_state.status_banner = None
# if "last_generated_pdf" not in st.session_state:
#     st.session_state.last_generated_pdf = None
# if "form_key" not in st.session_state:
#     st.session_state.form_key = 0
# if "active_cheque_row" not in st.session_state:
#     st.session_state.active_cheque_row = None
# if "active_signed_row" not in st.session_state:
#     st.session_state.active_signed_row = None


# st.title("GIRRAJ PACKAGING")
# st.subheader("Database and Dashboard")

# if st.session_state.status_banner:
#     st.success(st.session_state.status_banner)
#     st.session_state.status_banner = None

# if st.session_state.last_generated_pdf is not None:
#     pdf_info = st.session_state.last_generated_pdf
#     st.download_button(
#         label=f"⬇️ Download Generated Invoice ({pdf_info['filename']})",
#         data=pdf_info["bytes"],
#         file_name=pdf_info["filename"],
#         mime="application/pdf",
#         type="primary"
#     )
#     st.session_state.last_generated_pdf = None


# payee_list = [
#     "PILU MRIDHA",
#     "TOTAN SARKAR",
#     "DEBABRATA BISWAS"
# ]

# category_list = [
#     "LABOURE",
#     "CARRIAGE"
# ]

# # ======================================================
# # STAGE 1: SIMPLE NEW PAYMENT ENTRY
# # ======================================================
# st.subheader("1️⃣ New Payment Entry (TDS)")

# key_suffix = st.session_state.form_key

# col_date, col_month, col_fy = st.columns(3)

# with col_date:
#     payment_date = st.date_input(
#         "Payment Date *",
#         value=date.today(),
#         format="DD/MM/YYYY",
#         key=f"payment_date_{key_suffix}"
#     )

# month = payment_date.strftime("%B")
# financial_year = get_financial_year(payment_date)

# with col_month:
#     st.text_input("Month", value=month, disabled=True)

# with col_fy:
#     st.text_input("Financial Year", value=financial_year, disabled=True)

# col_bill, col_tds, col_net = st.columns(3)

# with col_bill:
#     bill_amount = st.number_input(
#         "Bill Amount *",
#         min_value=0.0,
#         value=0.0,
#         step=100.0,
#         format="%.2f",
#         key=f"bill_{key_suffix}"
#     )

# tds_amount = round(bill_amount * 0.01, 2)
# net_amount = round(bill_amount - tds_amount, 2)

# with col_tds:
#     st.number_input("TDS Amount (1%)", value=tds_amount, disabled=True, format="%.2f")

# with col_net:
#     st.number_input("Net Amount", value=net_amount, disabled=True, format="%.2f")

# col1, col2, col3 = st.columns(3)

# with col1:
#     payee = st.selectbox("Select Payee *", [""] + payee_list, key=f"payee_{key_suffix}")

# with col2:
#     cheque_no = st.text_input("Cheque No. *", key=f"cheque_{key_suffix}")

# with col3:
#     category = st.selectbox("Category *", [""] + category_list, key=f"category_{key_suffix}")

# remark = st.text_area("Remark", key=f"remark_{key_suffix}")

# if st.button("Submit Payment", type="primary"):
#     if payee == "":
#         st.warning("Please select a payee.")
#     elif cheque_no.strip() == "":
#         st.warning("Please enter cheque number.")
#     elif bill_amount <= 0:
#         st.warning("Please enter bill amount greater than 0.")
#     elif category == "":
#         st.warning("Please select category.")
#     else:
#         payee_upper = payee.strip().upper()
#         initials = get_initials(payee_upper)
#         fy_short = format_fy(financial_year)
#         seq_num = get_next_invoice_sequence(df, payee_upper)
#         inv_number = f"{initials}/{fy_short}/{seq_num}/{month.capitalize()}{payment_date.strftime('%Y')}"

#         sheet.append_row([
#             financial_year,
#             month,
#             payment_date.strftime("%d/%m/%Y"),
#             cheque_no.strip(),
#             float(bill_amount),
#             float(tds_amount),
#             float(net_amount),
#             payee,
#             category,
#             remark.strip(),
#             inv_number,
#             "",  # Cheque Image (Pending Stage 2)
#             "",  # Invoice PDF (Pending Stage 2)
#             ""   # Signed Paid Invoice (Pending Stage 3)
#         ])

#         st.session_state.status_banner = f"✅ Entry saved ({inv_number})! Moved to 'Cheque Image Entry' section below."
#         st.session_state.form_key += 1
#         st.rerun()

# st.divider()

# # ======================================================
# # STAGE 2: CHEQUE IMAGE ENTRY QUEUE -> GENERATES INVOICE
# # ======================================================
# pending_cheque_df = df[
#     (df["Invoice No"].astype(str).str.strip() != "") &
#     (df["Cheque Image"].astype(str).str.strip() == "")
# ].copy()

# st.subheader(f"2️⃣ Cheque Image Entry ({len(pending_cheque_df)} Pending)")

# if pending_cheque_df.empty:
#     st.info("No entries waiting for Cheque Image upload.")
# else:
#     for idx, row in pending_cheque_df.iloc[::-1].iterrows():
#         dt_str = row["Payment Date"].strftime("%d/%m/%Y") if pd.notna(row["Payment Date"]) else ""
#         with st.container(border=True):
#             c_info, c_btn = st.columns([4, 1.3])
#             with c_info:
#                 st.markdown(
#                     f"**{row['Invoice No']}** — **{row['Payee']}** | "
#                     f"Cheque No: `{row['Cheque No']}` | Net: `₹{row['Net Amount']:,.2f}` | Date: `{dt_str}`"
#                 )
#             with c_btn:
#                 if st.button("📸 Cheque Image Entry", key=f"open_chq_{row['Invoice No']}_{idx}", type="primary", use_container_width=True):
#                     st.session_state.active_cheque_row = row.to_dict()
#                     st.session_state.active_signed_row = None
#                     st.rerun()

# # Dialog for Stage 2: Upload Cheque Image/PDF & Generate Invoice PDF
# if st.session_state.active_cheque_row is not None:
#     chq_row = st.session_state.active_cheque_row

#     @st.dialog("📸 Cheque Image Entry & Invoice Generation")
#     def cheque_entry_dialog():
#         st.info(
#             f"**Invoice No:** `{chq_row['Invoice No']}` | **Payee:** `{chq_row['Payee']}` | "
#             f"**Cheque No:** `{chq_row['Cheque No']}` | **Net:** `₹{chq_row['Net Amount']:,.2f}`"
#         )

#         src_choice = st.radio(
#             "Select Source",
#             ["📁 Upload Cheque (Image or PDF)", "📷 Capture with Camera"],
#             horizontal=True
#         )

#         uploaded_chq = None
#         if src_choice == "📷 Capture with Camera":
#             uploaded_chq = st.camera_input("Capture Cheque Photo")
#         else:
#             uploaded_chq = st.file_uploader(
#                 "Upload Cheque Image or PDF",
#                 type=["png", "jpg", "jpeg", "pdf"]
#             )

#         b1, b2 = st.columns(2)
#         with b1:
#             if st.button("✅ Upload & Generate Invoice", type="primary", use_container_width=True):
#                 if uploaded_chq is None:
#                     st.warning("Please upload or capture the cheque image/PDF first.")
#                 else:
#                     with st.spinner("Uploading Cheque, Generating Landscape PDF & Moving to Signed Invoice Entry..."):
#                         raw_bytes = uploaded_chq.getvalue()
#                         raw_mime = getattr(uploaded_chq, "type", "image/png") or "image/png"

#                         comp_bytes, comp_mime, chq_ext = compress_file_for_upload(raw_bytes, raw_mime)
#                         clean_chq = str(chq_row["Cheque No"]).replace("/", "_")
#                         chq_filename = f"Cheque_{clean_chq}_{chq_row['Payee'].replace(' ', '_')}{chq_ext}"

#                         pdf_filename, pdf_bytes = generate_tds_invoice_pdf_from_row(
#                             chq_row,
#                             comp_bytes,
#                             comp_mime
#                         )

#                         cheque_link, pdf_link = upload_tds_files_to_drive(
#                             comp_bytes,
#                             chq_filename,
#                             comp_mime,
#                             pdf_bytes,
#                             pdf_filename,
#                             chq_row["Payee"],
#                             chq_row["Invoice No"]
#                         )

#                         if cheque_link and pdf_link:
#                             st.session_state.last_generated_pdf = {
#                                 "filename": pdf_filename,
#                                 "bytes": pdf_bytes
#                             }
#                             st.session_state.status_banner = (
#                                 f"✅ Cheque uploaded & Invoice PDF generated for {chq_row['Invoice No']}! "
#                                 "Moved to 'Signed Invoice Entry' section."
#                             )
#                             st.session_state.active_cheque_row = None
#                             st.rerun()

#         with b2:
#             if st.button("❌ Cancel", use_container_width=True):
#                 st.session_state.active_cheque_row = None
#                 st.rerun()

#     cheque_entry_dialog()

# st.divider()

# # ======================================================
# # STAGE 3: SIGNED PAID INVOICE ENTRY QUEUE (VANISHES ON UPLOAD)
# # ======================================================
# pending_signed_df = df[
#     (df["Invoice No"].astype(str).str.strip() != "") &
#     (df["Invoice PDF"].astype(str).str.strip() != "") &
#     (df["Signed Paid Invoice"].astype(str).str.strip() == "")
# ].copy()

# st.subheader(f"3️⃣ Signed Invoice Entry ({len(pending_signed_df)} Pending)")

# if pending_signed_df.empty:
#     st.info("No invoices waiting for Signed Paid Invoice upload.")
# else:
#     for idx, row in pending_signed_df.iloc[::-1].iterrows():
#         dt_str = row["Payment Date"].strftime("%d/%m/%Y") if pd.notna(row["Payment Date"]) else ""
#         with st.container(border=True):
#             c_info, c_pdf, c_btn = st.columns([3.5, 1, 1.3])
#             with c_info:
#                 st.markdown(
#                     f"**{row['Invoice No']}** — **{row['Payee']}** | "
#                     f"Cheque No: `{row['Cheque No']}` | Net: `₹{row['Net Amount']:,.2f}` | Date: `{dt_str}`"
#                 )
#             with c_pdf:
#                 st.link_button("📄 Print PDF", row["Invoice PDF"], use_container_width=True)
#             with c_btn:
#                 if st.button("✍️ Sign Invoice Entry", key=f"open_sign_{row['Invoice No']}_{idx}", type="primary", use_container_width=True):
#                     st.session_state.active_signed_row = row.to_dict()
#                     st.session_state.active_cheque_row = None
#                     st.rerun()

# # Dialog for Stage 3: Upload Signed Paid Invoice Image/PDF -> Vanishes from List
# if st.session_state.active_signed_row is not None:
#     sign_row = st.session_state.active_signed_row

#     @st.dialog("✍️ Sign Invoice Entry (Upload Signed Copy)")
#     def sign_invoice_dialog():
#         st.info(
#             f"**Invoice No:** `{sign_row['Invoice No']}` | **Payee:** `{sign_row['Payee']}` | "
#             f"**Cheque No:** `{sign_row['Cheque No']}` | **Net:** `₹{sign_row['Net Amount']:,.2f}`"
#         )

#         src_choice = st.radio(
#             "Select Source",
#             ["📁 Upload Signed Scan (Image or PDF)", "📷 Capture with Camera"],
#             horizontal=True
#         )

#         uploaded_sign = None
#         if src_choice == "📷 Capture with Camera":
#             uploaded_sign = st.camera_input("Capture Signed Paid Invoice")
#         else:
#             uploaded_sign = st.file_uploader(
#                 "Upload Signed Paid Invoice (PNG, JPG, JPEG, PDF)",
#                 type=["png", "jpg", "jpeg", "pdf"]
#             )

#         b1, b2 = st.columns(2)
#         with b1:
#             if st.button("✅ Upload Signed Copy", type="primary", use_container_width=True):
#                 if uploaded_sign is None:
#                     st.warning("Please upload or capture the signed invoice image/PDF first.")
#                 else:
#                     with st.spinner("Uploading Signed Paid Invoice & Completing Record..."):
#                         file_bytes = uploaded_sign.getvalue()
#                         clean_inv = str(sign_row["Invoice No"]).replace("/", "_")
#                         ext = (
#                             uploaded_sign.name.split(".")[-1]
#                             if hasattr(uploaded_sign, "name") and "." in uploaded_sign.name
#                             else "png"
#                         )
#                         signed_filename = f"Signed_{clean_inv}_{sign_row['Payee'].replace(' ', '_')}.{ext}"
#                         mime_type = getattr(uploaded_sign, "type", "application/pdf") or "application/pdf"

#                         signed_link = upload_signed_invoice_to_drive(
#                             file_bytes,
#                             signed_filename,
#                             mime_type,
#                             sign_row["Payee"],
#                             sign_row["Invoice No"]
#                         )

#                         if signed_link:
#                             st.session_state.status_banner = (
#                                 f"✅ Signed Paid Invoice uploaded for {sign_row['Invoice No']} and removed from pending list!"
#                             )
#                             st.session_state.active_signed_row = None
#                             st.rerun()

#         with b2:
#             if st.button("❌ Cancel", use_container_width=True):
#                 st.session_state.active_signed_row = None
#                 st.rerun()

#     sign_invoice_dialog()

# st.divider()

# # ======================================================
# # 4. FILTER & DASHBOARD SUMMARY
# # ======================================================
# st.subheader("Filter Payments")

# available_years = ["All"] + sorted(
#     df["Financial Year"].dropna().astype(str).str.strip().unique().tolist()
# )

# available_months = ["All"] + sorted(
#     df["Month"].dropna().astype(str).str.strip().unique().tolist()
# )

# available_payees = ["All"] + sorted(
#     df["Payee"].dropna().astype(str).str.strip().unique().tolist()
# )

# available_categories = ["All"] + sorted(
#     df["Category"].dropna().astype(str).str.strip().unique().tolist()
# )

# col9, col10, col11, col12 = st.columns(4)

# with col9:
#     selected_year = st.selectbox("Financial Year", available_years)

# with col10:
#     selected_month = st.selectbox("Month", available_months)

# with col11:
#     selected_payee = st.selectbox("Payee", available_payees)

# with col12:
#     selected_category = st.selectbox("Category", available_categories)


# filtered_df = df.copy()

# if selected_year != "All":
#     filtered_df = filtered_df[filtered_df["Financial Year"] == selected_year]

# if selected_month != "All":
#     filtered_df = filtered_df[filtered_df["Month"] == selected_month]

# if selected_payee != "All":
#     filtered_df = filtered_df[filtered_df["Payee"] == selected_payee]

# if selected_category != "All":
#     filtered_df = filtered_df[filtered_df["Category"] == selected_category]


# st.subheader("Summary")

# total_bill_amount = filtered_df["Bill Amount"].sum()
# total_tds = filtered_df["TDS"].sum()
# total_net_amount = filtered_df["Net Amount"].sum()
# total_transactions = len(filtered_df)

# col13, col14, col15, col16 = st.columns(4)

# with col13:
#     st.metric("Total Bill Amount", f"₹{total_bill_amount:,.2f}")

# with col14:
#     st.metric("Total TDS", f"₹{total_tds:,.2f}")

# with col15:
#     st.metric("Total Net Amount", f"₹{total_net_amount:,.2f}")

# with col16:
#     st.metric("Total Transactions", total_transactions)


# st.subheader("Payee-wise Total")

# if not filtered_df.empty:
#     payee_summary = (
#         filtered_df.groupby("Payee", as_index=False)[
#             ["Bill Amount", "TDS", "Net Amount"]
#         ]
#         .sum()
#         .sort_values("Net Amount", ascending=False)
#     )
#     st.dataframe(payee_summary, use_container_width=True)
# else:
#     st.info("No data found for selected filter.")


# st.subheader("Category-wise Total")

# if not filtered_df.empty:
#     category_summary = (
#         filtered_df.groupby("Category", as_index=False)[
#             ["Bill Amount", "TDS", "Net Amount"]
#         ]
#         .sum()
#         .sort_values("Net Amount", ascending=False)
#     )
#     st.dataframe(category_summary, use_container_width=True)


# st.subheader("Transaction Records")

# display_df = filtered_df.copy()

# if not display_df.empty:
#     display_df["Payment Date"] = display_df["Payment Date"].dt.strftime("%d/%m/%Y")

# st.dataframe(
#     display_df,
#     column_config={
#         "Cheque Image": st.column_config.LinkColumn(
#             "Cheque Image",
#             display_text="🖼️ View Cheque"
#         ),
#         "Invoice PDF": st.column_config.LinkColumn(
#             "Invoice PDF",
#             display_text="📄 View Invoice PDF"
#         ),
#         "Signed Paid Invoice": st.column_config.LinkColumn(
#             "Signed Paid Invoice",
#             display_text="✍️ View Signed Invoice"
#         )
#     },
#     use_container_width=True
# )


# def convert_to_excel(dataframe):
#     output = BytesIO()
#     excel_df = dataframe.copy()

#     if not excel_df.empty:
#         excel_df["Payment Date"] = excel_df["Payment Date"].dt.strftime("%d/%m/%Y")

#     with pd.ExcelWriter(output, engine="openpyxl") as writer:
#         excel_df.to_excel(writer, index=False, sheet_name="Payments")

#     return output.getvalue()


# excel_file = convert_to_excel(filtered_df)

# st.download_button(
#     label="Download Filtered Excel",
#     data=excel_file,
#     file_name="Payment_Report.xlsx",
#     mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
# )
    
####################################################################_____________________________#########################################

####################################################################_____________________________#########################################
# ======================================================
# Transport Record Section
# ======================================================

st.set_page_config(
    page_title="Transport & Delivery Management", page_icon="🚚", layout="wide"
)

st.title("🚚 Transport & Invoice Management Dashboard")

# Google Apps Script Web App Endpoint for File Uploads
WEB_APP_URL = "https://script.google.com/macros/s/AKfycbwOwMTFFshy1dI5-7JiDD_tKQFSd2-1BDAMXap_HScvLTnJpSVIujU3NMInTkn1Q9m92g/exec"
SPREADSHEET_ID = "1PCJ3BWAj6Wz1N-55XpuWltvfvYd7KD1q194D3N7MzIg"

WORKSHEET_NAME2 = "Delivery_Record"
WORKSHEET_NAME3 = "Inv_Value"

# Col 9 is 'Invoice Link' (stores Google Drive view link)
COLUMNS2 = [
    "Date",
    "Vehicle No.",
    "Invoice No.",
    "Driver",
    "Owner",
    "Company & Location",
    "Invoice Received",
    "Remark",
    "Invoice Link",
    "Loading Charge",
    "Unloading Charge",
]

COLUMNS3 = [
    "Date",
    "Company",
    "Invoice No.",
    "Taxable Value",
    "SGST",
    "CGST",
    "Total GST",
    "Round Off",
    "Total Value",
]

COMPANY_OPTIONS = [
    "Select",
    "Kamal’s cake (SOUTH SANKRAIL)",
    "Adela Labs Pvt. Ltd (HOWRAH FOOD PARK)",
    "Kamals ORL O (Dhulagori)",
    "Kamals Ice Cream (Shaoraphuli, ”Adila”)",
    "Agarwal Food Product (Sankrail)",
    "Pamir Ice Cream (Raiganj)",
    "Top notch (Gaighata)",
    "Mashakti Food Products LTD (Gaighata)",
]

VEHICLE_MASTER = {
    "Select": {"driver": "", "owner": ""},
    "WB23C6784": {"driver": "Mangal", "owner": "D Biswas"},
    "WB25L6773": {"driver": "Raja", "owner": "D Biswas"},
    "WB25G3488": {"driver": "Babu", "owner": "D Biswas"},
    "WB25W1226": {"driver": "Sanjay", "owner": "D Biswas"},
    "WB25P9492": {"driver": "Badal", "owner": "D Biswas"},
    "WB25H7255": {"driver": "", "owner": "Chotu"},
    "Others": {"driver": "", "owner": ""},
}

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
]


# ======================================================
# Database Connectors (gspread)
# ======================================================
@st.cache_resource(ttl=3600)
def connect_delivery_sheet():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET_NAME2)


@st.cache_resource(ttl=3600)
def connect_invoice_value_sheet():
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=SCOPES
    )
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET_NAME3)


delivery_sheet = connect_delivery_sheet()
inv_value_sheet = connect_invoice_value_sheet()


# ======================================================
# Apps Script Upload Helper
# ======================================================
def upload_scan_to_drive_via_appscript(
    file_bytes, file_name, mime_type, company_name
):
    """Sends file bytes to Google Apps Script Web App to upload into Google Drive under personal user quota."""
    encoded_file = base64.b64encode(file_bytes).decode("utf-8")

    payload = {
        "action": "upload_invoice",
        "company": company_name.strip(),
        "fileName": file_name,
        "mimeType": mime_type,
        "fileData": encoded_file,
    }

    try:
        response = requests.post(WEB_APP_URL, json=payload, timeout=30)
        if response.status_code == 200:
            res_json = response.json()
            if res_json.get("status") == "success":
                return res_json.get("link", "")
            else:
                st.error(
                    f"Apps Script Error: {res_json.get('message', 'Unknown error')}"
                )
        else:
            st.error(
                f"HTTP Error {response.status_code}: Could not reach Apps Script Endpoint."
            )
    except Exception as e:
        st.error(f"Failed to connect to Apps Script: {e}")
    return None


# ======================================================
# Data Loader Functions
# ======================================================
def load_delivery_data():
    raw_data = delivery_sheet.get_all_values()
    if not raw_data or len(raw_data) < 2:
        return pd.DataFrame(columns=COLUMNS2)

    headers = [str(h).strip() for h in raw_data[0]]
    df = pd.DataFrame(raw_data[1:], columns=headers)

    for col in COLUMNS2:
        if col not in df.columns:
            df[col] = ""

    df = df[COLUMNS2].copy()
    df["Date"] = pd.to_datetime(df["Date"], format="%d/%m/%Y", errors="coerce")
    text_cols = [
        "Vehicle No.",
        "Invoice No.",
        "Driver",
        "Owner",
        "Company & Location",
        "Invoice Received",
        "Remark",
        "Invoice Link",
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()

    return df


def load_invoice_value_data():
    raw_data = inv_value_sheet.get_all_values()
    if not raw_data or len(raw_data) < 2:
        return pd.DataFrame(columns=COLUMNS3)

    headers = [str(h).strip() for h in raw_data[0]]
    df = pd.DataFrame(raw_data[1:], columns=headers)

    for col in COLUMNS3:
        if col not in df.columns:
            df[col] = 0.0 if "Value" in col or "GST" in col else ""

    df = df[COLUMNS3].copy()
    return df


delivery_df = load_delivery_data()
inv_value_df = load_invoice_value_data()


# ======================================================
# Auto-Increment Invoice Logic (GP/number/FY)
# ======================================================
def get_financial_year(target_date=None):
    if target_date is None:
        target_date = date.today()
    year = target_date.year
    if target_date.month >= 4:
        start_yr = year % 100
        end_yr = (year + 1) % 100
    else:
        start_yr = (year - 1) % 100
        end_yr = year % 100
    return f"{start_yr:02d}-{end_yr:02d}"


def get_next_invoice_number(df, target_date=None):
    fy = get_financial_year(target_date)
    if df.empty or "Invoice No." not in df.columns:
        return f"GP/1/{fy}"

    valid_invoices = df["Invoice No."].dropna().astype(str).str.strip()
    valid_invoices = [v for v in valid_invoices if v != ""]
    if not valid_invoices:
        return f"GP/1/{fy}"

    last_invoice = valid_invoices[-1]

    match = re.search(r"GP/(\d+)/", last_invoice, re.IGNORECASE)
    if match:
        num_part = match.group(1)
        next_num = int(num_part) + 1
        next_num_str = str(next_num).zfill(len(num_part))
        return f"GP/{next_num_str}/{fy}"

    match_any = re.search(r"(\d+)", last_invoice)
    if match_any:
        num_part = match_any.group(1)
        next_num = int(num_part) + 1
        next_num_str = str(next_num).zfill(len(num_part))
        return f"GP/{next_num_str}/{fy}"

    return f"GP/1/{fy}"


suggested_next_invoice = get_next_invoice_number(delivery_df)

# ======================================================
# Runtime Session States
# ======================================================
if "submit_success" not in st.session_state:
    st.session_state.submit_success = False
if "form_key" not in st.session_state:
    st.session_state.form_key = 0
if "current_driver" not in st.session_state:
    st.session_state.current_driver = ""
if "current_owner" not in st.session_state:
    st.session_state.current_owner = ""
if "current_invoice" not in st.session_state:
    st.session_state.current_invoice = suggested_next_invoice
if "receive_modal_item" not in st.session_state:
    st.session_state.receive_modal_item = None

if st.session_state.submit_success:
    st.success("✅ Operation completed successfully!")
    st.session_state.submit_success = False


def update_vehicle_details():
    sel = st.session_state[f"v_sel_{st.session_state.form_key}"]
    st.session_state.current_driver = VEHICLE_MASTER[sel]["driver"]
    st.session_state.current_owner = VEHICLE_MASTER[sel]["owner"]
    key_suffix = st.session_state.form_key
    st.session_state[f"driver_field_{key_suffix}"] = VEHICLE_MASTER[sel][
        "driver"
    ]
    st.session_state[f"owner_field_{key_suffix}"] = VEHICLE_MASTER[sel]["owner"]


# ======================================================
# App Tabs
# ======================================================
tab1, tab2 = st.tabs(["🚚 Delivery Record", "💰 Invoice Value Record"])

with tab1:
    st.subheader("New Delivery Entry")
    key_suffix = st.session_state.form_key

    col1, col2 = st.columns(2)
    with col1:
        vehicle_selection = st.selectbox(
            "Vehicle No. *",
            options=list(VEHICLE_MASTER.keys()),
            key=f"v_sel_{key_suffix}",
            on_change=update_vehicle_details,
        )
        final_vehicle_no = (
            st.text_input(
                "Manual Vehicle No. *", key=f"v_manual_{key_suffix}"
            )
            if vehicle_selection == "Others"
            else vehicle_selection
        )
    with col2:
        invoice_no = st.text_input(
            "Invoice Number *",
            value=st.session_state.current_invoice,
            key=f"delivery_entry_invoice_field_{key_suffix}",
        )

    col3, col4 = st.columns(2)
    with col3:
        driver_name = st.text_input(
            "Driver",
            value=st.session_state.current_driver,
            key=f"driver_field_{key_suffix}",
        )
    with col4:
        owner_name = st.text_input(
            "Owner",
            value=st.session_state.current_owner,
            key=f"owner_field_{key_suffix}",
        )

    company = st.selectbox(
        "Company & Location *",
        options=COMPANY_OPTIONS,
        key=f"delivery_company_{key_suffix}",
    )
    remark = st.text_area("Remark", key=f"delivery_remark_{key_suffix}")
    delivery_date = st.date_input(
        "Delivery Date", value=date.today(), key=f"delivery_date_{key_suffix}"
    )

    if st.button("Submit Delivery Log", type="primary"):
        if vehicle_selection == "Select":
            st.warning("Please select a Vehicle Number.")
        elif final_vehicle_no.strip() == "":
            st.warning("Please enter the Manual Vehicle Number.")
        elif invoice_no.strip() == "":
            st.warning("Please enter Invoice Number.")
        elif company == "Select":
            st.warning("Please choose a valid Company.")
        else:
            # 11-column alignment matching COLUMNS2
            delivery_sheet.append_row([
                delivery_date.strftime("%d/%m/%Y"),
                final_vehicle_no.strip().upper(),
                invoice_no.strip(),
                driver_name.strip(),
                owner_name.strip(),
                company.strip(),
                "No",
                remark.strip(),
                "",  # Col 9: Invoice Link (populated upon receive)
                0.0,
                0.0,
            ])
            st.cache_data.clear()
            fresh_df = load_delivery_data()
            st.session_state.current_driver = ""
            st.session_state.current_owner = ""
            st.session_state.current_invoice = get_next_invoice_number(
                fresh_df, delivery_date
            )
            st.session_state.submit_success = True
            st.session_state.form_key += 1
            st.rerun()

with tab2:
    st.subheader("Invoice Value Calculations (Inv_Value)")
    key_suffix_fin = st.session_state.form_key

    col_f1, col_f2 = st.columns(2)
    with col_f1:
        fin_invoice_no = st.text_input(
            "Invoice Number *",
            value=st.session_state.current_invoice,
            key=f"fin_invoice_field_{key_suffix_fin}",
        )
    with col_f2:
        fin_company = st.selectbox(
            "Company *",
            options=COMPANY_OPTIONS,
            key=f"fin_company_{key_suffix_fin}",
        )

    fin_date = st.date_input(
        "Invoice Date",
        value=date.today(),
        key=f"fin_date_{key_suffix_fin}",
    )

    col_tax, col_round = st.columns(2)
    with col_tax:
        taxable_value = st.number_input(
            "Enter Taxable Value *",
            min_value=0.0,
            value=0.0,
            step=100.0,
            format="%.2f",
            key=f"fin_taxable_{key_suffix_fin}",
        )
    with col_round:
        round_off = st.number_input(
            "Round Up/Off (+/-)",
            value=0.0,
            step=0.01,
            format="%.2f",
            key=f"fin_round_{key_suffix_fin}",
        )

    sgst_val = round(taxable_value * 0.025, 2)
    cgst_val = round(taxable_value * 0.025, 2)
    total_gst = sgst_val + cgst_val
    total_value = round(taxable_value + total_gst + round_off, 2)

    st.markdown("### 📊 Live Tax Calculation Breakdown")
    c_m1, c_m2, c_m3 = st.columns(3)
    c_m1.metric("SGST (2.5%)", f"₹ {sgst_val:,.2f}")
    c_m2.metric("CGST (2.5%)", f"₹ {cgst_val:,.2f}")
    c_m3.metric("Total GST (5%)", f"₹ {total_gst:,.2f}")

    st.metric(
        "📦 Final Total Value (Taxable + GST + Round Off)",
        f"₹ {total_value:,.2f}",
    )

    if st.button("Submit Financial Value Log", type="primary"):
        if fin_company == "Select":
            st.warning("Please choose a valid Company.")
        elif taxable_value <= 0.0:
            st.warning("Taxable Value must be greater than zero.")
        elif fin_invoice_no.strip() == "":
            st.warning("Please ensure Invoice Number is not empty.")
        else:
            inv_value_sheet.append_row([
                fin_date.strftime("%d/%m/%Y"),
                fin_company.strip(),
                fin_invoice_no.strip(),
                round(taxable_value, 2),
                round(sgst_val, 2),
                round(cgst_val, 2),
                round(total_gst, 2),
                round(round_off, 2),
                round(total_value, 2),
            ])
            st.cache_data.clear()
            fresh_df = load_delivery_data()
            st.session_state.current_invoice = get_next_invoice_number(
                fresh_df, fin_date
            )
            st.session_state.submit_success = True
            st.session_state.form_key += 1
            st.rerun()

# ======================================================
# UI Section: Pending Deliveries Management
# ======================================================
st.markdown("---")
st.subheader("📋 Pending Deliveries (Not Received)")
pending_df = delivery_df[
    delivery_df["Invoice Received"].str.strip().str.lower() == "no"
]

if pending_df.empty:
    st.info("🎉 All deliveries have been successfully received!")
else:
    col_h1, col_h2, col_h3, col_h4, col_h5, col_h6 = st.columns(
        [1.2, 1.5, 1.5, 1.5, 2.5, 1]
    )
    with col_h1:
        st.markdown("**Date**")
    with col_h2:
        st.markdown("**Invoice No.**")
    with col_h3:
        st.markdown("**Vehicle No.**")
    with col_h4:
        st.markdown("**Driver**")
    with col_h5:
        st.markdown("**Company & Location**")
    with col_h6:
        st.markdown("**Action**")
    st.markdown("---")

    for idx, row in pending_df.iterrows():
        gs_row = idx + 2
        col_date, col_inv, col_veh, col_driver, col_comp, col_act = st.columns(
            [1.2, 1.5, 1.5, 1.5, 2.5, 1]
        )

        with col_date:
            if isinstance(row["Date"], pd.Timestamp) or hasattr(
                row["Date"], "strftime"
            ):
                st.write(row["Date"].strftime("%d/%m/%Y"))
            else:
                st.write(str(row["Date"]))

        with col_inv:
            st.write(row["Invoice No."])
        with col_veh:
            st.write(row["Vehicle No."])
        with col_driver:
            st.write(row["Driver"])
        with col_comp:
            st.write(row["Company & Location"])
        with col_act:
            if st.button("Receive 📩", key=f"btn_recv_{gs_row}"):
                st.session_state.receive_modal_item = {
                    "gs_row": gs_row,
                    "invoice_no": row["Invoice No."],
                    "company": row["Company & Location"],
                }
                st.rerun()

# Modal Dialog for Uploading Scanned Invoice
if st.session_state.receive_modal_item is not None:
    item = st.session_state.receive_modal_item

    @st.dialog("📸 Upload Scanned Invoice Copy")
    def open_receive_modal():
        st.write(f"**Invoice No:** `{item['invoice_no']}`")
        st.write(f"**Company:** `{item['company']}`")

        input_mode = st.radio(
            "Select Scan Input Method",
            ["📷 Camera Capture", "📁 Upload File from Device"],
            horizontal=True,
        )

        file_data = None
        if input_mode == "📷 Camera Capture":
            file_data = st.camera_input("Take Invoice Photo")
        else:
            file_data = st.file_uploader(
                "Choose Invoice Image/PDF", type=["png", "jpg", "jpeg", "pdf"]
            )

        col_m1, col_m2 = st.columns(2)
        with col_m1:
            if st.button("Confirm & Upload to Drive", type="primary"):
                if file_data is None:
                    st.warning("Please upload or capture an image first.")
                else:
                    with st.spinner(
                        "Uploading to Google Drive & Updating Sheet..."
                    ):
                        bytes_content = file_data.getvalue()
                        filename_clean = item["invoice_no"].replace("/", "_")
                        ext = (
                            file_data.name.split(".")[-1]
                            if hasattr(file_data, "name")
                            and "." in file_data.name
                            else "png"
                        )
                        file_name = f"{filename_clean}_Scan.{ext}"
                        mime_type = (
                            getattr(file_data, "type", "image/png")
                            or "image/png"
                        )

                        # 1. Upload scan via Apps Script endpoint
                        drive_link = upload_scan_to_drive_via_appscript(
                            bytes_content,
                            file_name,
                            mime_type,
                            item["company"],
                        )

                        if drive_link:
                            # 2. Update Sheet: Col 7 ('Invoice Received') = 'Yes', Col 9 ('Invoice Link') = drive_link
                            delivery_sheet.update_cell(item["gs_row"], 7, "Yes")
                            delivery_sheet.update_cell(
                                item["gs_row"], 9, drive_link
                            )

                            # 3. Reset Session & Rerun
                            st.cache_data.clear()
                            fresh_df = load_delivery_data()
                            st.session_state.current_invoice = (
                                get_next_invoice_number(fresh_df)
                            )
                            st.session_state.submit_success = True
                            st.session_state.receive_modal_item = None
                            st.rerun()

        with col_m2:
            if st.button("Cancel"):
                st.session_state.receive_modal_item = None
                st.rerun()

    open_receive_modal()
    
# ======================================================
# UI Section: Post-Submission Loading / Unloading Charges
# ======================================================
st.markdown("---")
st.subheader("💰 Add Loading & Unloading Charges")

if delivery_df.empty:
    st.info("No submitted invoices found to apply charges to.")
else:
    submitted_invoices = (
        delivery_df["Invoice No."].dropna().astype(str).str.strip()
    )
    valid_invoice_options = ["Select Invoice"] + [
        inv for inv in submitted_invoices.unique() if inv != ""
    ]

    col_c1, col_c2, col_c3 = st.columns(3)

    with col_c1:
        selected_charge_invoice = st.selectbox(
            "Select Submitted Invoice *",
            options=valid_invoice_options,
            key="charge_invoice_selector",
        )

    target_gs_row = None
    existing_loading = 0.0
    existing_unloading = 0.0

    if selected_charge_invoice != "Select Invoice":
        match_idx = delivery_df[
            delivery_df["Invoice No."] == selected_charge_invoice
        ].index
        if not match_idx.empty:
            target_gs_row = int(match_idx[0]) + 2
            row_data = delivery_df.loc[match_idx[0]]
            if "Loading Charge" in row_data and str(
                row_data["Loading Charge"]
            ).strip():
                existing_loading = float(
                    pd.to_numeric(
                        row_data["Loading Charge"], errors="coerce"
                    )
                    or 0.0
                )
            if "Unloading Charge" in row_data and str(
                row_data["Unloading Charge"]
            ).strip():
                existing_unloading = float(
                    pd.to_numeric(
                        row_data["Unloading Charge"], errors="coerce"
                    )
                    or 0.0
                )

    with col_c2:
        loading_input = st.number_input(
            "Loading Charge (₹)",
            min_value=0.0,
            value=existing_loading,
            step=10.0,
            format="%.2f",
            key="loading_charge_input",
        )

    with col_c3:
        unloading_input = st.number_input(
            "Unloading Charge (₹)",
            min_value=0.0,
            value=existing_unloading,
            step=10.0,
            format="%.2f",
            key="unloading_charge_input",
        )

    if st.button("Save Charges to Invoice", type="secondary"):
        if selected_charge_invoice == "Select Invoice":
            st.warning(
                "Please choose a valid submitted invoice from the dropdown menu first."
            )
        elif target_gs_row is None:
            st.error(
                "Could not trace the structural coordinates of this invoice in Google Sheets."
            )
        else:
            delivery_sheet.update_cell(
                target_gs_row, 9, round(loading_input, 2)
            )
            delivery_sheet.update_cell(
                target_gs_row, 10, round(unloading_input, 2)
            )

            st.toast(
                f"💵 Charges saved successfully for Invoice {selected_charge_invoice}!"
            )
            st.cache_data.clear()
            st.rerun()

# ======================================================
# UI Section: Company Wise Bill Summary & Export
# ======================================================
st.markdown("---")
st.subheader("🔍 Company Wise Bill Value Summary")

if inv_value_df.empty:
    st.info("No corporate financial billing information available yet.")
else:
    filter_options = ["All Companies"] + [
        c for c in COMPANY_OPTIONS if c != "Select"
    ]
    selected_filter_company = st.selectbox(
        "Select Company to View Breakdown",
        options=filter_options,
        key="bill_summary_filter_comp",
    )

    if selected_filter_company == "All Companies":
        filtered_financial_df = inv_value_df.copy()
    else:
        filtered_financial_df = inv_value_df[
            inv_value_df["Company"].str.strip() == selected_filter_company
        ].copy()

    if filtered_financial_df.empty:
        st.warning(
            f"No logged transactions found matching {selected_filter_company}."
        )
    else:
        numeric_cols = [
            "Taxable Value",
            "SGST",
            "CGST",
            "Total GST",
            "Total Value",
        ]
        for col in numeric_cols:
            filtered_financial_df[col] = pd.to_numeric(
                filtered_financial_df[col], errors="coerce"
            ).fillna(0.0)

        sum_taxable = filtered_financial_df["Taxable Value"].sum()
        sum_total_gst = filtered_financial_df["Total GST"].sum()
        sum_total_val = filtered_financial_df["Total Value"].sum()

        m_col1, m_col2, m_col3 = st.columns(3)
        m_col1.metric("Total Taxable Amt", f"₹ {sum_taxable:,.2f}")
        m_col2.metric("Accumulated GST Collected", f"₹ {sum_total_gst:,.2f}")
        m_col3.metric("Gross Aggregate Valuation", f"₹ {sum_total_val:,.2f}")

        st.dataframe(
            filtered_financial_df,
            column_config={
                "Taxable Value": st.column_config.NumberColumn(format="₹ %.2f"),
                "SGST": st.column_config.NumberColumn(format="₹ %.2f"),
                "CGST": st.column_config.NumberColumn(format="₹ %.2f"),
                "Total GST": st.column_config.NumberColumn(format="₹ %.2f"),
                "Total Value": st.column_config.NumberColumn(format="₹ %.2f"),
            },
            use_container_width=True,
            hide_index=True,
        )

        csv_data = filtered_financial_df.to_csv(index=False).encode("utf-8")

        st.download_button(
            label="📥 Download Filtered Bill Report (CSV)",
            data=csv_data,
            file_name=f"bill_report_{selected_filter_company.replace(' ', '_').lower()}_{date.today().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            type="secondary",
        )
        
############################--------------------------------------------------Stock Record----------------------------------###################################
WORKSHEET_NAME4 = "Stock_Record"

COLUMNS4 = ["Date", "Company", "Product", "Total Production", "Total Delivery", "Total Stock"]

# Product lists matching your provided inventory categories
PRODUCTS_KAMAL = [
    "Select", "RED BOX-NEW", "GREEN BOX", "YELLOW Box", "AMRIT BHANDER Box", 
    "SMALL CONE Box", "BIG CONE BOX", "PINK box", "Small CHOCOBAR BOX", 
    "Big CHOCOBAR BOX", "Kulfi BOX (extra hard)", "BLUE BOX", "SWIRL BOX", 
    "TRIO BOX", "PURPLE BOX", "MULTI Crush BOX", "BIG CONE INNER", 
    "KULFI INNER", "MANGO/CARAMEL INNER", "SMALL CONE INNER", "PURPLE INNER"
]

PRODUCTS_AGARWAL = [
    "Select", "CRIMOSE-AGARWAL Small CONE BOX", "CRIMOSE-AGARWAL Small CONE INNER", 
    "CRIMOSE-AGARWAL Small CHOCOBAR BOX", "CRIMOSE-AGARWAL CARAMEL BOX", 
    "CRIMOSE-AGARWAL CARAMEL INNER BOX", "CRIMOSE-AGARWAL BIG CHOCOBAR BOX", 
    "CRIMOSE-AGARWAL Nutt Roll BOX", "CIMOSE-AGARWAL 80 ML CUP BOX"
]

@st.cache_resource(ttl=3600)  
def connect_stock_sheet():
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET_NAME4)

stock_sheet = connect_stock_sheet()

#@st.cache_data(ttl=10)
def load_stock_data():
    records = stock_sheet.get_all_records()
    if not records:
        return pd.DataFrame(columns=COLUMNS4)
    df = pd.DataFrame(records)
    df.columns = df.columns.str.strip()
    for col in COLUMNS4:
        if col not in df.columns: 
            df[col] = 0 if "Total" in col else ""
    return df[COLUMNS4]

# Load current stock master table dataframe
stock_df = load_stock_data()

st.subheader("📦 Live Product Stock Master (Modification Basis)")
key_suffix_stock = st.session_state.form_key

col_s1, col_s2, col_s3 = st.columns(3)

with col_s1:
    stock_company = st.selectbox(
        "Company *", 
        options=["Select", "Kamal’s Ice Cream (Dhulagori)", "Agarwal Food Product (Sankrail)"],
        key=f"stock_comp_{key_suffix_stock}"
    )

with col_s2:
    if "Kamal" in stock_company:
        product_options = PRODUCTS_KAMAL
    elif "Agarwal" in stock_company:
        product_options = PRODUCTS_AGARWAL
    else:
        product_options = ["Select"]
        
    stock_product = st.selectbox(
        "Product Item *", 
        options=product_options, 
        key=f"stock_prod_{key_suffix_stock}"
    )

with col_s3:
    stock_date = st.date_input("Last Update Date", value=date.today(), key=f"stock_date_{key_suffix_stock}")

col_qty1, col_qty2 = st.columns(2)
with col_qty1:
    new_prod_input = st.number_input("Add to Production Quantity", min_value=0, value=0, step=1, key=f"add_prod_{key_suffix_stock}")
with col_qty2:
    new_deliv_input = st.number_input("Add to Delivery Quantity", min_value=0, value=0, step=1, key=f"add_deliv_{key_suffix_stock}")

# --- Core Dynamic Row-Locating Logic ---
existing_row_idx = None
current_total_prod = 0
current_total_deliv = 0

if not stock_df.empty and stock_product != "Select":
    # Search for an existing row matching Company and Product
    match_condition = (stock_df["Company"] == stock_company) & (stock_df["Product"] == stock_product)
    matching_rows = stock_df[match_condition]
    
    if not matching_rows.empty:
        # Save the dataframe index to calculate the spreadsheet row number later
        existing_row_idx = matching_rows.index[0]
        current_total_prod = int(pd.to_numeric(matching_rows.iloc[0]["Total Production"], errors="coerce") or 0)
        current_total_deliv = int(pd.to_numeric(matching_rows.iloc[0]["Total Delivery"], errors="coerce") or 0)

# Calculate updated accumulated totals
updated_total_prod = current_total_prod + new_prod_input
updated_total_deliv = current_total_deliv + new_deliv_input
updated_total_stock = updated_total_prod - updated_total_deliv

# Live Metrics Dashboard UI Summary
st.markdown("### 📊 Preview of Live Inventory Updates")
sm_col1, sm_col2, sm_col3 = st.columns(3)
sm_col1.metric("Updated Total Production", f"{updated_total_prod} units", delta=f"+{new_prod_input}" if new_prod_input else None)
sm_col2.metric("Updated Total Delivery", f"{updated_total_deliv} units", delta=f"+{new_deliv_input}" if new_deliv_input else None)
sm_col3.metric("Live Total Stock Balance", f"{updated_total_stock} units")

if st.button("Update Stock", type="primary"):
    if stock_company == "Select":
        st.warning("Please choose a valid Company.")
    elif stock_product == "Select":
        st.warning("Please select a target Product Item.")
    elif new_prod_input == 0 and new_deliv_input == 0:
        st.warning("Please enter an amount to add to either Production or Delivery.")
    else:
        row_payload = [
            stock_date.strftime("%d/%m/%Y"),
            stock_company.strip(),
            stock_product.strip(),
            int(updated_total_prod),
            int(updated_total_deliv),
            int(updated_total_stock)
        ]
        
        if existing_row_idx is not None:
            # Match found! Calculate spreadsheet row (gspread uses 1-based indexing, add 2 for header offset)
            gs_row_num = int(existing_row_idx) + 2
            
            # Select range matching columns 1 through 6 on that row and update it
            cell_range = f"A{gs_row_num}:F{gs_row_num}"
            stock_sheet.update(cell_range, [row_payload])
            st.toast("✏️ Existing product stock row updated successfully!")
        else:
            # Match not found! Append a brand-new row for this item
            stock_sheet.append_row(row_payload)
            st.toast("✨ New product added to stock sheet successfully!")
        
        st.cache_data.clear()
        st.session_state.submit_success = True
        st.session_state.form_key += 1
        st.rerun()

# ======================================================
# Real-Time Master Stock Viewer Window
# ======================================================
st.markdown("---")
st.subheader("📋 Master Inventory Stock Status")

if stock_df.empty:
    st.info("No product stock configurations found in your Google Sheet.")
else:
    st.dataframe(
        stock_df,
        use_container_width=True,
        hide_index=True
    )

WORKSHEET_NAME5 = "Unloading"  # <-- Your new sheet target configurations
COLUMNS5 = ["Date", "Amount", "Remark"]

# Add this connector block with your other sheet connections
@st.cache_resource(ttl=3600)  
def connect_unloading_sheet():
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=SCOPES)
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID).worksheet(WORKSHEET_NAME5)


# # -----------------------------------------------------------------------------------------------------------------------------------------------------------------#
# #############################-------------------------- Production Stock Configuration--------------------------------##############################################
# # -----------------------------------------------------------------------------------------------------------------------------------------------------------------#
# WEB_APP_URL = "https://script.google.com/macros/s/AKfycbxDEYO6Q6NaLyMv9TccVNHcM4jYCpFv9Mi95EaBAw6RYUcTz7JMzn3jjoNT1Jn43zth/exec"

# st.set_page_config(page_title="Production Stock Ledger", layout="wide")


# def clean_date_column(df, col_name="Date"):
#     """
#     Converts Apps Script ISO UTC timestamps (e.g. '2026-08-31T18:30:00.000Z') 
#     back to Asia/Kolkata (IST) DD/MM/YYYY format.
#     """
#     if df.empty or col_name not in df.columns:
#         return df

#     def convert_val(val):
#         if pd.isna(val) or str(val).strip() == "":
#             return ""
#         val_str = str(val).strip()

#         # Handle ISO strings from Google Apps Script (e.g., 2026-08-31T18:30:00.000Z)
#         if "T" in val_str or "Z" in val_str:
#             dt = pd.to_datetime(val_str, errors="coerce", utc=True)
#             if pd.notna(dt):
#                 return dt.tz_convert("Asia/Kolkata").strftime("%d/%m/%Y")

#         # Handle DD/MM/YYYY string formats
#         try:
#             dt = pd.to_datetime(val_str, format="%d/%m/%Y", errors="coerce")
#             if pd.notna(dt):
#                 return dt.strftime("%d/%m/%Y")
#         except Exception:
#             pass

#         # Handle YYYY-MM-DD or other standard string formats
#         dt = pd.to_datetime(val_str, errors="coerce")
#         if pd.notna(dt):
#             return dt.strftime("%d/%m/%Y")

#         return val_str

#     df[col_name] = df[col_name].apply(convert_val)
#     return df


# #@st.cache_data(ttl=5)
# def fetch_data():
#     try:
#         response = requests.get(WEB_APP_URL, timeout=20).json()
#         if response.get("status") == "success":
#             master_df = pd.DataFrame(response.get("master", []))
#             history_df = pd.DataFrame(response.get("history", []))

#             # Format date columns to match Google Sheet DD/MM/YYYY format
#             master_df = clean_date_column(master_df, "Date")
#             history_df = clean_date_column(history_df, "Date")

#             return master_df, history_df
#     except Exception as e:
#         st.error(f"Failed to fetch data from backend: {e}")
#     return pd.DataFrame(), pd.DataFrame()


# def calculate_totals(pcs, category, conversion_rule, rate_val):
#     if pcs is None or rate_val is None or not conversion_rule:
#         return None, None

#     rule = str(conversion_rule).lower().strip()
#     total_box = 0.0

#     if "sheet * 2" in rule:
#         total_box = pcs * 2.0
#     elif "sheet * 1" in rule:
#         total_box = pcs * 1.0
#     elif "sheet / 2" in rule:
#         total_box = pcs / 2.0
#     elif "sheet * 6" in rule:
#         total_box = pcs * 6.0
#     elif "sheet * 8" in rule:
#         total_box = pcs * 8.0
#     elif "sheet * 16" in rule:
#         total_box = pcs * 16.0
#     elif "sheet * 9" in rule:
#         total_box = pcs * 9.0
#     else:
#         total_box = float(pcs)

#     # Inner and Label categories charge per sheet; Mini and NF charge per box
#     if str(category).strip().lower() in ["inner", "label"]:
#         total_charge = pcs * rate_val
#     else:
#         total_charge = total_box * rate_val

#     return round(total_box, 2), round(total_charge, 2)


# master_df, history_df = fetch_data()

# st.markdown("---")
# st.subheader("📦 Production Stock Tracker")

# tab1, tab2, tab3 = st.tabs(["⚡ Record Entry", "📋 Master Stock", "📜 History Log"])

# # ------------------------------------------------------
# # Tab 1: Live Interactive Record Entry (No st.form)
# # ------------------------------------------------------
# with tab1:
#     st.subheader("Add Production Record")

#     entry_date = st.date_input("Select Entry Date *", value=date.today())

#     avail_companies = (
#         sorted(list(set(master_df["Company"].dropna().astype(str).str.strip())))
#         if not master_df.empty and "Company" in master_df.columns
#         else []
#     )

#     col_sel1, col_sel2 = st.columns(2)
#     with col_sel1:
#         sel_company = st.selectbox(
#             "Select Company *",
#             ["Select Company...", "➕ Add New Company"] + avail_companies,
#         )

#     if sel_company == "➕ Add New Company":
#         final_company = st.text_input(
#             "Type New Company Name *", placeholder="Enter company name"
#         )
#         avail_products = []
#     elif sel_company != "Select Company...":
#         final_company = sel_company
#         comp_matched_df = master_df[master_df["Company"] == sel_company]
#         avail_products = sorted(
#             list(set(comp_matched_df["Product"].dropna().astype(str).str.strip()))
#         )
#     else:
#         final_company = ""
#         avail_products = []

#     with col_sel2:
#         if sel_company not in ["Select Company...", "➕ Add New Company"]:
#             sel_product = st.selectbox(
#                 "Select Product *",
#                 ["Select Product...", "➕ Add New Product"] + avail_products,
#             )
#         elif sel_company == "➕ Add New Company":
#             sel_product = "➕ Add New Product"
#         else:
#             sel_product = "Select Product..."

#     if sel_product == "➕ Add New Product":
#         final_product = st.text_input(
#             "Type New Product Name *", placeholder="Enter product name"
#         )
#     elif sel_product != "Select Product...":
#         final_product = sel_product
#     else:
#         final_product = ""

#     # Auto-fill preset values when selecting an existing product
#     default_cat = None
#     default_rule = ""
#     default_rate = None

#     if (
#         final_company
#         and final_product
#         and not master_df.empty
#         and sel_product != "➕ Add New Product"
#     ):
#         matched_item = master_df[
#             (master_df["Company"].astype(str).str.strip() == final_company)
#             & (master_df["Product"].astype(str).str.strip() == final_product)
#         ]
#         if not matched_item.empty:
#             default_cat = str(matched_item.iloc[0].get("Category", ""))
#             default_rule = str(
#                 matched_item.iloc[0].get("Sheet to Box or Inner", "")
#             )
#             raw_rate = str(matched_item.iloc[0].get("Rate (Rs)", ""))
#             try:
#                 default_rate = float(raw_rate.split("/")[0].strip())
#             except (ValueError, TypeError, AttributeError):
#                 default_rate = None

#     st.markdown("---")

#     col_f1, col_f2 = st.columns(2)

#     categories = ["Select Category...", "Mini", "Inner", "NF", "Label"]
#     cat_index = (
#         categories.index(default_cat) if default_cat in categories else 0
#     )

#     with col_f1:
#         category_val = st.selectbox("Category *", categories, index=cat_index)
#         sheet_to_box_val = st.text_input(
#             "Sheet to Box or Inner *",
#             value=default_rule,
#             placeholder="e.g. sheet * 2 = box",
#         )
#         pcs_val = st.number_input(
#             "Number of sheet (PCS) *",
#             min_value=1,
#             step=1,
#             value=None,
#             placeholder="Enter sheet quantity",
#         )

#     with col_f2:
#         rate_val = st.number_input(
#             "Rate (Rs) *",
#             min_value=0.0,
#             step=0.01,
#             value=default_rate,
#             placeholder="Enter rate",
#         )

#         # Calculate live outputs immediately on widget value changes
#         calc_box, calc_charge = calculate_totals(
#             pcs_val,
#             category_val if category_val != "Select Category..." else "",
#             sheet_to_box_val,
#             rate_val,
#         )

#         total_box_val = st.number_input(
#             "TotalBox/Inner/Sheet *",
#             min_value=0.0,
#             step=0.1,
#             value=calc_box,
#             placeholder="Auto-calculated or enter value",
#         )
#         total_charge_val = st.number_input(
#             "Total Processing Charge (Rs) *",
#             min_value=0.0,
#             step=0.1,
#             value=calc_charge,
#             placeholder="Auto-calculated or enter value",
#         )

#     st.write("")
#     submitted = st.button("Submit Production Entry", type="primary")

#     if submitted:
#         if not final_company or not final_product:
#             st.warning("⚠️ Please select or specify Company and Product.")
#         elif category_val == "Select Category...":
#             st.warning("⚠️ Please select a Category.")
#         elif pcs_val is None:
#             st.warning("⚠️ Please enter Number of sheet (PCS).")
#         elif rate_val is None:
#             st.warning("⚠️ Please enter Rate (Rs).")
#         else:
#             payload = {
#                 "Date": entry_date.strftime("%d/%m/%Y"),
#                 "Company": final_company.strip(),
#                 "Product": final_product.strip(),
#                 "PCS": int(pcs_val),
#                 "Category": category_val,
#                 "SheetToBox": sheet_to_box_val.strip(),
#                 "TotalBox/Inner/Sheet": float(
#                     total_box_val if total_box_val is not None else 0.0
#                 ),
#                 "Rate": float(rate_val),
#                 "TotalCharge": float(
#                     total_charge_val if total_charge_val is not None else 0.0
#                 ),
#             }

#             with st.spinner("Writing to Google Sheets..."):
#                 try:
#                     res = requests.post(
#                         WEB_APP_URL, json=payload, allow_redirects=True, timeout=30
#                     )
#                     if (
#                         res.status_code == 200
#                         and res.json().get("status") == "success"
#                     ):
#                         st.success("✅ Entry added successfully!")
#                         st.cache_data.clear()
#                         st.rerun()
#                     else:
#                         st.error(
#                             f"❌ Script error: {res.json().get('message', 'Unknown error')}"
#                         )
#                 except Exception as err:
#                     st.error(f"❌ Network error: {err}")

# # ------------------------------------------------------
# # Tab 2: Master Stock Summary
# # ------------------------------------------------------
# with tab2:
#     st.subheader("📋 Current Master Stock (Production_Stock)")
#     if not master_df.empty:
#         st.dataframe(master_df, use_container_width=True, hide_index=True)
#     else:
#         st.info("No master records available.")

# # ------------------------------------------------------
# # Tab 3: History Log
# # ------------------------------------------------------
# with tab3:
#     st.subheader("📜 Production History Log (Production_Stock_H)")
#     if not history_df.empty:
#         st.dataframe(history_df, use_container_width=True, hide_index=True)
#     else:
#         st.info("No history log records available.")

################------------Unloading--------------#####################

unloading_sheet = connect_unloading_sheet()

#@st.cache_data(ttl=10)  # Shorter TTL cache allows manual deletions to sync quickly
def load_unloading_data():
    records = unloading_sheet.get_all_records()
    if not records:
        return pd.DataFrame(columns=COLUMNS5)
    df = pd.DataFrame(records)
    df.columns = df.columns.str.strip()
    for col in COLUMNS5:
        if col not in df.columns: 
            df[col] = 0.0 if col == "Amount" else ""
    return df[COLUMNS5]

# Load active tracker data rows from the new sheet
unloading_df = load_unloading_data()

st.markdown("---")
st.subheader("🚛 Miscellaneous Unloading Expense Ledger")
key_suffix_unload = st.session_state.form_key

col_u1, col_u2, col_u3 = st.columns([1.5, 2, 3])

with col_u1:
    unload_date = st.date_input("Expense Date", value=date.today(), key=f"unload_date_{key_suffix_unload}")

with col_u2:
    unload_amount = st.number_input(
        "Amount (₹) *", 
        min_value=0.0, 
        value=0.0, 
        step=50.0, 
        format="%.2f", 
        key=f"unload_amt_{key_suffix_unload}"
    )

with col_u3:
    unload_remark = st.text_input("Remark / Details", key=f"unload_rem_{key_suffix_unload}")

# Form Submission Action Logic
if st.button("Submit Unloading Entry", type="primary", key="btn_submit_unloading"):
    if unload_amount <= 0.0:
        st.warning("Please enter an amount greater than zero.")
    else:
        # Appends items strictly to the rows of Worksheet 5: Unloading
        unloading_sheet.append_row([
            unload_date.strftime("%d/%m/%Y"),
            round(unload_amount, 2),
            unload_remark.strip()
        ])
        
        st.cache_data.clear()  # Clear memory cache so data refreshes instantly
        st.session_state.submit_success = True
        st.session_state.form_key += 1
        st.rerun()

# ======================================================
# Real-Time Unloading Sheet Data Table Record Viewer
# ======================================================
st.markdown("### 📋 Logged Unloading Entries")

if unloading_df.empty:
    st.info("No recorded unloading expense records found.")
else:
    # 1. Real-time metric summary tally calculation box
    total_unloading_spent = pd.to_numeric(unloading_df["Amount"], errors="coerce").sum()
    st.metric("Total Unloading Expenses Applied", f"₹ {total_unloading_spent:,.2f}")
    
    # 2. Interactive Data View window 
    st.dataframe(
        unloading_df,
        column_config={
            "Amount": st.column_config.NumberColumn(format="₹ %.2f")
        },
        use_container_width=True,
        hide_index=True
    )

# ####################################### Paper Rill Stock ######################################

# # ------------------------------------------------------
# # Google Apps Script API Configuration
# # ------------------------------------------------------
# APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbxgc7mva9mumxyU37aaKmTGkcBM4BPGNq1kVCKauv5U-TiMWJ8RhiDPNPxy4gzcFeXe/exec"

# COLUMNS_MASTER = [
#     "Size",
#     "GSM",
#     "BF",
#     "Quantity",
#     "Weight",
#     "Breakup_Weight",
#     "Remark",
# ]
# COLUMNS_HISTORY = [
#     "Date",
#     "Type",
#     "Size",
#     "GSM",
#     "BF",
#     "Quantity",
#     "Weight",
#     "Breakup_Weight",
#     "Remark",
# ]


# # ------------------------------------------------------
# # Helpers: Breakup Weight Processing & Callbacks
# # ------------------------------------------------------
# def parse_breakup_weights(breakup_str):
#     """Parses a string like '12.5, 15.0, 10.2' into a total weight sum and count.
#     Returns (total_sum, count, cleaned_str)
#     """
#     if not breakup_str or not str(breakup_str).strip():
#         return 0.0, 0, ""

#     parts = [p.strip() for p in str(breakup_str).split(",") if p.strip()]
#     valid_weights = []

#     for p in parts:
#         try:
#             val = float(p)
#             if val > 0:
#                 valid_weights.append(val)
#         except ValueError:
#             continue

#     total_sum = sum(valid_weights)
#     cleaned_str = ", ".join([f"{w:.2f}" for w in valid_weights])
#     return round(total_sum, 2), len(valid_weights), cleaned_str


# def sync_mod_breakup():
#     """Callback to auto-sum and auto-count for Existing Stock updates"""
#     key_suf = st.session_state.form_key
#     raw = st.session_state.get(f"bk_mod_{key_suf}", "")

#     # Only override the numbers if there is actually breakup text entered
#     if raw.strip():
#         calc_w, calc_q, _ = parse_breakup_weights(raw)
#         st.session_state[f"q_mod_{key_suf}"] = int(calc_q)
#         st.session_state[f"w_mod_{key_suf}"] = float(calc_w)


# def sync_new_breakup():
#     """Callback to auto-sum and auto-count for New Stock additions"""
#     key_suf = st.session_state.form_key
#     raw = st.session_state.get(f"bk_new_{key_suf}", "")

#     # Only override the numbers if there is actually breakup text entered
#     if raw.strip():
#         calc_w, calc_q, _ = parse_breakup_weights(raw)
#         st.session_state[f"q_new_{key_suf}"] = int(calc_q)
#         st.session_state[f"w_new_{key_suf}"] = float(calc_w)


# def update_master_breakup(curr_breakup_str, txn_breakup_str, action_type):
#     _, _, cleaned_curr = parse_breakup_weights(curr_breakup_str)
#     curr_list = (
#         [float(x.strip()) for x in cleaned_curr.split(",") if x.strip()]
#         if cleaned_curr
#         else []
#     )

#     _, _, cleaned_txn = parse_breakup_weights(txn_breakup_str)
#     txn_list = (
#         [float(x.strip()) for x in cleaned_txn.split(",") if x.strip()]
#         if cleaned_txn
#         else []
#     )

#     missing_weights = []

#     if action_type == "Purchased (+)":
#         updated_list = curr_list + txn_list
#     else:  # "Used (-)"
#         updated_list = list(curr_list)
#         for item in txn_list:
#             match_idx = None
#             for idx, val in enumerate(updated_list):
#                 if abs(val - item) < 0.01:
#                     match_idx = idx
#                     break
#             if match_idx is not None:
#                 updated_list.pop(match_idx)
#             else:
#                 missing_weights.append(item)

#     updated_str = ", ".join([f"{w:.2f}" for w in updated_list])
#     return updated_str, missing_weights


# # ------------------------------------------------------
# # Load Data via Apps Script
# # ------------------------------------------------------
# #@st.cache_data(ttl=5)
# def fetch_all_data():
#     try:
#         response = requests.get(
#             f"{APPS_SCRIPT_URL}?action=read_all", allow_redirects=True, timeout=30
#         )

#         if "text/html" in response.headers.get("Content-Type", ""):
#             st.error(
#                 "⚠️ Google returned HTML instead of JSON. Ensure Web App access is"
#                 " set to 'Anyone'."
#             )
#             return pd.DataFrame(columns=COLUMNS_MASTER), pd.DataFrame(
#                 columns=COLUMNS_HISTORY
#             )

#         data = response.json()
#         master_df = pd.DataFrame(data.get("master", []))
#         history_df = pd.DataFrame(data.get("history", []))

#         for col in COLUMNS_MASTER:
#             if col not in master_df.columns:
#                 master_df[col] = 0 if col in ["Quantity", "Weight"] else ""

#         for col in COLUMNS_HISTORY:
#             if col not in history_df.columns:
#                 history_df[col] = 0 if col in ["Quantity", "Weight"] else ""

#         return master_df[COLUMNS_MASTER], history_df[COLUMNS_HISTORY]

#     except Exception as e:
#         st.error(f"Error connecting to Apps Script API: {e}")
#         return pd.DataFrame(columns=COLUMNS_MASTER), pd.DataFrame(
#             columns=COLUMNS_HISTORY
#         )


# # ------------------------------------------------------
# # Submit Record via Apps Script
# # ------------------------------------------------------
# # def get_retry_session():
# #    session = requests.Session()
# #    retries = Retry(
# #        total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504]
# #    )
# #    session.mount("https://", HTTPAdapter(max_retries=retries))
# #    return session

# # def send_update_to_sheet(params):
# #    try:
# #      session = get_retry_session()
# #      # Increased timeout to 45 seconds to accommodate Google Apps Script cold starts
# #      res = session.get(APPS_SCRIPT_URL, params=params, timeout=45)
# #      res_data = res.json()
# #
# #      if res_data.get("status") == "success":
# #        st.toast("✅ Stock updated successfully!")
# #        st.cache_data.clear()
# #        st.session_state.form_key += 1
# #        st.rerun()
# #      else:
# #        err_msg = res_data.get("message", "Unknown script error.")
# #        st.error(f"Backend Error: {err_msg}")
# #    except requests.exceptions.Timeout:
# #      st.error(
# #          "⏰ Request timed out. Google Script took too long to respond. Please"
# #          " check your sheet."
# #      )
# #    except Exception as e:
# #      st.error(f"Transaction failed: {e}")


# def send_update_to_sheet(payload):
#     try:
#         res = requests.post(APPS_SCRIPT_URL, json=payload, allow_redirects=True, timeout=60)

#         if "text/html" in res.headers.get("Content-Type", ""):
#             st.error("⚠️ Failed to update: Received HTML response. Check Web App URL permissions.")
#             return

#         res_data = res.json()

#         if res_data.get("status") == "success":
#             st.toast("✅ Updated successfully!")
#             st.cache_data.clear()
#             st.session_state.form_key += 1
#             st.rerun()
#         else:
#             st.error(f"❌ Apps Script Error: {res_data.get('message', 'Unknown Error')}")

#     except Exception as e:
#         st.error(f"Failed to send update: {e}")


# # ------------------------------------------------------
# # Main Application Flow
# # ------------------------------------------------------
# rill_df, history_df = fetch_all_data()

# st.markdown("---")
# st.subheader("📜 Paper Rill Stock Ledger & Audit Log")

# with st.expander("📐 Quick CM to Inches Converter"):
#     cm_input = st.number_input(
#         "Enter Size in CM",
#         min_value=0.0,
#         step=0.1,
#         format="%.2f",
#         key="standalone_cm_converter",
#     )
#     if cm_input > 0:
#         inch_result = round(cm_input / 2.54, 2)
#         st.success(f"**{cm_input:.2f} cm** = **{inch_result:.2f} Inches**")

# if "form_key" not in st.session_state:
#     st.session_state.form_key = 0
# key_suffix_rill = st.session_state.form_key

# tab_entry, tab_history = st.tabs(["⚡ Record Entry", "📜 History Log"])

# # ------------------------------------------------------
# # Tab 1: Record Entry
# # ------------------------------------------------------
# with tab_entry:
#     st.markdown("##### 🔍 Select Product Specifications (Auto-Fills Details or Add New)")

#     avail_sizes = (
#         sorted(list(set(rill_df["Size"].astype(str).str.strip().unique())))
#         if not rill_df.empty
#         else []
#     )
#     avail_gsms = (
#         sorted(list(set(rill_df["GSM"].astype(str).str.strip().unique())))
#         if not rill_df.empty
#         else []
#     )
#     avail_bfs = (
#         sorted(list(set(rill_df["BF"].astype(str).str.strip().unique())))
#         if not rill_df.empty
#         else []
#     )

#     col_s1, col_s2, col_s3 = st.columns(3)

#     with col_s1:
#         sel_sz = st.selectbox(
#             "Size *",
#             options=["Select Size...", "➕ Add New..."] + avail_sizes,
#             key=f"sheet_sz_{key_suffix_rill}",
#         )
#         if sel_sz == "➕ Add New...":
#             final_size = st.text_input("Type New Size *", key=f"new_sz_{key_suffix_rill}")
#         else:
#             final_size = sel_sz if sel_sz != "Select Size..." else ""

#     with col_s2:
#         sel_gsm = st.selectbox(
#             "GSM *",
#             options=["Select GSM...", "➕ Add New..."] + avail_gsms,
#             key=f"sheet_gsm_{key_suffix_rill}",
#         )
#         if sel_gsm == "➕ Add New...":
#             final_gsm = st.text_input("Type New GSM *", key=f"new_gsm_{key_suffix_rill}")
#         else:
#             final_gsm = sel_gsm if sel_gsm != "Select GSM..." else ""

#     with col_s3:
#         sel_bf = st.selectbox(
#             "BF *",
#             options=["Select BF...", "➕ Add New..."] + avail_bfs,
#             key=f"sheet_bf_{key_suffix_rill}",
#         )
#         if sel_bf == "➕ Add New...":
#             final_bf = st.text_input("Type New BF *", key=f"new_bf_{key_suffix_rill}")
#         else:
#             final_bf = sel_bf if sel_bf != "Select BF..." else ""

#     has_unselected = not (final_size and final_gsm and final_bf)

#     if has_unselected:
#         st.info("👆 Please select or type all details to proceed.")
#     else:
#         match_df = rill_df[
#             (rill_df["Size"].astype(str).str.strip() == final_size.strip())
#             & (rill_df["GSM"].astype(str).str.strip() == final_gsm.strip())
#             & (rill_df["BF"].astype(str).str.strip() == final_bf.strip())
#         ]

#         # ==========================================
#         # MODE A: UPDATE EXISTING STOCK
#         # ==========================================
#         if not match_df.empty:
#             curr_qty = int(pd.to_numeric(match_df["Quantity"]).sum())
#             curr_weight = float(pd.to_numeric(match_df["Weight"]).sum())
#             curr_breakup = str(match_df.iloc[0]["Breakup_Weight"])
#             display_breakup = curr_breakup if curr_breakup.strip() else "None"

#             st.success(
#                 f"📌 **Selected Spec:** {final_size} Size | {final_gsm} GSM |"
#                 f" {final_bf} BF  \n⚡ **Current Stock:** {curr_qty} Rolls | **Weight:**"
#                 f" {curr_weight:.2f} kg  \n📦 **Available Breakup Weights:**"
#                 f" {display_breakup}"
#             )

#             action_type = st.radio(
#                 "Transaction Type", ["Purchased (+)", "Used (-)"], index=None, horizontal=True, key=f"tab1_type_{key_suffix_rill}"
#             )

#             col_m1, col_m2 = st.columns([1.5, 4.5])
#             with col_m1:
#                 txn_date = st.date_input(
#                     "Date", value=date.today(), key=f"dt_mod_{key_suffix_rill}"
#                 )
#             with col_m2:
#                 raw_breakup = st.text_input(
#                     "Breakup Weight Entry (kg)",
#                     placeholder="e.g. 25.5, 30.0, 28.2",
#                     help="Enter weights separated by commas.",
#                     key=f"bk_mod_{key_suffix_rill}",
#                     on_change=sync_mod_breakup,
#                 )

#             _, _, clean_breakup_str = parse_breakup_weights(raw_breakup)
#             new_master_breakup, missing_weights = update_master_breakup(
#                 curr_breakup, raw_breakup, action_type
#             )

#             # Initialize states so the callbacks can safely overwrite them
#             if f"q_mod_{key_suffix_rill}" not in st.session_state:
#                 st.session_state[f"q_mod_{key_suffix_rill}"] = 0
#             if f"w_mod_{key_suffix_rill}" not in st.session_state:
#                 st.session_state[f"w_mod_{key_suffix_rill}"] = 0.0

#             col_m4, col_m5, col_m6 = st.columns([1.5, 1.5, 3])
#             with col_m4:
#                 qty_change = st.number_input(
#                     "Qty (Rills) *",
#                     min_value=0,
#                     step=1,
#                     key=f"q_mod_{key_suffix_rill}",
#                 )
#             with col_m5:
#                 weight_change = st.number_input(
#                     "Total Weight (kg) *",
#                     min_value=0.0,
#                     step=0.1,
#                     format="%.2f",
#                     key=f"w_mod_{key_suffix_rill}",
#                 )
#             with col_m6:
#                 new_remark = st.text_input(
#                     "Remark", value="", key=f"r_mod_{key_suffix_rill}"
#                 )

#             final_qty = (
#                 curr_qty + qty_change
#                 if action_type == "Purchased (+)"
#                 else curr_qty - qty_change
#             )
#             final_weight = (
#                 curr_weight + weight_change
#                 if action_type == "Purchased (+)"
#                 else curr_weight - weight_change
#             )

#             if st.button("Submit Record", type="primary", key="btn_update_rill"):
#                 if action_type is None:
#                     st.warning("Please select a Transaction Type (Purchased or Used) before submitting.")
#                 elif action_type == "Used (-)" and qty_change > curr_qty:
#                     st.warning(f"Cannot subtract {qty_change} rills! Available stock is only {curr_qty} rills.")
#                 elif action_type == "Used (-)" and weight_change > curr_weight:
#                     st.warning(f"Cannot subtract {weight_change:.2f} kg! Available weight is only {curr_weight:.2f} kg.")
#                 elif qty_change == 0 and weight_change == 0:
#                     st.warning("Please enter weight breakups or a non-zero quantity/weight.")
#                 else:
#                     if action_type == "Used (-)" and missing_weights:
#                         missing_str = ", ".join([f"{w:.2f}" for w in missing_weights])
#                         st.info(f"ℹ️ Note: Weight(s) [{missing_str}] were not originally in the stock breakup list.")

#                     payload = {
#                         "action": "update_stock",
#                         "date": txn_date.strftime("%d/%m/%Y"),
#                         "type": "Purchased" if action_type == "Purchased (+)" else "Used",
#                         "size": final_size.strip(),
#                         "gsm": final_gsm.strip(),
#                         "bf": final_bf.strip(),
#                         "qty_change": int(qty_change),
#                         "weight_change": float(weight_change),
#                         "new_qty": int(final_qty),
#                         "new_weight": float(final_weight),
#                         "breakup_weight": clean_breakup_str,
#                         "new_breakup_weight": new_master_breakup,
#                         "remark": new_remark.strip(),
#                     }
#                     with st.spinner("Updating stock entry... Please wait."):
#                         send_update_to_sheet(payload)

#         # ==========================================
#         # MODE B: ADD NEW ITEM
#         # ==========================================
#         else:
#             st.warning("💡 **New Combination Detected:** Create this new specification below.")
#             st.markdown("##### 📝 Initial Stock Entry for New Specification")

#             col_n1, col_n2 = st.columns([1.5, 4.5])
#             with col_n1:
#                 txn_date = st.date_input(
#                     "Date", value=date.today(), key=f"dt_new_{key_suffix_rill}"
#                 )
#             with col_n2:
#                 raw_breakup_new = st.text_input(
#                     "Breakup Weight Entry (kg)",
#                     placeholder="e.g. 25.5, 30.0, 28.2",
#                     help="Optional: Enter initial weights separated by commas.",
#                     key=f"bk_new_{key_suffix_rill}",
#                     on_change=sync_new_breakup,
#                 )

#             _, _, clean_breakup_new = parse_breakup_weights(raw_breakup_new)

#             # Initialize states so the callbacks can safely overwrite them
#             if f"q_new_{key_suffix_rill}" not in st.session_state:
#                 st.session_state[f"q_new_{key_suffix_rill}"] = 0
#             if f"w_new_{key_suffix_rill}" not in st.session_state:
#                 st.session_state[f"w_new_{key_suffix_rill}"] = 0.0

#             col_n3, col_n4, col_n5 = st.columns([1.5, 1.5, 3])
#             with col_n3:
#                 new_initial_qty = st.number_input(
#                     "Initial Quantity *",
#                     min_value=0,
#                     step=1,
#                     key=f"q_new_{key_suffix_rill}",
#                 )
#             with col_n4:
#                 new_weight = st.number_input(
#                     "Initial Weight (kg) *",
#                     min_value=0.0,
#                     step=0.1,
#                     format="%.2f",
#                     key=f"w_new_{key_suffix_rill}",
#                 )
#             with col_n5:
#                 new_remark_text = st.text_input(
#                     "Remark", key=f"r_new_{key_suffix_rill}"
#                 )

#             if st.button("Save New Stock Item", type="primary", key="btn_add_new_rill"):
#                 clean_size = final_size.strip()
#                 clean_gsm = final_gsm.strip()
#                 clean_bf = final_bf.strip()

#                 if not clean_size or not clean_gsm or not clean_bf:
#                     st.warning("Please fill in Size, GSM, and BF.")
#                 elif new_initial_qty <= 0 and new_weight <= 0:
#                     st.warning("Please enter an initial Quantity or Weight greater than 0.")
#                 else:
#                     payload = {
#                         "action": "add_new",
#                         "date": txn_date.strftime("%d/%m/%Y"),
#                         "type": "Purchased",
#                         "size": clean_size,
#                         "gsm": clean_gsm,
#                         "bf": clean_bf,
#                         "qty": int(new_initial_qty),
#                         "weight": float(new_weight),
#                         "qty_change": int(new_initial_qty),
#                         "weight_change": float(new_weight),
#                         "new_qty": int(new_initial_qty),
#                         "new_weight": float(new_weight),
#                         "breakup_weight": clean_breakup_new,
#                         "new_breakup_weight": clean_breakup_new,
#                         "remark": f"Initial Stock - {new_remark_text.strip()}".strip(" -"),
#                     }
#                     with st.spinner("Saving new stock item... Please wait."):
#                         send_update_to_sheet(payload)

#     # Display Stock Summary (Out of if/else block)
#     st.markdown("### 📋 Current Stock Summary")
#     st.dataframe(rill_df, use_container_width=True, hide_index=True)


# # ------------------------------------------------------
# # Tab 2: Record History Log View
# # ------------------------------------------------------
# with tab_history:
#     st.markdown("### 📜 Detailed Record History Log")

#     if history_df.empty:
#         st.info("No record history available yet.")
#     else:
#         filtered_df = history_df.copy()

#         # Data Cleaning
#         filtered_df["Date"] = (
#             filtered_df["Date"].astype(str).str.replace("'", "").str.strip()
#         )
#         filtered_df["Type"] = filtered_df["Type"].astype(str).str.strip()
#         filtered_df["Size"] = filtered_df["Size"].astype(str).str.strip()
#         filtered_df["GSM"] = filtered_df["GSM"].astype(str).str.strip()
#         filtered_df["BF"] = filtered_df["BF"].astype(str).str.strip()

#         filtered_df["Quantity"] = (
#             pd.to_numeric(filtered_df["Quantity"], errors="coerce")
#             .fillna(0)
#             .astype(int)
#         )
#         filtered_df["Weight"] = (
#             pd.to_numeric(filtered_df["Weight"], errors="coerce")
#             .fillna(0.0)
#             .astype(float)
#         )
#         filtered_df["Breakup_Weight"] = (
#             filtered_df["Breakup_Weight"]
#             .astype(str)
#             .replace("nan", "")
#             .str.strip()
#         )
#         filtered_df["Remark"] = (
#             filtered_df["Remark"].astype(str).replace("nan", "").str.strip()
#         )

#         parsed_dates = pd.to_datetime(
#             filtered_df["Date"], dayfirst=True, format="mixed", errors="coerce"
#         ).dt.date
#         valid_dates = parsed_dates.dropna()
#         min_date = valid_dates.min() if not valid_dates.empty else date.today()
#         max_date = valid_dates.max() if not valid_dates.empty else date.today()

#         col_h1, col_h2, col_h3, col_h4 = st.columns(4)
#         with col_h1:
#             date_range = st.date_input(
#                 "Filter Date Range",
#                 value=(min_date, max_date),
#                 key=f"rill_hist_filter_date_{key_suffix_rill}",
#             )
#         with col_h2:
#             filter_type = st.multiselect(
#                 "Filter Action Type",
#                 options=["Purchased", "Used"],
#                 default=["Purchased", "Used"],
#                 key=f"rill_hist_filter_type_{key_suffix_rill}",
#             )
#         with col_h3:
#             filter_size = st.multiselect(
#                 "Filter Size",
#                 options=sorted(filtered_df["Size"].unique()),
#                 key=f"rill_hist_filter_size_{key_suffix_rill}",
#             )
#         with col_h4:
#             search_text = st.text_input(
#                 "Search Remarks/Breakups/Specs",
#                 key=f"rill_hist_search_{key_suffix_rill}",
#             )

#         if date_range:
#             if isinstance(date_range, (tuple, list)):
#                 if len(date_range) == 2:
#                     start_d, end_d = date_range
#                     filtered_df = filtered_df[
#                         (parsed_dates >= start_d) & (parsed_dates <= end_d)
#                     ]
#                 elif len(date_range) == 1:
#                     start_d = date_range[0]
#                     filtered_df = filtered_df[parsed_dates >= start_d]
#             elif isinstance(date_range, date):
#                 filtered_df = filtered_df[parsed_dates == date_range]

#         if filter_type:
#             filtered_df = filtered_df[filtered_df["Type"].isin(filter_type)]
#         if filter_size:
#             filtered_df = filtered_df[filtered_df["Size"].isin(filter_size)]
#         if search_text:
#             filtered_df = filtered_df[
#                 filtered_df["Remark"].str.contains(search_text, case=False)
#                 | filtered_df["Breakup_Weight"].str.contains(search_text, case=False)
#                 | filtered_df["Size"].str.contains(search_text, case=False)
#             ]

#         st.dataframe(
#             filtered_df,
#             column_config={
#                 "Quantity": st.column_config.NumberColumn(
#                     "Quantity (Rolls)", format="%d"
#                 ),
#                 "Weight": st.column_config.NumberColumn(
#                     "Weight (kg)", format="%.2f"
#                 ),
#                 "Breakup_Weight": st.column_config.TextColumn(
#                     "Breakup Weight Entry"
#                 ),
#             },
#             use_container_width=True,
#             hide_index=True,
#         )
      
# ================================================================================================
####################################### Paper Sheet Stock #######################################
# ================================================================================================
# # --- Standalone Converter Tool ---
# with st.expander("📐 Quick CM to Inches Converter"):
#     col_cm1, col_cm2 = st.columns(2)

#     with col_cm1:
#         h_cm = st.number_input(
#             "Width (CM)",
#             min_value=0.0,
#             step=0.1,
#             format="%.2f",
#             key="standalone_h_cm_converter",
#         )

#     with col_cm2:
#         w_cm = st.number_input(
#             "Length (CM)",
#             min_value=0.0,
#             step=0.1,
#             format="%.2f",
#             key="standalone_w_cm_converter",
#         )

#     if h_cm > 0 or w_cm > 0:
#         h_inch = round(h_cm / 2.54, 2)
#         w_inch = round(w_cm / 2.54, 2)

#         st.success(
#             f"**Converted Dimensions:** {h_inch:.2f}″ (W) × {w_inch:.2f}″ (L)\n\n"
#             f"*Original:* {h_cm:.2f} cm × {w_cm:.2f} cm"
#         )

# APPS_SCRIPT_URL = "https://script.google.com/macros/s/AKfycbyNDd8Zybovl7rso9STNpyqmqxQRUZC80h_qo59UA03iGDYLiWmEJLnGqlG2KFWXPMT/exec"

# COLUMNS_MASTER = [
#     "Product", "Width", "Length", "GSM", "Grus", "Pcs", "Challan Weight", "Remark"
# ]

# COLUMNS_HISTORY = [
#     "Date", "Type", "Product", "Width", "Length", "GSM", "Grus", "Pcs", 
#     "Challan Weight", "Weight", "Diff Weight", "Remark"
# ]

# def clean_date_column(df, col_name="Date"):
#     if df.empty or col_name not in df.columns:
#         return df
#     def convert_val(val):
#         if pd.isna(val) or str(val).strip() == "": return ""
#         val_str = str(val).strip()
#         if "T" in val_str or "Z" in val_str:
#             dt = pd.to_datetime(val_str, errors="coerce", utc=True)
#             if pd.notna(dt): return dt.tz_convert("Asia/Kolkata").strftime("%d/%m/%Y")
#         try:
#             dt = pd.to_datetime(val_str, format="%d/%m/%Y", errors="coerce")
#             if pd.notna(dt): return dt.strftime("%d/%m/%Y")
#         except Exception:
#             pass
#         dt = pd.to_datetime(val_str, errors="coerce")
#         if pd.notna(dt): return dt.strftime("%d/%m/%Y")
#         return val_str
#     df[col_name] = df[col_name].apply(convert_val)
#     return df

# def get_calc_weight(w, l, gsm, pcs):
#     try:
#         return round((((float(w) * float(l) * float(gsm)) / 1550) / 1000) * int(pcs), 3)
#     except (ValueError, TypeError, ZeroDivisionError):
#         return 0.000

# def get_calc_pcs(w, l, gsm, weight):
#     try:
#         return int(round((float(weight) * 1000 * 1550) / (float(w) * float(l) * float(gsm))))
#     except (ValueError, TypeError, ZeroDivisionError):
#         return 0

# # Sync Callbacks (ONLY ACTIVE IN 'USED' MODE - PURCHASED IS UNTOUCHED)
# def sync_grus(w, l, gsm, action_type):
#     k = st.session_state.form_key
#     g = st.session_state.get(f"g_{k}", 0.0)
#     pcs = int(round(g * 144))
#     st.session_state[f"p_{k}"] = pcs
#     if action_type == "Used":
#         st.session_state[f"cw_{k}"] = get_calc_weight(w, l, gsm, pcs)

# def sync_pcs(w, l, gsm, action_type):
#     k = st.session_state.form_key
#     pcs = st.session_state.get(f"p_{k}", 0)
#     st.session_state[f"g_{k}"] = round(float(pcs) / 144.0, 2)
#     if action_type == "Used":
#         st.session_state[f"cw_{k}"] = get_calc_weight(w, l, gsm, pcs)

# def sync_weight(w, l, gsm, action_type):
#     if action_type == "Used":
#         k = st.session_state.form_key
#         wt = st.session_state.get(f"cw_{k}", 0.0)
#         pcs = get_calc_pcs(w, l, gsm, wt)
#         st.session_state[f"p_{k}"] = pcs
#         st.session_state[f"g_{k}"] = round(float(pcs) / 144.0, 2)

# @st.cache_data(ttl=5)
# def fetch_all_data():
#     try:
#         response = requests.get(f"{APPS_SCRIPT_URL}?action=read_all", timeout=20)
#         data = response.json()
#         master_df = pd.DataFrame(data.get("master", []))
#         history_df = pd.DataFrame(data.get("history", []))
#         history_df = clean_date_column(history_df, "Date")

#         for col in COLUMNS_MASTER:
#             if col not in master_df.columns:
#                 master_df[col] = 0.0 if col in ["Grus", "Pcs", "Challan Weight"] else ""
#         for col in COLUMNS_HISTORY:
#             if col not in history_df.columns:
#                 history_df[col] = 0.0 if col in ["Grus", "Pcs", "Weight", "Challan Weight", "Diff Weight"] else ""
#         return master_df[COLUMNS_MASTER], history_df[COLUMNS_HISTORY]
#     except Exception:
#         return pd.DataFrame(columns=COLUMNS_MASTER), pd.DataFrame(columns=COLUMNS_HISTORY)

# def send_update_to_sheet(params):
#     try:
#         res = requests.get(APPS_SCRIPT_URL, params=params, timeout=20)
#         if res.json().get("status") == "success":
#             st.toast("✅ Stock updated successfully!")
#             st.cache_data.clear()
#             st.session_state.form_key += 1
#             st.rerun()
#         else:
#             st.error(f"Backend Error: {res.json().get('message')}")
#     except Exception as e:
#         st.error(f"Transaction failed: {e}")

# # Main Application Layout
# sheet_df, history_df = fetch_all_data()

# st.markdown("---")
# st.subheader("📄 Paper Sheet Stock Manager")

# if "form_key" not in st.session_state:
#     st.session_state.form_key = 0
# fk = st.session_state.form_key

# tab_entry, tab_history = st.tabs(["⚡ Record Transaction", "📜 Stock & History Log"])

# with tab_entry:
#     st.markdown("**Transaction Type & Date**")
#     col_t1, col_t2 = st.columns(2)
#     with col_t1:
#         action_type = st.radio("Transaction Type", ["Purchased", "Used"], horizontal=True, key=f"type_{fk}")
#     with col_t2:
#         txn_date = st.date_input("Date", value=date.today(), key=f"dt_{fk}")

#     st.markdown("---")
#     st.markdown("**🔍 Product & Specifications Selection**")
    
#     df_clean = sheet_df.copy()
#     for c in ["Product", "Width", "Length", "GSM"]:
#         df_clean[c] = df_clean[c].astype(str).str.strip()
    
#     def get_sel(key):
#         v = st.session_state.get(key, "")
#         return v if v and not v.startswith("Select") and v != "➕ Add New..." else None

#     cp = get_sel(f"sp_{fk}")
#     cw = get_sel(f"sw_{fk}")
#     cl = get_sel(f"sl_{fk}")
#     cg = get_sel(f"sg_{fk}")

#     def get_opts(col):
#         t = df_clean.copy()
#         if col != "Product" and cp: t = t[t["Product"] == cp]
#         if col != "Width" and cw: t = t[t["Width"] == cw]
#         if col != "Length" and cl: t = t[t["Length"] == cl]
#         if col != "GSM" and cg: t = t[t["GSM"] == cg]
#         return sorted(list(set(t[col].unique()))) if not t.empty else []

#     ap = get_opts("Product")
#     aw = get_opts("Width")
#     al = get_opts("Length")
#     ag = get_opts("GSM")

#     if len(ap) == 1 and not cp: st.session_state[f"sp_{fk}"] = ap[0]
#     if len(aw) == 1 and not cw: st.session_state[f"sw_{fk}"] = aw[0]
#     if len(al) == 1 and not cl: st.session_state[f"sl_{fk}"] = al[0]
#     if len(ag) == 1 and not cg: st.session_state[f"sg_{fk}"] = ag[0]

#     c1, c2, c3, c4 = st.columns(4)
#     with c1:
#         opts_p = ["Select Product...", "➕ Add New..."] + ap
#         sel_p = st.selectbox("Product", opts_p, key=f"sp_{fk}")
#         final_p = st.text_input("New Product", key=f"np_{fk}") if sel_p == "➕ Add New..." else (sel_p if sel_p != "Select Product..." else "")

#     with c2:
#         opts_w = ["Select Width...", "➕ Add New..."] + aw
#         sel_w = st.selectbox("Width", opts_w, key=f"sw_{fk}")
#         final_w = st.text_input("New Width", key=f"nw_{fk}") if sel_w == "➕ Add New..." else (sel_w if sel_w != "Select Width..." else "")

#     with c3:
#         opts_l = ["Select Length...", "➕ Add New..."] + al
#         sel_l = st.selectbox("Length", opts_l, key=f"sl_{fk}")
#         final_l = st.text_input("New Length", key=f"nl_{fk}") if sel_l == "➕ Add New..." else (sel_l if sel_l != "Select Length..." else "")

#     with c4:
#         opts_g = ["Select GSM...", "➕ Add New..."] + ag
#         sel_g = st.selectbox("GSM", opts_g, key=f"sg_{fk}")
#         final_g = st.text_input("New GSM", key=f"ng_{fk}") if sel_g == "➕ Add New..." else (sel_g if sel_g != "Select GSM..." else "")

#     if final_p and final_w and final_l and final_g:
#         match = df_clean[
#             (df_clean["Product"].str.lower() == final_p.lower()) & 
#             (pd.to_numeric(df_clean["Width"], errors='coerce') == float(final_w)) & 
#             (pd.to_numeric(df_clean["Length"], errors='coerce') == float(final_l)) & 
#             (pd.to_numeric(df_clean["GSM"], errors='coerce') == float(final_g))
#         ]
        
#         is_existing_item = not match.empty
#         curr_grus = float(pd.to_numeric(match["Grus"]).sum()) if is_existing_item else 0.0
#         curr_pcs = int(pd.to_numeric(match["Pcs"]).sum()) if is_existing_item else 0
#         curr_cw = float(pd.to_numeric(match["Challan Weight"]).sum()) if is_existing_item else 0.0

#         st.info(f"**Current Stock:** {curr_grus:.2f} Grus | {curr_pcs} Pcs | Challan Weight: {curr_cw:.3f} Kg")

#         st.markdown("---")
#         st.markdown("**📝 Entry Details**")

#         for key in [f"g_{fk}", f"p_{fk}", f"cw_{fk}"]:
#             if key not in st.session_state:
#                 st.session_state[key] = 0.0 if "g" in key or "cw" in key else 0

#         e1, e2, e3 = st.columns(3)
#         with e1:
#             grus_val = st.number_input("Grus", min_value=0.0, step=0.1, format="%.2f", key=f"g_{fk}", on_change=sync_grus, args=(final_w, final_l, final_g, action_type))
#         with e2:
#             pcs_val = st.number_input("Pcs (Grus × 144)", min_value=0, step=1, key=f"p_{fk}", on_change=sync_pcs, args=(final_w, final_l, final_g, action_type))
#         with e3:
#             # Vacant Input Field in Purchased Mode
#             cw_val = st.number_input("Challan Weight (Kg)", min_value=0.0, step=0.001, format="%.3f", key=f"cw_{fk}", on_change=sync_weight, args=(final_w, final_l, final_g, action_type))
        
#         wt_val = get_calc_weight(final_w, final_l, final_g, pcs_val)
#         diff_weight_calc = 0.0

#         if action_type == "Purchased":
#             diff_weight_calc = round(cw_val - wt_val, 3)
#             st.caption(f"Calculated Weight: **{wt_val:.3f} Kg** | Diff Weight (Challan - Calculated): **{diff_weight_calc:.3f} Kg**")
        
#         remark = st.text_input("Remark", key=f"rm_{fk}")

#         adj_check = False
#         if action_type == "Used":
#             rem_wt = round(curr_cw - cw_val, 3)
#             st.caption(f"Remaining / Extra Stock Weight after usage: **{rem_wt:.3f} Kg**")
#             if rem_wt != 0:
#                 adj_check = st.checkbox("Weight Adjustment (Adjust this remaining weight into 'Diff Weight' and clear stock)", key=f"adj_{fk}")
#                 if adj_check:
#                     st.warning(f"✅ {rem_wt:.3f} Kg will be logged as Diff Weight. Stock Challan Weight will become 0.000 Kg.")

#         if st.button("Submit Entry", type="primary", key=f"btn_{fk}"):
#             if grus_val == 0 and pcs_val == 0 and cw_val == 0:
#                 st.warning("Please specify a quantity higher than 0.")
#             elif action_type == "Used" and pcs_val > curr_pcs and not adj_check:
#                 st.error(f"Cannot subtract {pcs_val} Pcs. Available stock is only {curr_pcs} Pcs.")
#             elif action_type == "Used" and cw_val > curr_cw and not adj_check:
#                 st.error(f"Cannot subtract {cw_val:.3f} Kg. Available Challan stock is only {curr_cw:.3f} Kg.")
#             else:
#                 with st.spinner("Updating..."):
#                     if action_type == "Purchased":
#                         new_grus = curr_grus + grus_val
#                         new_pcs = curr_pcs + pcs_val
#                         new_cw = curr_cw + cw_val
#                         final_diff_weight = diff_weight_calc
#                     else: 
#                         new_grus = curr_grus - grus_val
#                         new_pcs = curr_pcs - pcs_val
#                         if adj_check:
#                             final_diff_weight = rem_wt
#                             new_cw = 0.0
#                             new_grus = 0.0
#                             new_pcs = 0
#                         else:
#                             final_diff_weight = 0.0
#                             new_cw = curr_cw - cw_val

#                     # If Challan Weight becomes 0 or less, reset everything to 0
#                     if new_cw <= 0:
#                         new_cw = 0.0
#                         new_grus = 0.0
#                         new_pcs = 0

#                     params = {
#                         "action": "update_stock",
#                         "date": txn_date.strftime("%d/%m/%Y"),
#                         "type": action_type,
#                         "product": final_p,
#                         "width": final_w,
#                         "length": final_l,
#                         "gsm": final_g,
#                         "grus_change": float(grus_val),
#                         "pcs_change": int(pcs_val),
#                         "weight_change": float(wt_val), 
#                         "challan_weight_change": float(cw_val),
#                         "diff_weight_change": float(final_diff_weight),
#                         "new_grus": float(round(new_grus, 2)),
#                         "new_pcs": int(new_pcs),
#                         "new_challan_weight": float(round(new_cw, 3)),
#                         "remark": remark.strip(),
#                     }
#                     send_update_to_sheet(params)
#     else:
#         st.info("Select Product, Width, Length, and GSM to proceed.")

# with tab_history:
#     st.markdown("**📋 Current Master Stock**")
#     st.dataframe(sheet_df, use_container_width=True, hide_index=True)
#     st.markdown("---")
#     st.markdown("**📜 Transaction History**")
#     st.dataframe(history_df, use_container_width=True, hide_index=True)

# #################### ----------------Purchase Order & Verification System------------------------- #########################
# st.markdown("---")
# st.subheader("📄 Purchase Order & Verification System")
# st.markdown("[Purchase Order & Verification System](https://shivam-girrag-po-app-sktjwrhte2s.streamlit.app)")

# #################### ----------------Production Stock & Rill Stock Manager------------------------ #########################
# st.markdown("---")
# st.subheader("📄 Production Stock & Rill Stock Manager")
# st.markdown("[Production Stock & Rill Stock Manager App](https://making-cost-rill-stock-app.streamlit.app)")

# #################### ----------------Paper Sheet Stock Manager------------------------ #########################
# st.markdown("---")
# st.subheader("📄 Paper Sheet Stock Manager")
# st.markdown("[Paper Sheet Stock Manager App](https://girraj-shivam-duplex-app-o38bcfp0ulj.streamlit.app)")
    
# #################### ---------------- Quality Test Report Generator ------------------------ #########################
# st.markdown("---")
# st.subheader("Quality Test Report Generator")
# st.markdown("[Quality Test Report Generator App](https://idyllic-unicorn-9a9402.netlify.app)")

# #################### ---------------- Tax Invoice Generator (Tally Layout) ------------------------ #########################
# st.markdown("---")
# st.subheader("Tax Invoice Generator")
# st.markdown("[Tax Invoice Generator App](https://lively-parfait-437225.netlify.app)")

# #################### ---------------- Carton Box Cost Calculator ---------------------------#################
# st.markdown("---")
# st.subheader("Carton Box Cost Calculato")
# st.markdown("[Carton Box Cost Calculato App](https://nimble-conkies-8f0b18.netlify.app)")

# #################### ------------------- ⭐Paper Sheet Stock Manager Pro⭐-----------------######################
# st.markdown("---")
# st.subheader("⭐Paper Sheet Stock Manager Pro⭐")
# st.markdown("[⭐Paper Sheet Stock Manager Pro⭐ App](https://paper-sheet-stock-manager-pro-app-nxpye3ifupi.streamlit.app/)")
