"""
Fetch live bin collection dates from St Helens Council and save them to bins.json.

Uses the open-source UKBinCollectionData project (StHelensBC module), which fills in
the council's "Check your collection dates" form in a headless Chrome browser.

Needs two environment variables (set as GitHub repository secrets):
  BIN_POSTCODE  e.g. "WA10 1AA"
  BIN_HOUSE     house number or name exactly as it starts in the council's address list
"""
import json
import os
import sys
from datetime import datetime, timezone

from uk_bin_collection.uk_bin_collection.collect_data import UKBinCollectionApp

OUT = os.path.join(os.path.dirname(__file__), "..", "bins.json")

postcode = os.environ.get("BIN_POSTCODE", "").strip()
house = os.environ.get("BIN_HOUSE", "").strip()
if not postcode or not house:
    sys.exit("Set the BIN_POSTCODE and BIN_HOUSE secrets first.")

app = UKBinCollectionApp()
app.set_args([
    "StHelensBC",
    "https://www.sthelens.gov.uk/",
    "-p", postcode,
    "-n", house,
    "-s",
    "--headless",
])
raw = app.run()
data = json.loads(raw) if isinstance(raw, str) else raw

bins = []
for item in data.get("bins", []):
    d = datetime.strptime(item["collectionDate"], "%d/%m/%Y").date()
    bins.append({"type": item["type"].strip(), "date": d.isoformat()})
bins.sort(key=lambda b: (b["date"], b["type"]))

if not bins:
    # Don't overwrite good data with nothing - fail so GitHub emails you.
    sys.exit("Council returned no collections; keeping the previous bins.json.")

with open(OUT, "w") as f:
    json.dump(
        {"updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
         "source": "St Helens Council", "bins": bins},
        f, indent=1,
    )
print(f"Saved {len(bins)} collections, next: {bins[0]}")
