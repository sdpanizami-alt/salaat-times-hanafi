import streamlit as st
import math
import datetime as dt
import json
from streamlit_js_eval import get_geolocation, streamlit_js_eval

CITIES = {
    "Lahore Centre": (31.5580, 74.3507),
    "Karachi": (24.8607, 67.0011),
    "Islamabad": (33.6844, 73.0479),
    "Rawalpindi": (33.5651, 73.0169),
    "Faisalabad": (31.4504, 73.1350),
    "Multan": (30.1575, 71.5249),
    "Hyderabad": (25.3960, 68.3578),
    "Peshawar": (34.0151, 71.5249),
    "Quetta": (30.1798, 66.9750),
}

def location_widget():
    st.sidebar.header("📍 Location")

    # Defaults for a first-time visitor
    if "lat" not in st.session_state:
        st.session_state.lat = 31.403241
        st.session_state.lon = 74.256031
        st.session_state.place = "Valencia Town, Lahore"
        st.session_state.tz = 5.0

    # Restore the saved location from the browser (once per session)
    if "loc_restored" not in st.session_state:
        saved = streamlit_js_eval(
            js_expressions="localStorage.getItem('salaat_loc') || ''",
            key="load_loc",
        )
        if saved is not None:  # None means the browser hasn't answered yet
            st.session_state.loc_restored = True
            if saved:
                try:
                    d = json.loads(saved)
                    st.session_state.lat = float(d["lat"])
                    st.session_state.lon = float(d["lon"])
                    st.session_state.place = d["place"]
                    st.session_state.tz = float(d.get("tz", 5.0))
                    if d["place"] in CITIES:
                        st.session_state.loc_mode = "Select City"
                        st.session_state.loc_city = d["place"]
                    else:
                        st.session_state.loc_mode = "Enter Manually (Lat / Lon)"
                except Exception:
                    pass
            st.rerun()

    mode = st.sidebar.selectbox(
        "How to set location?",
        ["Select City", "Use My Location (Auto-Fetch)", "Enter Manually (Lat / Lon)"],
        key="loc_mode",
    )

    if mode == "Select City":
        city = st.sidebar.selectbox("Select City", list(CITIES.keys()), key="loc_city")
        st.session_state.lat, st.session_state.lon = CITIES[city]
        st.session_state.place = city
        elif mode == "Use My Location (Auto-Fetch)":
        st.sidebar.info("Tick the box, then tap Allow when your browser asks.")
        want = st.sidebar.checkbox("📍 Fetch my location", key="want_geo")
        if want:
            loc = get_geolocation()
            if loc and "coords" in loc:
                st.session_state.lat = float(loc["coords"]["latitude"])
                st.session_state.lon = float(loc["coords"]["longitude"])
                st.session_state.place = "My Current Location"
                st.sidebar.success(f"Found: {st.session_state.lat:.4f}, {st.session_state.lon:.4f}")
            elif loc and "error" in loc:
                st.sidebar.error("Location blocked or unavailable. Allow location for this site in your browser settings, or use Manual.")
            else:
                st.sidebar.info("Waiting for your browser's permission...")
        st.sidebar.write(f"Current: {st.session_state.lat:.5f}, {st.session_state.lon:.5f}")
    else:
        st.session_state.lat = st.sidebar.number_input("Latitude", value=st.session_state.lat, format="%.6f")
        st.session_state.lon = st.sidebar.number_input("Longitude", value=st.session_state.lon, format="%.6f")
        st.session_state.place = st.sidebar.text_input("Place Name", st.session_state.place)

    tz = st.sidebar.number_input("Timezone (UTC+)", value=st.session_state.tz, step=0.5)
    st.session_state.tz = tz

    # Save to the browser whenever the location changes
    payload = json.dumps({
        "lat": st.session_state.lat, "lon": st.session_state.lon,
        "place": st.session_state.place, "tz": tz,
    })
    if st.session_state.get("loc_restored") and st.session_state.get("last_saved") != payload:
        streamlit_js_eval(
            js_expressions=f"localStorage.setItem('salaat_loc', {json.dumps(payload)})",
            key=f"save_{abs(hash(payload))}",
        )
        st.session_state.last_saved = payload

    return st.session_state.lat, st.session_state.lon, st.session_state.place, tz

