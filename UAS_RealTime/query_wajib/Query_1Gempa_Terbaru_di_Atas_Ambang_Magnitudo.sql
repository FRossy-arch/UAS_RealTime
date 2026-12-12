WITH param AS (
    SELECT 4.5::double precision AS min_mag, 24 AS window_hours
),
poll_terakhir AS (SELECT max(polled_at) AS last_poll FROM sesi_pengambilan)
SELECT t.event_id,
       t.event_time AT TIME ZONE 'Asia/Jakarta' AS waktu_kejadian_wib,
       t.place, t.magnitude, t.depth_km, t.status,
       t.updated_at AT TIME ZONE 'Asia/Jakarta' AS revisi_terakhir_wib
FROM   v_versi_terbaru t
CROSS  JOIN param p
CROSS  JOIN poll_terakhir pt
WHERE  t.magnitude >= p.min_mag
  AND  t.event_time >= pt.last_poll - make_interval(hours => p.window_hours)
  AND  coalesce(t.status, '') <> 'deleted'
ORDER  BY t.event_time DESC;
