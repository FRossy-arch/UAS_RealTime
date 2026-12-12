import streamlit as st
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime, timezone

st.set_page_config(page_title="Monitoring Gempa Real-Time (USGS)", layout="wide")
st.title("🌍 Dashboard Monitoring Gempa Real-Time (USGS)")

# --- Sidebar: Koneksi Database & Filter ---
st.sidebar.header("Konfigurasi Database")
db_host = st.sidebar.text_input("Host", value="localhost")
db_port = st.sidebar.text_input("Port", value="5432")
db_name = st.sidebar.text_input("Database", value="realtime_db")
db_user = st.sidebar.text_input("User", value="postgres")
db_pass = st.sidebar.text_input("Password", type="password")

if st.sidebar.button("🔄 Refresh Data"):
    st.rerun()

if not db_pass:
    st.info("Masukkan password PostgreSQL di sidebar sebelah kiri untuk memuat data.")
    st.stop()

# Buat koneksi ke PostgreSQL
try:
    engine = create_engine(f"postgresql+psycopg2://{db_user}:{db_pass}@{db_host}:{db_port}/{db_name}")
    with engine.connect() as conn:
        # --- Ringkasan Status Sumber ---
        res_poll = conn.execute(text("""
            SELECT
                max(polled_at) AS last_poll_utc,
                max(polled_at) AT TIME ZONE 'Asia/Jakarta' AS last_poll_wib
            FROM sesi_pengambilan;
        """)).fetchone()
except Exception as e:
    st.error(f"Gagal terhubung ke database: {e}")
    st.stop()

col1, col2 = st.columns(2)
if res_poll and res_poll.last_poll_utc:
    last_poll_utc = res_poll.last_poll_utc
    if last_poll_utc.tzinfo is None:
        last_poll_utc = last_poll_utc.replace(tzinfo=timezone.utc)
    selisih_detik = (datetime.now(timezone.utc) - last_poll_utc).total_seconds()
    status_sumber = "🟢 Aktif" if selisih_detik < 120 else "🔴 Terputus"
    waktu_wib_str = res_poll.last_poll_wib.strftime("%Y-%m-%d %H:%M:%S WIB")
else:
    status_sumber = "🔴 Terputus (Belum ada data)"
    waktu_wib_str = "-"

col1.metric("Waktu Polling Terakhir", waktu_wib_str)
col2.metric("Status Sumber", status_sumber)

st.divider()

# --- Panel Query 1: Gempa di Atas Ambang Magnitudo ---
st.subheader("1. Gempa Terbaru di Atas Ambang Magnitudo")
c_mag, c_win = st.columns(2)
min_mag = c_mag.slider("Ambang Magnitudo (min_mag)", 0.0, 8.0, 4.5, 0.5)
window_hours = c_win.slider("Jendela Waktu (jam)", 1, 72, 24, 1)

q1 = text("""
    WITH poll_terakhir AS (
        SELECT max(polled_at) AS last_poll FROM sesi_pengambilan
    )
    SELECT
        t.event_id,
        t.event_time AT TIME ZONE 'Asia/Jakarta' AS waktu_kejadian_wib,
        t.place,
        t.magnitude,
        t.depth_km,
        t.status,
        t.updated_at AT TIME ZONE 'Asia/Jakarta' AS revisi_terakhir_wib
    FROM v_versi_terbaru t
    CROSS JOIN poll_terakhir pt
    WHERE t.magnitude >= :min_mag
      AND t.event_time >= pt.last_poll - make_interval(hours => :window_hours)
      AND coalesce(t.status, '') <> 'deleted'
    ORDER BY t.event_time DESC;
""")

df_q1 = pd.read_sql(q1, engine, params={"min_mag": min_mag, "window_hours": window_hours})
st.dataframe(df_q1, use_container_width=True)

st.divider()

# --- Panel Query 2: Rekap per Jam dan Kelas Kedalaman ---
st.subheader("2. Rekap Jumlah Kejadian per Jam & Kelas Kedalaman")

q2_pivot = text("""
    WITH terbaru AS (
        SELECT
            date_trunc('hour', event_time AT TIME ZONE 'Asia/Jakarta') AS jam_wib,
            depth_km
        FROM v_versi_terbaru
        WHERE coalesce(status, '') <> 'deleted'
    )
    SELECT
        jam_wib,
        count(*) FILTER (WHERE depth_km < 70) AS dangkal,
        count(*) FILTER (WHERE depth_km >= 70 AND depth_km < 300) AS menengah,
        count(*) FILTER (WHERE depth_km >= 300) AS dalam
    FROM terbaru
    GROUP BY jam_wib
    ORDER BY jam_wib ASC;
""")

df_q2 = pd.read_sql(q2_pivot, engine)
if not df_q2.empty:
    df_chart = df_q2.set_index("jam_wib")[["dangkal", "menengah", "dalam"]]
    st.bar_chart(df_chart)
    with st.expander("Lihat Tabel Rekap per Jam"):
        st.dataframe(df_q2, use_container_width=True)
else:
    st.info("Belum ada data untuk direkap.")

st.divider()

# --- Panel Query 3: Riwayat Revisi Magnitudo ---
st.subheader("3. Riwayat Revisi Kejadian (> 1 Versi)")

q3 = text("""
    SELECT
        v.event_id,
        row_number() OVER w AS revisi_ke,
        v.updated_at AT TIME ZONE 'Asia/Jakarta' AS waktu_revisi_wib,
        lag(v.magnitude) OVER w AS magnitudo_sebelum,
        v.magnitude AS magnitudo,
        round((v.magnitude - lag(v.magnitude) OVER w)::numeric, 2) AS selisih,
        v.depth_km,
        v.status,
        s.polled_at AT TIME ZONE 'Asia/Jakarta' AS diambil_pada_wib
    FROM versi_kejadian v
    JOIN sesi_pengambilan s ON s.session_id = v.session_id
    WHERE v.event_id IN (
        SELECT event_id
        FROM versi_kejadian
        GROUP BY event_id
        HAVING count(*) > 1
    )
    WINDOW w AS (PARTITION BY v.event_id ORDER BY v.updated_at)
    ORDER BY v.event_id, v.updated_at;
""")

df_q3 = pd.read_sql(q3, engine)
if not df_q3.empty:
    st.dataframe(df_q3, use_container_width=True)
else:
    st.info("Tidak ada kejadian yang memiliki lebih dari 1 versi revisi.")