def sun_altitude(dt_utc, lat, lon, tz):
    jd = dt_utc.timestamp() / 86400 + 2440587.5
    T = (jd - 2451545) / 36525
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    Mr = math.radians(M)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = math.sin(Mr) * (1.914602 - T * (0.004817 + 0.000014 * T)) \
        + math.sin(2 * Mr) * (0.019993 - 0.000101 * T) + math.sin(3 * Mr) * 0.000289
    tl = L0 + C
    om = 125.04 - 1934.136 * T
    lam = tl - 0.00569 - 0.00478 * math.sin(math.radians(om))
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(om))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    vy = math.tan(math.radians(eps / 2)) ** 2
    eq = 4 * math.degrees(vy * math.sin(2 * math.radians(L0)) - 2 * e * math.sin(Mr)
        + 4 * e * vy * math.sin(Mr) * math.cos(2 * math.radians(L0))
        - 0.5 * vy * vy * math.sin(4 * math.radians(L0)) - 1.25 * e * e * math.sin(2 * Mr))
    mins = dt_utc.hour * 60 + dt_utc.minute + dt_utc.second / 60 + tz * 60
    tst = (mins + eq + 4 * lon - 60 * tz) % 1440
    ha = tst / 4 - 180
    cosz = math.sin(math.radians(lat)) * math.sin(math.radians(decl)) \
        + math.cos(math.radians(lat)) * math.cos(math.radians(decl)) * math.cos(math.radians(ha))
    return 90 - math.degrees(math.acos(max(-1, min(1, cosz))))

def find_crossing(target, day, morning, lat, lon, tz):
    start = dt.datetime(day.year, day.month, day.day, 0, 0, tzinfo=dt.timezone.utc) - dt.timedelta(hours=tz)
    prev_a = sun_altitude(start, lat, lon, tz)
    prev_dt = start
    cur = start + dt.timedelta(seconds=30)
    end = start + dt.timedelta(hours=24)
    while cur <= end:
        a = sun_altitude(cur, lat, lon, tz)
        crossed = (prev_a < target <= a) if morning else (prev_a > target >= a)
        if crossed:
            frac = (target - prev_a) / (a - prev_a) if a != prev_a else 0
            return prev_dt + dt.timedelta(seconds=frac * 30) + dt.timedelta(hours=tz)
        prev_a, prev_dt = a, cur
        cur += dt.timedelta(seconds=30)
    return None

@st.cache_data(show_spinner=False)

def solar_noon(approx, best_alt, lat, lon, tz):
    # The sun is highest at noon, so its altitude is symmetric around it.
    # Find where the sun is 0.5° below its peak, before and after noon,
    # then take the midpoint (accurate to a fraction of a second).
    target = best_alt - 0.5

    def bisect(lo, hi, rising):
        for _ in range(30):
            mid = lo + (hi - lo) / 2
            a = sun_altitude(mid, lat, lon, tz)
            if (a < target) == rising:
                lo = mid
            else:
                hi = mid
        return lo + (hi - lo) / 2

    t1 = bisect(approx - dt.timedelta(minutes=90), approx, True)
    t2 = bisect(approx, approx + dt.timedelta(minutes=90), False)
    return t1 + (t2 - t1) / 2
    
def calc_day(day, lat, lon, tz, ihtiyat: dict):
    start = dt.datetime(day.year, day.month, day.day, 0, 0, tzinfo=dt.timezone.utc) - dt.timedelta(hours=tz)
    best_alt, best_dt = -90, start
    for i in range(0, 24*60, 1):
        test = start + dt.timedelta(minutes=i)
        a = sun_altitude(test, lat, lon, tz)
        if a > best_alt:
            best_alt, best_dt = a, test
    noon = solar_noon(best_dt, best_alt, lat, lon, tz) + dt.timedelta(hours=tz)
    noon_shadow = 1 / math.tan(math.radians(best_alt))
    hanafi_factor = 2 + noon_shadow
    hanafi_alt = math.degrees(math.atan(1 / hanafi_factor))
    fajr = find_crossing(-18.0, day, True, lat, lon, tz)
    sunrise = find_crossing(-0.833, day, True, lat, lon, tz)
    asr = find_crossing(hanafi_alt, day, False, lat, lon, tz)
    maghrib = find_crossing(-0.833, day, False, lat, lon, tz)
    isha = find_crossing(-18.0, day, False, lat, lon, tz)
    if fajr: fajr += dt.timedelta(minutes=ihtiyat.get("fajr", 0))
    dhuhr = noon + dt.timedelta(minutes=ihtiyat.get("dhuhr", 0))
    if asr: asr += dt.timedelta(minutes=ihtiyat.get("asr", 0))
    if maghrib: maghrib += dt.timedelta(minutes=ihtiyat.get("maghrib", 0))
    if isha: isha += dt.timedelta(minutes=ihtiyat.get("isha", 0))
    return {
        "Date": day.strftime("%d %b %Y"), "Day": day.strftime("%a"),
        "Fajr": fajr, "Sunrise": sunrise, "Dhuhr": dhuhr,
        "Asr (Hanafi)": asr, "Maghrib": maghrib, "Isha": isha,
        "Noon Alt": round(best_alt, 2),
    }

def fmt(t):
    return t.strftime("%H:%M:%S") if t else "—"
