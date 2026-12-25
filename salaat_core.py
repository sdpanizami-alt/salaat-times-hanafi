import streamlit as st
import math
import json
import datetime as dt
from streamlit_js_eval import get_geolocation, streamlit_js_eval

CITIES = {
    "Valencia Town, Lahore": (31.403241, 74.256031),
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

MODES = ["Select City", "Use My Location (Auto-Fetch)", "Enter Manually (Lat / Lon)"]


def location_widget():
    st.sidebar.header("📍 Location")
    ss = st.session_state

    # Defaults for a first-time visitor
    if "lat" not in ss:
        ss.lat, ss.lon = 31.403241, 74.256031
        ss.place = "Valencia Town, Lahore"
        ss.tz = 5.0
        ss.mode = MODES[0]
        ss.city = "Valencia Town, Lahore"

    # Restore the saved location from the browser (once per session)
    if "loc_restored" not in ss:
        saved = streamlit_js_eval(
            js_expressions="localStorage.getItem('salaat_loc') || ''",
            key="load_loc",
        )
        if saved is not None:  # None means the browser has not answered yet
            ss.loc_restored = True
            if saved:
                try:
                    d = json.loads(saved)
                    ss.lat = float(d["lat"])
                    ss.lon = float(d["lon"])
                    ss.place = d["place"]
                    ss.tz = float(d.get("tz", 5.0))
                    city = d.get("city", d["place"])
                    mode = d.get("mode")
                    if mode is None:  # data saved by an older version
                        mode = MODES[0] if d["place"] in CITIES else MODES[2]
                    if mode == MODES[1]:  # fetched GPS comes back as manual coordinates
                        mode = MODES[2]
                    if mode == MODES[0]:
                        if city in CITIES:
                            ss.city = city
                        else:
                            mode = MODES[2]
                    ss.mode = mode
                    for k in ("w_mode", "w_city", "w_lat", "w_lon", "w_place", "w_tz"):
                        ss.pop(k, None)
                except Exception:
                    pass
            st.rerun()

    # Re-seed widgets from saved values (Streamlit drops widget state on page change)
    if "w_mode" not in ss:
        ss.w_mode = ss.mode
    mode = st.sidebar.selectbox("How to set location?", MODES, key="w_mode")
    ss.mode = mode

    if mode == MODES[0]:
        if "w_city" not in ss:
            ss.w_city = ss.city if ss.city in CITIES else list(CITIES.keys())[0]
        city = st.sidebar.selectbox("Select City", list(CITIES.keys()), key="w_city")
        ss.city = city
        ss.lat, ss.lon = CITIES[city]
        ss.place = city

    elif mode == MODES[1]:
        st.sidebar.info("Tick the box, then tap Allow when your browser asks.")
        want = st.sidebar.checkbox("📍 Fetch my location", key="want_geo")
        if want:
            loc = get_geolocation()
            if loc and "coords" in loc:
                ss.lat = float(loc["coords"]["latitude"])
                ss.lon = float(loc["coords"]["longitude"])
                ss.place = "My Current Location"
                st.sidebar.success(f"Found: {ss.lat:.4f}, {ss.lon:.4f}")
            elif loc and "error" in loc:
                st.sidebar.error(
                    "Location blocked or unavailable. Allow location for this "
                    "site in your browser settings, or use Manual."
                )
            else:
                st.sidebar.info("Waiting for your browser's permission...")
        st.sidebar.write(f"Current: {ss.lat:.5f}, {ss.lon:.5f}")

    else:
        for k, v in (("w_lat", ss.lat), ("w_lon", ss.lon), ("w_place", ss.place)):
            if k not in ss:
                ss[k] = v
        ss.lat = st.sidebar.number_input("Latitude", format="%.6f", key="w_lat")
        ss.lon = st.sidebar.number_input("Longitude", format="%.6f", key="w_lon")
        ss.place = st.sidebar.text_input("Place Name", key="w_place")

    if "w_tz" not in ss:
        ss.w_tz = float(ss.tz)
    tz = st.sidebar.number_input("Timezone (UTC+)", step=0.5, key="w_tz")
    ss.tz = tz

    # Save to the browser whenever anything changes
    payload = json.dumps({
        "lat": ss.lat, "lon": ss.lon, "place": ss.place, "tz": tz,
        "mode": ss.mode, "city": ss.city,
    })
    if ss.get("loc_restored") and ss.get("last_saved") != payload:
        streamlit_js_eval(
            js_expressions=f"localStorage.setItem('salaat_loc', {json.dumps(payload)})",
            key=f"save_{abs(hash(payload))}",
        )
        ss.last_saved = payload

    return ss.lat, ss.lon, ss.place, tz


def sun_altitude(dt_utc, lat, lon, tz):
    jd = dt_utc.timestamp() / 86400 + 2440587.5
    T = (jd - 2451545) / 36525
    L0 = (280.46646 + T * (36000.76983 + T * 0.0003032)) % 360
    M = 357.52911 + T * (35999.05029 - 0.0001537 * T)
    Mr = math.radians(M)
    e = 0.016708634 - T * (0.000042037 + 0.0000001267 * T)
    C = (
        math.sin(Mr) * (1.914602 - T * (0.004817 + 0.000014 * T))
        + math.sin(2 * Mr) * (0.019993 - 0.000101 * T)
        + math.sin(3 * Mr) * 0.000289
    )
    tl = L0 + C
    om = 125.04 - 1934.136 * T
    lam = tl - 0.00569 - 0.00478 * math.sin(math.radians(om))
    eps0 = 23 + (26 + (21.448 - T * (46.815 + T * (0.00059 - T * 0.001813))) / 60) / 60
    eps = eps0 + 0.00256 * math.cos(math.radians(om))
    decl = math.degrees(math.asin(math.sin(math.radians(eps)) * math.sin(math.radians(lam))))
    vy = math.tan(math.radians(eps / 2)) ** 2
    eq = 4 * math.degrees(
        vy * math.sin(2 * math.radians(L0))
        - 2 * e * math.sin(Mr)
        + 4 * e * vy * math.sin(Mr) * math.cos(2 * math.radians(L0))
        - 0.5 * vy * vy * math.sin(4 * math.radians(L0))
        - 1.25 * e * e * math.sin(2 * Mr)
    )
    mins = dt_utc.hour * 60 + dt_utc.minute + dt_utc.second / 60 + tz * 60
    tst = (mins + eq + 4 * lon - 60 * tz) % 1440
    ha = tst / 4 - 180
    cosz = (
        math.sin(math.radians(lat)) * math.sin(math.radians(decl))
        + math.cos(math.radians(lat)) * math.cos(math.radians(decl)) * math.cos(math.radians(ha))
    )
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


def solar_noon(approx, best_alt, lat, lon, tz):
    # Find where the sun is 0.5 degrees below its peak, before and after noon,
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


@st.cache_data(show_spinner=False)
def calc_day(day, lat, lon, tz, ihtiyat: dict):
    start = dt.datetime(day.year, day.month, day.day, 0, 0, tzinfo=dt.timezone.utc) - dt.timedelta(hours=tz)
    best_alt, best_dt = -90, start
    for i in range(0, 24 * 60, 1):
        test = start + dt.timedelta(minutes=i)
        a = sun_altitude(test, lat, lon, tz)
        if a > best_alt:
            best_alt, best_dt = a, test

    noon = solar_noon(best_dt, best_alt, lat, lon, tz) + dt.timedelta(hours=tz)

    # Hanafi Asr: shadow = noon shadow + 2 x object
    noon_shadow = 1 / math.tan(math.radians(best_alt))
    hanafi_factor = 2 + noon_shadow
    hanafi_alt = math.degrees(math.atan(1 / hanafi_factor))

    fajr = find_crossing(-18.0, day, True, lat, lon, tz)
    sunrise = find_crossing(-0.833, day, True, lat, lon, tz)
    asr = find_crossing(hanafi_alt, day, False, lat, lon, tz)
    maghrib = find_crossing(-0.833, day, False, lat, lon, tz)
    isha = find_crossing(-18.0, day, False, lat, lon, tz)

    if fajr:
        fajr += dt.timedelta(minutes=ihtiyat.get("fajr", 0))
    dhuhr = noon + dt.timedelta(minutes=ihtiyat.get("dhuhr", 0))
    if asr:
        asr += dt.timedelta(minutes=ihtiyat.get("asr", 0))
    if maghrib:
        maghrib += dt.timedelta(minutes=ihtiyat.get("maghrib", 0))
    if isha:
        isha += dt.timedelta(minutes=ihtiyat.get("isha", 0))

    return {
        "Date": day.strftime("%d %b %Y"),
        "Day": day.strftime("%a"),
        "Fajr": fajr,
        "Sunrise": sunrise,
        "Dhuhr": dhuhr,
        "Asr (Hanafi)": asr,
        "Maghrib": maghrib,
        "Isha": isha,
    }


def fmt(t):
    return t.strftime("%H:%M:%S") if t else "—"
