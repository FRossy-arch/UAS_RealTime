SELECT v.event_id,
       row_number() OVER w                      AS revisi_ke,
       v.updated_at AT TIME ZONE 'Asia/Jakarta' AS waktu_revisi_wib,
       lag(v.magnitude) OVER w                  AS magnitudo_sebelum,
       v.magnitude                              AS magnitudo,
       round((v.magnitude - lag(v.magnitude) OVER w)::numeric, 2) AS selisih,
       v.depth_km, v.status,
       s.polled_at AT TIME ZONE 'Asia/Jakarta'  AS diambil_pada_wib
FROM   versi_kejadian v
JOIN   sesi_pengambilan s ON s.session_id = v.session_id
WHERE  v.event_id IN (SELECT event_id FROM versi_kejadian
                      GROUP BY event_id HAVING count(*) > 1)
WINDOW w AS (PARTITION BY v.event_id ORDER BY v.updated_at)
ORDER  BY v.event_id, v.updated_at;