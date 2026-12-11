"""Refresh only the public portfolio aggregates shown on the GitHub profile."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

share = "https://cloud.umami.is/share/QllnqQt4nptsYqj0"
base = "https://gateway-us.umami.is/api/websites/16333bec-d85d-41e6-848e-50b9d4dce2c0/"
end = datetime.now(timezone.utc)
params = {"startAt": int((end-timedelta(days=30)).timestamp()*1000),
          "endAt": int(end.timestamp()*1000)}
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel=os.getenv("BROWSER_CHANNEL") or None)
    page = browser.new_page()
    with page.expect_response(lambda r: r.url.startswith(base+"stats?") and r.ok, timeout=90000) as result:
        page.goto(share, wait_until="domcontentloaded", timeout=90000)
    headers = {k:v for k,v in result.value.request.headers.items()
               if k.startswith("x-umami-") or k == "authorization"}
    def read(path, **extra):
        response = page.request.get(base+path, headers=headers, params={**params, **extra}, max_redirects=0)
        if not response.ok:
            raise RuntimeError(f"Public dashboard returned {response.status}")
        return response.json()
    total = read("stats")["visitors"]
    countries = read("metrics", type="country", limit=300)
    names = page.evaluate("(codes) => codes.map(c => /^[a-z]{2}$/i.test(c || '') ? new Intl.DisplayNames(['en'], {type:'region'}).of(c.toUpperCase()) : 'Unknown')", [row["x"] for row in countries])
    browser.close()

start, stop = "<!-- portfolio-stats -->", "<!-- /portfolio-stats -->"
rows = [f"| {name} | {int(row['y'])} |" for name,row in zip(names,countries)]
section = "\n".join([start, "## Portfolio visitors", "", f"**Unique visitors: {int(total)}** to [sutaji.web.id](https://sutaji.web.id) in the last 30 days.", "", "| Country | Visitors |", "| --- | ---: |", *rows, "", f"Updated {end:%Y-%m-%d} UTC · [Public Umami dashboard]({share})", stop])
path = Path("README.md")
body = path.read_text(encoding="utf-8")
if start in body:
    before, rest = body.split(start,1)
    _, after = rest.split(stop,1)
    body = before + section + after
else:
    body = body.rstrip()+"\n\n"+section+"\n"
path.write_text(body,encoding="utf-8")
