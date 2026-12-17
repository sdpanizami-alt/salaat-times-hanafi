import streamlit as st
import datetime as dt
from salaat_core import location_widget, calc_day, fmt

st.set_page_config(page_title="Salaat Times - Hanafi", page_icon="🕌")
st.title("🕌 Salaat Times - Hanafi")
st.caption("Karachi (18° / 18°) | Asr Hanafi = Noon Shadow + 2 × Object")

lat, lon, place, tz = location_widget()
st.write(f"📍 **{place}** — {lat:.5f}, {lon:.5f}")

if st.button("🔄 Refresh Countdown"):
    st.rerun()

st.markdown("### ⚙️ Countdown Mode")
mode = st.radio("Which times should countdown use?", ["Exact (No Ihtiyat)", "With Ihtiyat (+2 min)"], horizontal=True, key="countdown_mode")

if mode == "Exact (No Ihtiyat)":
    ihtiyat = {"fajr": 0, "dhuhr": 0, "asr": 0, "maghrib": 0, "isha": 0}
    badge = "Exact - NO Ihtiyat"
    badge_color = "#1E9E62"
else:
    ihtiyat = {"fajr": 2, "dhuhr": 2, "asr": 2, "maghrib": 2, "isha": 2}
    badge = "WITH Ihtiyat - +2 min in all Salaat"
    badge_color = "#E67E22"

st.markdown(f"<span style='background:{badge_color}; color:white; padding:4px 10px; border-radius:20px; font-size:13px;'>{badge}</span>", unsafe_allow_html=True)

today_date = dt.date.today()
today = calc_day(today_date, lat, lon, tz, ihtiyat)
now_local = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=tz)

salaat_list = [("Fajr", today["Fajr"]), ("Sunrise", today["Sunrise"]), ("Dhuhr", today["Dhuhr"]),
               ("Asr (Hanafi)", today["Asr (Hanafi)"]), ("Maghrib", today["Maghrib"]), ("Isha", today["Isha"])]

next_name, next_time = None, None
for name, t in salaat_list:
    if t and t > now_local:
        next_name, next_time = name, t
        break
if next_time is None:
    tomorrow = calc_day(today_date + dt.timedelta(days=1), lat, lon, tz, ihtiyat)
    next_name, next_time = "Fajr (Tomorrow)", tomorrow["Fajr"]

remaining = next_time - now_local
total_seconds = int(remaining.total_seconds())
hh = total_seconds // 3600
mm = (total_seconds % 3600) // 60
ss = total_seconds % 60

st.markdown("### ⏳ Next Salaat")
c1, c2 = st.columns([1, 2])
with c1:
    st.metric("Next", next_name)
with c2:
    st.markdown(f"<h1 style='text-align:center; color:{badge_color}; margin:0;'>{hh:02d}:{mm:02d}:{ss:02d}</h1>", unsafe_allow_html=True)
    st.caption(f"at {fmt(next_time)} — {place} — {today_date.strftime('%d %b %Y')} — {mode}")

st.markdown(f"### 📅 Today's Times ({mode})")
st.table({
    "Salaat": ["Fajr", "Sunrise", "Dhuhr", "Asr (Hanafi)", "Maghrib", "Isha"],
    "Time (hh:mm:ss)": [fmt(today["Fajr"]), fmt(today["Sunrise"]), fmt(today["Dhuhr"]),
                        fmt(today["Asr (Hanafi)"]), fmt(today["Maghrib"]), fmt(today["Isha"])],
})
st.write(f"Asr Angle Today: **{today['Asr Angle']}°** | Total Shadow: **{today['Total Shadow']}×**")
st.divider()
st.markdown("Choose from left sidebar:\n- **Exact Times** — 30-day table + CSV\n- **With Ihtiyat** — 30-day table + CSV")
