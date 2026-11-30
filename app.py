"""South Korea external resilience: five annual World Bank indicators."""
from __future__ import annotations

import io

import pandas as pd
import streamlit as st

from data_sources import SERIES, load_snapshot, retrieve_all

st.set_page_config(page_title="South Korea | External Resilience", page_icon="🇰🇷", layout="wide")
st.title("South Korea | External Resilience Dashboard")
st.caption("International Finance · How resilient is South Korea to external shocks?")

st.info("**Exchange-rate convention:** KRW per USD (Korean won per US dollar). A higher annual average means **won depreciation**; a lower value means appreciation. This is an **annual average**, not a daily spot exchange rate.")

if "live_snapshot" not in st.session_state:
    st.session_state.live_snapshot = None

if st.button("🔄 Refresh Data", type="primary", help="Fetches data for this session; GitHub Actions saves the scheduled repository snapshot."):
    try:
        with st.spinner("Downloading five annual World Bank series..."):
            st.session_state.live_snapshot = retrieve_all()
        st.success("All five World Bank series retrieved and validated for this session.")
    except Exception as exc:
        st.error(f"Refresh failed; using the last valid data, if available. Error: {exc}")

try:
    saved_data = load_snapshot()
except Exception as exc:
    saved_data = None
    st.warning(str(exc))

snapshot = st.session_state.live_snapshot or saved_data
if snapshot is None:
    st.warning("No valid data snapshot yet. Run **Refresh official data** in GitHub Actions or press **Refresh Data** here. No example values are included.")
    st.stop()

refreshed = pd.to_datetime(snapshot["last_successful_refresh_utc"], utc=True)
st.write(f"**Last successful data refresh:** {refreshed.strftime('%Y-%m-%d %H:%M:%S UTC')}")
st.caption("Refresh time records the successful API retrieval; each chart's latest observation year is shown separately.")

with st.sidebar:
    start_year = st.slider("Chart start year", min_value=2000, max_value=2020, value=2005)
    st.caption("All five series are **annual** World Bank indicators. Latest available years can differ by series.")

SECTIONS = [
    ("External conditions", ["fx", "current_account"]),
    ("Domestic fundamentals", ["gdp", "cpi"]),
    ("External buffers", ["reserves"]),
]

for section, keys in SECTIONS:
    st.subheader(section)
    columns = st.columns(2 if len(keys) > 1 else 1)
    for column, key in zip(columns, keys):
        item = snapshot["series"][key]
        with column:
            st.markdown(f"#### {item['title']}")
            st.metric("Latest value", f"{item['latest_value']:,.2f} {item['units']}")
            frame = pd.DataFrame(item["observations"])
            frame["year"] = frame["date"].astype(int)
            frame = frame[frame["year"] >= start_year].set_index("year")
            st.line_chart(frame["value"], height=240, x_label="Observation year", y_label=item["units"])
            st.caption(f"**Units:** {item['units']} · **Frequency:** {item['frequency']} · **Latest observation:** {item['latest_observation_date']}  \n**Source:** {item['source']} (`{item['code']}`) · [Original indicator]({item['url']})")
            with st.expander("Definition / transformation"):
                st.write(item["detail"])
                st.write("Years without a published value are omitted; values are not forward-filled or interpolated.")

st.divider()
st.subheader("Independent verification worksheet")
st.write("For each indicator, compare the dashboard's value with the **same observation year** on the linked official World Bank indicator page. Complete the blank fields yourself; the dashboard does not count its own downloaded values as independent checks.")
rows = []
for key in SERIES:
    item = snapshot["series"][key]
    rows.append({
        "Indicator": item["title"], "Code": item["code"],
        "Observation year": item["latest_observation_date"], "Dashboard value": item["latest_value"],
        "Units": item["units"], "Original source value": "", "Match?": "",
        "Checked on": "", "Source URL": item["url"], "Notes": "",
    })
worksheet = pd.DataFrame(rows)
st.dataframe(worksheet, hide_index=True, use_container_width=True, column_config={"Source URL": st.column_config.LinkColumn("Source URL")})
output = io.StringIO()
worksheet.to_csv(output, index=False)
st.download_button("Download verification worksheet (CSV)", output.getvalue().encode("utf-8-sig"), "south_korea_verification.csv", "text/csv")

with st.expander("How to prove the scheduled refresh works"):
    st.write("Open GitHub → Actions → Refresh official data. Capture a **successful** run showing the `result: SUCCESS` message and UTC timestamp. Check that `data/snapshot.json` was committed and that the dashboard displays the same successful-refresh timestamp.")

st.caption("Limitations: Annual data cannot establish daily exchange-rate pressure or identify the cause of shocks. Reserves include gold and do not directly measure short-term foreign-currency liabilities. The dashboard describes resilience indicators; it does not prove causation.")
