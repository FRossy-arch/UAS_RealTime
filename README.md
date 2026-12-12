# Sistem Pemantauan Gempa Bumi Real-Time (USGS GeoJSON & PostgreSQL)

## 1. Gambaran Umum Sistem

Sistem ini memantau kejadian gempa bumi secara berkala (*near real-time*) dari layanan publik **USGS Earthquake Hazards Program** (`all_day.geojson`). Karena informasi gempa dari USGS dapat mengalami revisi (perubahan magnitudo, kedalaman, lokasi, maupun status dari `automatic` ke `reviewed`), basis data dirancang untuk menyimpan **setiap versi kejadian** beserta waktu pengambilan (*polling*) tanpa menimpa riwayat sebelumnya.

## 2. Identitas dan Peran Kelompok

| Nama | NPM | Peran | Tanggung Jawab Utama |
| :--- | :--- | :--- | :--- |
| Florentino Rossy | 240712763 | Koordinator Akuisisi | Menguji sumber USGS, membuat kolektor (`app.py`), menyiapkan log. |
| Raymundus Epifani Mahendra Bayuaji Budi Nugroho | 240712778 | Koordinator Basis Data | Merancang ERD, normalisasi, skema fisik, kendala, dan indeks. |
| Marvela Visinice Jalu | 240712804 | Koordinator Analitik | Menyusun query wajib, membangun dashboard, memimpin demo. |
| Kadek Yudi Darmawan | 240712816 | Koordinator Pengujian | Menyiapkan skenario uji, data uji berlabel, dan memverifikasi README. |

## 3. Struktur Repositori

```text
.
├── SourceCode_PemantauanGempaRealTime_2763_2778_2804_2816/
│   ├── app.py
│   └── dashboard.py
├── Test/
│   ├── rusak.json
│   ├── tanpa_id.geojson
│   └── tanpa_update.geojson
├── Sample data/
│   └── sampel_all_day_1202.geojson
├── Query wajib/
│   ├── Query_1Gempa_Terbaru_di_Atas_Ambang_Magnitudo.sql
│   ├── Query_2Rekap_per_Jam_dan_Kelas_Kedalaman.sql
│   └── Query_3Riwayat_Revisi_Magnitudo_per_Kejadian.sql
├── requirements.txt
└── README.md
```

## 4. Prasyarat & Instalasi

### Prasyarat
* **Python** 3.10 atau lebih baru
* **PostgreSQL** 16 atau lebih baru

### Instalasi Dependensi
Download `requirements.txt`, lalu instal seluruh pustaka yang diperlukan melalui Command Prompt (CMD):

```cmd
pip install -r requirements.txt
```

## 5. Langkah-Langkah Menjalankan Sistem

### Mengambil Data (`app.py`)
1. Buka **CMD**, lalu pindahkan *path* ke tempat `app.py` berada dan jalankan `app.py` dengan perintah:
   ```cmd
   python app.py
   ```
2. `app.py` akan meminta **username** dan **password** dari pgAdmin. Jika berhasil, `app.py` akan mengambil data dari API USGS setiap 60 detik.
3. Jika ingin menghentikan `app.py`, tekan **`Ctrl + C`** untuk menghentikan program.

### Menampilkan Dashboard (`dashboard.py`)
1. Buka **CMD**, lalu pindahkan *path* ke tempat `dashboard.py` berada dan jalankan `dashboard.py` dengan perintah:
   ```cmd
   streamlit run dashboard.py
   ```
2. Dashboard akan meminta untuk memasukkan **password** terlebih dahulu. Setelah password dimasukkan, tekan tombol **Refresh**.

## 6. Query Wajib

Seluruh file query wajib tersimpan di dalam folder `Query wajib/`:

1. Untuk menguji logika revisi dengan data sintetis berlabel (`TEST-EQ-001` s.d. `TEST-EQ-004`), jalankan `Query wajib/Query_1Gempa_Terbaru_di_Atas_Ambang_Magnitudo.sql` melalui pgAdmin atau `psql`.
2. Jalankan query wajib yang tersedia di `Query wajib/Query_2Rekap_per_Jam_dan_Kelas_Kedalaman.sql`.
3. Jalankan `Query wajib/Query_3Riwayat_Revisi_Magnitudo_per_Kejadian.sql`. Setelah selesai pengujian, hapus data uji menggunakan blok `CLEANUP` di bagian akhir file tersebut.

## 7. Sumber Data & Atribusi

* **Sumber Data:** [USGS Earthquake Hazards Program — All Earthquakes (Past Day)](https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson) (diambil 2 Desember 2026, 10:56–13:17 WIB)
* **Dokumentasi API:** [USGS GeoJSON Summary Format](https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php)
* **Pustaka Pihak Ketiga:** `SQLAlchemy`, `psycopg2`, `Requests`, `Streamlit`, `Pandas`
