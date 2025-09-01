import yfinance as yf
from googleapiclient.discovery import build
from google.oauth2.service_account import Credentials
from datetime import datetime
import os
import json

# ===== Config =====
SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
SPREADSHEET_ID = "19ymAIrPBWMe2yn3sh7-ES6Kr8zLtsCQD3pEMBQ8lhGk"  # Replace with your sheet ID

# ===== Service Account Setup =====
SERVICE_ACCOUNT_JSON = os.environ.get("GOOGLE_SERVICE_ACCOUNT")

if SERVICE_ACCOUNT_JSON:
    SERVICE_ACCOUNT_INFO = json.loads(SERVICE_ACCOUNT_JSON)
else:
    # Local testing
    with open("service_account.json") as f:
        SERVICE_ACCOUNT_INFO = json.load(f)

# ===== Functions =====
def get_stock_data(symbol):
    try:
        ticker = yf.Ticker(symbol)
        info = ticker.info
        hist = ticker.history(period="2d")

        if hist.empty:
            return [symbol, "N/A", "N/A", "N/A", "N/A"]

        company_name = info.get("shortName", "Unknown Company")
        current_price = hist["Close"].iloc[-1]
        previous_price = hist["Close"].iloc[-2] if len(hist) > 1 else current_price
        updated_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        return [symbol, company_name, round(current_price, 2),
                round(previous_price, 2) if previous_price != "N/A" else "N/A",
                updated_time]

    except Exception as e:
        print(f"Error fetching {symbol}: {e}")
        return [symbol, "Error", "N/A", "N/A", "N/A"]

def update_sheet():
    try:
        creds = Credentials.from_service_account_info(SERVICE_ACCOUNT_INFO, scopes=SCOPES)
        service = build("sheets", "v4", credentials=creds)
        sheet = service.spreadsheets()

        # Read stock symbols from column A (A2:A)
        res = sheet.values().get(spreadsheetId=SPREADSHEET_ID, range="Sheet1!A2:A").execute()
        symbols = [row[0] for row in res.get("values", []) if row]

        if not symbols:
            print("No symbols found in column A.")
            return

        values = []
        for symbol in symbols:
            data = get_stock_data(symbol)
            print(f"{symbol}: {data[1]}, Current={data[2]}, Previous={data[3]}, Time={data[4]}")
            values.append(data)

        # Update columns B, C, D, E
        sheet.values().update(
            spreadsheetId=SPREADSHEET_ID,
            range="Sheet1!B2:E",
            valueInputOption="RAW",
            body={"values": [row[1:] for row in values]}
        ).execute()

        print("Google Sheet updated successfully!")

    except Exception as e:
        print(f"Error updating sheet: {e}")

# ===== Main =====
if __name__ == "__main__":
    update_sheet()
