import streamlit as st, datetime as dt, pandas as pd
from salaat_core import location_widget, calc_day, fmt
st.title("🕌 Exact Times — No Ihtiyat")
st.markdown("**By S.M.Muzzammil Nizami (Taalib-e-Dua)** 🤲")
lat, lon, place, tz = location_widget()
today_local = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=tz)).date()
date = st.date_input("Start Date", today_local)
days = st.sidebar.slider("Timetable Days", 7, 30, 30)
ihtiyat = {"fajr":0, "dhuhr":0, "asr":0, "maghrib":0, "isha":0}
today = calc_day(date, lat, lon, tz, ihtiyat)
st.subheader(f"{place} — {date.strftime('%d %b %Y')}")
st.success("No Ihtiyat in any Salaat.")
st.write(f"Dhuhr: {fmt(today['Dhuhr'])} | Asr: {fmt(today['Asr (Hanafi)'])}")
rows=[]
for i in range(days):
    r = calc_day(date + dt.timedelta(days=i), lat, lon, tz, ihtiyat)
    rows.append({"Date":r["Date"],"Day":r["Day"],"Fajr":fmt(r["Fajr"]),"Sunrise":fmt(r["Sunrise"]),
        "Dhuhr":fmt(r["Dhuhr"]),"Asr (Hanafi)":fmt(r["Asr (Hanafi)"]),"Maghrib":fmt(r["Maghrib"]),
        "Isha":fmt(r["Isha"])})
df = pd.DataFrame(rows)
st.dataframe(df, use_container_width=True, hide_index=True)
st.download_button("⬇️ Download CSV", df.to_csv(index=False).encode("utf-8"), f"salaat_exact_{date}.csv", "text/csv")
