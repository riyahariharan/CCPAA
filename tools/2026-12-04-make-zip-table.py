"""Writes site/assets/data/ca-zips.js: every California ZIP code with its center point.
The directory's ZIP search uses it in the browser, so no outside map service is needed.
Data comes from the `zipcodes` Python package (pip install zipcodes). Run once; the JSON is committed."""
import json
from pathlib import Path

import zipcodes

ROOT = Path(__file__).resolve().parent.parent
table = {}
for z in zipcodes.filter_by(state="CA"):
    if z.get("lat") and z.get("long"):
        table[z["zip_code"]] = [round(float(z["lat"]), 3), round(float(z["long"]), 3)]
# a script file rather than JSON, so it also loads when the preview is opened straight from disk
out = ROOT / "site/assets/data/ca-zips.js"
out.write_text("window.CA_ZIPS=" + json.dumps(table, separators=(",", ":"), sort_keys=True) + ";\n")
print(len(table), "ZIP codes,", out.stat().st_size, "bytes ->", out)
