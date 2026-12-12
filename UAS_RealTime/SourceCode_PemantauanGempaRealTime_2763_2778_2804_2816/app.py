import time
from datetime import datetime, timezone, timedelta
from getpass import getpass
import requests
from sqlalchemy import create_engine, text, MetaData, Table, Column, String, Text, Float, Integer, DOUBLE_PRECISION, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import insert

WIB = timezone(timedelta(hours=7))
def cek_connection(username, password):
    DB_USER = "username"
    DB_PASSWORD = "password"
    DB_PORT = 5432
    DB_HOST = "localhost"
    DB_NAME = "realtime_db"
    
    DATABASE_URL = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )

    engine = create_engine(
        DATABASE_URL,
        pool_pre_ping=True
    )

    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT current_database(), current_user"))
            db_name, db_user = result.fetchone()
        
        print("✅ Koneksi PostgreSQL berhasil")
        print("Database:", DB_NAME)
        print("User    :", DB_USER)
        return True, engine
    except Exception as e:
        print("❌ Koneksi PostgreSQL gagal")
        print("Periksa DB_USER, DB_PASSWORD, DB_HOST, DB_PORT, dan DB_NAME.")
        print("Detail error:", e)
        return False, None

def create_table(engine):
    metadata = MetaData()

    table_kejadian = Table(
        "kejadian",
        metadata,
        Column("event_id", String, primary_key=True),
        Column("event_time", DateTime(timezone=True)),
    )

    table_sesi = Table(
        "sesi_pengambilan",
        metadata,
        Column("session_id", Integer, primary_key=True, autoincrement=True),
        Column("polled_at", DateTime(timezone=True), nullable=False),
    )

    table_versi = Table(
        "versi_kejadian",
        metadata,
        Column("event_id", String, ForeignKey("kejadian.event_id"), primary_key=True, index=True),
        Column("updated_at", DateTime(timezone=True), primary_key=True),
        Column("session_id", Integer, ForeignKey("sesi_pengambilan.session_id"), nullable=False, index=True),
        Column("place", Text),
        Column("longitude", DOUBLE_PRECISION),
        Column("latitude", DOUBLE_PRECISION),
        Column("magnitude", DOUBLE_PRECISION),
        Column("depth_km", DOUBLE_PRECISION),
        Column("status", String),
    )

    metadata.create_all(engine)
    return table_kejadian, table_sesi, table_versi

def ms_to_wib(ms):
    return datetime.fromtimestamp(ms / 1000, tz=WIB) if ms is not None else None

def get_data_gempa(url_gempa, WIB):
    response = requests.get(url_gempa, timeout=15)  
    response.raise_for_status()
    earthquake_json = response.json()
    
    earthquake_records = {}
    polled_at = datetime.now(WIB)
    for feature in earthquake_json["features"]:
        prop = feature.get("properties", {})
        geometry = feature.get("geometry") or {}
        coords = geometry.get("coordinates") or [None, None, None]

        event_id = feature.get("id")
        if not event_id:
            continue
            
        earthquake_records[event_id] = {
            "event_id": event_id,
            "event_time": ms_to_wib(prop.get("time")),
            "updated_at": ms_to_wib(prop.get("updated")),
            "place": prop.get("place"),
            "longitude": coords[0],
            "latitude": coords[1],
            "magnitude": prop.get("mag"),
            "depth_km": coords[2],
            "status": prop.get("status"),
            "polled_at": polled_at,
        }
    return earthquake_records
    

def insert_data_gempa(table_kejadian, table_sesi, table_versi, data, engine):
    records = list(data.values())
    if not records:
        return None
        
    polled_at = records[0]["polled_at"]

    with engine.begin() as conn:
        stmt_sesi = (
            insert(table_sesi)
            .values(polled_at=polled_at)
            .returning(table_sesi.c.session_id)
        )
        session_id = conn.execute(stmt_sesi).scalar_one()

        kejadian_records = []
        versi_records = []

        for r in records:
            kejadian_records.append({
                "event_id": r["event_id"],
                "event_time": r["event_time"],
            })

            versi_records.append({
                "event_id": r["event_id"],
                "updated_at": r["updated_at"],
                "session_id": session_id,
                "place": r["place"],
                "longitude": r["longitude"],
                "latitude": r["latitude"],
                "magnitude": r["magnitude"],
                "depth_km": r["depth_km"],
                "status": r["status"],
            })

        stmt_kejadian = insert(table_kejadian).values(kejadian_records)
        stmt_kejadian = stmt_kejadian.on_conflict_do_nothing(
            index_elements=["event_id"]
        )
        conn.execute(stmt_kejadian)
        
        stmt_versi = insert(table_versi).values(versi_records)
        stmt_versi = stmt_versi.on_conflict_do_nothing(
            index_elements=["event_id", "updated_at"]
        )
        conn.execute(stmt_versi)

    return session_id

def main():    
    link_USGS = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson"
    USERNAME = input("Masukkan Username : ")
    PASSWORD = input("Masukkan Password : ")
    
    cek_conn, engine = cek_connection(USERNAME, PASSWORD)
    
    if not cek_conn:
        return 
       
    metadata = MetaData()
    table_kejadian, table_sesi, table_versi = create_table(engine)
    print("Mulai mengambil data setiap 60 detik (tekan Ctrl+C untuk berhenti)...")

    try:
        while True:
            try:
                data_gempa = get_data_gempa(link_USGS, WIB)
                session_id = insert_data_gempa(table_kejadian, table_sesi, table_versi, data_gempa, engine)
                print(f"Sesi #{session_id} selesai diproses ({len(data_gempa)} gempa dicek).")
            except Exception as e:
                print(f"[{time.strftime('%H:%M:%S')}] ❌ Terjadi error: {e}")

            time.sleep(60)
    except KeyboardInterrupt:
        print("\nProgram dihentikan.")
    
    

if __name__ == "__main__":
    main()