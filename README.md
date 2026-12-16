# PO Pulse

A Streamlit purchasing dashboard for comparing two open PO snapshots. The app starts with synthetic data so a new visitor has no access to another user's uploaded workbooks.

## Launch online
1. Sign in at https://github.com/new and create an empty repository named po-pulse-dashboard. Choose Private for restricted work. Do not initialize a README.
2. Choose the link to upload existing files. Drag the extracted project contents into the repository root. Include app.py, engine.py, report.py, requirements.txt, style.css and the .streamlit folder. Commit to main. Leave the purchasing workbooks and generated reports off GitHub.
3. Sign in at https://share.streamlit.io with GitHub. Choose Create app and deploy from GitHub. Select your repository, main branch and app.py. Choose Python 3.12 under Advanced settings. Deploy. Review app visibility and access before uploading data.
4. Select Load data and upload the original ZIP or select the four workbooks at once. Select Analyse files. Use PDF report to download the active view. Export CSV preserves all comparison fields even if a PDF cell is shortened.

## Windows with Anaconda
Extract the archive and double click Run_Local.bat with Anaconda or 64-bit Python 3.12 installed. Alternatively open Anaconda Prompt in the extracted folder and run:

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

The launcher uses a separate runtime in %LOCALAPPDATA%\PO_Pulse\runtime312, using Conda to install Python 3.12 if needed. It ignores the old .venv. Internet is needed for initial setup. Keep the window open while using the dashboard. Press Ctrl+C to stop.

## Input layout
Use the original column headers and sheet layout from the four source exports. Rename weekly snapshots to WK01 (previous) and WK02 (current) for each comparison. Files must be Excel .xlsx with stored values. Uploading a replacement set refreshes the session. A new browser session starts a new demo. No database or ERP connection is included.

- WK01 RPO raw data.xlsx and WK02 RPO raw data.xlsx use the first sheet. Required headers are PO Number, PO Item, Material Number, Vendor Name, Open PO Qty, UOM, Ext.Open PO value(USD), Action Code, Cancel Lead Time, Reschedule Date (DD.MM.YYYY) and PO Currency.
- WK01 GR qty_Dummy Data.xlsx uses Raw Data with Purchase order, Item, Material and Quantity. Use only receipts for the comparison interval.
- WK01 Delete qty_Dummy Data.xlsx uses Raw Data with Purchasing Document, Item, Material, Deletion Indicator, Order Quantity and Supplier/Supplying Plant. Step 1 is optional.
- Optional Cancellation & Push out WW01 vs WW02_Dummy Data.xlsx supplies reference IDs and currencies from PO WK01 & WK02. Without it, report ID and currency checks are unavailable.
- The prior capstone workbook is ignored. Only include weekly data needed for the comparison. Keep real company data on an approved server or run locally.

## Reading results
The comparison key combines PO, item and material. Repeated full keys stop the import to avoid double counting. The screen compares quantities in EA and uses the source open USD field without conversion. Filters select lines by their latest available vendor and action. For a selected cohort the previous-week figures refer to those same keys. The cancellation tab selects currently active X requests. LT 999 flags a terms check. Neither code establishes approval or savings.

A receipt equal to a missing line's previous open units is a full match. Direct deletion indicator L supports Deleted. A matching Step 1 ID, supplier, material, item and raw quantity supports Likely deleted pending verification. Conflicting evidence goes to Review. Checks can overlap. Weekly matching covers the union of open order lines, excluding unrelated receipt or deletion records. Repeated pair counts in quality checks refer to affected lines. Dates are shown as supplied. Use the CSV for complete flags and original values.

Online hosting processes uploads on the server. Restrict access and use approved data. This application does not write back to the ERP, notify vendors or authorize cancellations.
