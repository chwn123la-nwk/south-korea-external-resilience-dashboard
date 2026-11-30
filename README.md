South Korea External Resilience Dashboard
International Finance assignment · Streamlit · World Bank only · No API keys
Research question: How resilient is South Korea to external shocks?
This is a descriptive dashboard using five annual World Bank World Development Indicators (WDI). It is intentionally simple: one public API, one Python retrieval script, a Streamlit app and a daily GitHub Actions refresh. No Federal Reserve or FRED connections exist in this version.
Indicators
Indicator	World Bank indicator code	Frequency	Units shown	Why it matters
Official exchange rate	`PA.NUS.FCRF`	Annual	KRW per USD	Tracks longer-term won depreciation/appreciation
Real GDP growth	`NY.GDP.MKTP.KD.ZG`	Annual	% per year	Output resilience in adverse conditions
CPI inflation	`FP.CPI.TOTL.ZG`	Annual	% per year	Domestic price stability
Current account balance	`BN.CAB.XOKA.GD.ZS`	Annual	% of GDP	External surpluses/deficits
Total reserves including gold	`FI.RES.TOTL.CD`	Annual	USD billions	Stock of international reserve assets
All data: World Bank, World Development Indicators. Each chart links directly to its official country indicator page and displays its units, annual frequency, source, latest observation year and latest value. Latest observation years are read from the API on refresh, not hardcoded.
Exact public API
All five use this URL template (insert a code from the table above):
```
https://api.worldbank.org/v2/country/KOR/indicator/{CODE}?format=json&per_page=1000&date=2000:2026
```
The app generates the upper year bound from the year of the actual request. There is no API key, login, account or manual registration. The API returns an array containing pagination metadata followed by observation records. The script checks the indicator ID and South Korea (`KOR`), discards observations with null values, orders years oldest-to-newest and rejects an incomplete or invalid response.
Official comparison pages:
Official exchange rate (`PA.NUS.FCRF`)
Real GDP growth (`NY.GDP.MKTP.KD.ZG`)
CPI inflation (`FP.CPI.TOTL.ZG`)
Current account (`BN.CAB.XOKA.GD.ZS`)
Total reserves including gold (`FI.RES.TOTL.CD`)
Definitions and transformations
Exchange rate: World Bank official exchange rate (LCU per US$, period average). South Korea's local currency is KRW, so the quotation is KRW per USD: a rising series means the won depreciates, a falling series means it appreciates. This is an annual period average, not a daily spot rate; it cannot measure immediate currency stress.
Real GDP growth: the World Bank's published annual percentage growth. No further growth calculation.
CPI inflation: the World Bank's published annual consumer-price inflation percentage. No further inflation calculation.
Current account: the World Bank's published current account balance divided by GDP, in percent. Positive indicates a surplus.
Reserves: the World Bank's total reserves including gold series is provided in current US dollars. The dashboard divides each value by `1,000,000,000` to show USD billions; it is not foreign-exchange-only reserves.
The download covers available observations from 2000 onward; the default chart view starts at 2005 to give context across crises. Missing annual observations are omitted, never fabricated, forward-filled or interpolated. World Bank data may be revised and series can have different latest years.
Project structure
```text
app.py                         Streamlit UI, charts, refresh button and verification worksheet
data_sources.py                World Bank retrieval, validation and snapshot saving
requirements.txt               Dependencies (Streamlit, pandas, requests)
README.md                      These instructions
.github/workflows/refresh.yml  Daily scheduled data refresh
```
The existing `.gitignore` and empty `data/` folder can remain. On the first successful refresh, the script creates `data/snapshot.json` and `data/verification.csv`. Do not carry an old six-indicator snapshot into the final submission; the app rejects it until a fresh five-indicator snapshot exists. An old `tests/` directory from the six-series/FRED project is obsolete and can be deleted; the new project does not require it.
Run locally
With Python 3.11 or later:
```bash
pip install -r requirements.txt
python data_sources.py --save
streamlit run app.py
```
Or start `streamlit run app.py` without a snapshot and click Refresh Data inside the app. This manual refresh affects the current Streamlit session only; it does not write to GitHub.
GitHub Actions: automatic refresh
Commit the updated files, preserving `.github/workflows/refresh.yml` under the same path.
In GitHub Settings → Actions → General → Workflow permissions, allow Read and write permissions if the workflow cannot push its snapshot. The workflow explicitly requests `contents: write`.
Under Actions → Refresh official data, click Run workflow.
The daily schedule runs at 12:17 UTC. It runs more frequently than the annual data change, but ensures the app will pick up new publications. GitHub may delay scheduled jobs or disable them after extended inactivity.
When all five requests pass validation, the script prints `result: SUCCESS`, an actual `last_successful_refresh_utc` and the latest available observation year for each series. GitHub commits `data/snapshot.json` and `data/verification.csv` only after success. If an API request fails, the run fails and the previous snapshot remains in place.
Last successful data refresh = the actual UTC time when all five API downloads and validations completed. Latest observation year = the year reported by the World Bank for that individual series. They are different, and the app displays them separately.
No sample data, artificial timestamps, fake API successes or credentials are bundled.
Deploy on Streamlit Community Cloud
Push the files to GitHub and ideally get one successful Actions refresh first.
Visit Streamlit Community Cloud and select your GitHub repository.
Choose `app.py` as the main file and deploy. No secrets are necessary.
Check all five charts and their latest observation years. If there is no snapshot, use the Refresh Data button, then separately run GitHub Actions to save a persistent snapshot.
Verification required for the assignment
In the dashboard, download verification worksheet (CSV), or use the file generated as `data/verification.csv` by the scheduled refresh.
For each of the five indicators, open the provided original World Bank series page, select the same observation year and record its published source value independently in Original source value.
Compare against the Dashboard value; for reserves divide the published original USD amount by 1 billion before comparing. Enter `Match?`, your check date and any notes or screenshots. The worksheet intentionally leaves these fields blank.
In GitHub Actions, capture a screenshot of a genuinely successful Refresh official data run that shows `result: SUCCESS`. The UTC timestamp should correspond to the dashboard's refresh time after deployment updates.
Submit your dashboard URL or screenshot, source code and README, completed verification evidence, the successful workflow log/screenshot and a memo of no more than 500 words answering the question, discussing limitations and explaining your AI coding workflow.
Limitations
All five indicators are annual. They are appropriate for medium-term economic resilience, but cannot explain abrupt daily changes in USD/KRW or verify real-time external-funding stress. The reserves measure includes gold and is not adjusted for imports or short-term external debt. Exchange rates and reserve holdings can change for reasons unrelated to vulnerability. This dashboard is descriptive, not a causal estimate or a real-time crisis-warning system.
