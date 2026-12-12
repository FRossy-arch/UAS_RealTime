WITH terbaru AS (
    SELECT t.*,
           CASE WHEN t.depth_km IS NULL THEN 'Tidak diketahui'
                WHEN t.depth_km <  70   THEN 'Dangkal (<70 km)'
                WHEN t.depth_km <  300  THEN 'Menengah (70-300 km)'
                ELSE 'Dalam (>=300 km)' END AS kelas_kedalaman,
           CASE WHEN t.depth_km IS NULL THEN 4 WHEN t.depth_km < 70 THEN 1
                WHEN t.depth_km < 300 THEN 2 ELSE 3 END AS urutan_kelas
    FROM   v_versi_terbaru t
    WHERE  coalesce(t.status, '') <> 'deleted'
)
SELECT date_trunc('hour', event_time AT TIME ZONE 'Asia/Jakarta') AS jam_wib,
       kelas_kedalaman,
       count(*)                          AS jumlah_kejadian,
       round(avg(magnitude)::numeric, 2) AS rata2_magnitudo,
       max(magnitude)                    AS magnitudo_maks
FROM   terbaru
GROUP  BY jam_wib, kelas_kedalaman, urutan_kelas
ORDER  BY jam_wib DESC, urutan_kelas;
