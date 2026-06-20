LINK YOUTUBE = https://youtu.be/7qtvQtRAgMk?si=JzEAkToX23b8ykhC

LogStream — Distributed Pub-Sub Log Aggregator
Sistem ini adalah log aggregator terdistribusi berbasis publish-subscribe yang dibangun untuk UAS Sistem Terdistribusi. Intinya, publisher mengirim event log ke aggregator, aggregator memastikan setiap event hanya diproses sekali meski dikirim berkali-kali, lalu hasilnya disimpan ke PostgreSQL secara persisten.

Arsitektur
Sistem terdiri dari 4 service yang berjalan di Docker Compose:
publisher  -->  aggregator  -->  broker (Redis)  -->  workers  -->  storage (Postgres)

aggregator — API utama berbasis FastAPI. Menerima event dari publisher, push ke Redis, lalu 4 worker internal memproses event dari Redis dan menyimpannya ke Postgres dalam transaksi atomik.
publisher — Simulator event yang mengirim 20.000 event dengan 35% di antaranya duplikat, untuk menguji ketahanan sistem.
broker — Redis 7 sebagai message queue internal. Tidak ada port yang dibuka ke luar.
storage — PostgreSQL 16 dengan named volume sehingga data tidak hilang meski container dihapus.

Deduplication bekerja lewat UNIQUE constraint (topic, event_id) di database. Worker menggunakan INSERT ... ON CONFLICT DO NOTHING di dalam transaksi READ COMMITTED, sehingga race condition antar worker tidak menyebabkan data duplikat masuk.

Cara Build dan Menjalankan
Pastikan Docker dan Docker Compose sudah terinstall.
bash# Clone atau extract project ini, lalu masuk ke foldernya
cd logstream/

# Build semua image dan jalankan seluruh service
docker compose up --build
Aggregator akan bisa diakses di http://localhost:8080.
Untuk menjalankan publisher secara manual (opsional, karena sudah otomatis jalan):
bashdocker compose run --rm publisher
Untuk menghentikan semua service:
bashdocker compose down
Data Postgres tersimpan di named volume pg_data sehingga tetap ada setelah down. Untuk menghapus data secara total:
bashdocker compose down -v

Endpoints
POST /publish
Menerima satu event atau batch event sekaligus.
Request body satu event:
json{
  "topic": "auth",
  "event_id": "evt-001",
  "timestamp": "2025-06-01T10:00:00Z",
  "source": "myapp",
  "payload": {"action": "login"}
}
Request body batch (kirim sebagai array):
json[
  {"topic": "auth", "event_id": "evt-002", "timestamp": "2025-06-01T10:01:00Z", "source": "myapp", "payload": {}},
  {"topic": "order", "event_id": "evt-003", "timestamp": "2025-06-01T10:02:00Z", "source": "myapp", "payload": {}}
]
Response:
json{"queued": 1, "stream": "log_stream"}

GET /events?topic=
Mengembalikan daftar event unik yang sudah diproses untuk topik tertentu.
bashcurl "http://localhost:8080/events?topic=auth"

GET /stats
Mengembalikan statistik sistem.
bashcurl http://localhost:8080/stats
Response:
json{
  "received": 20000,
  "accepted": 13000,
  "rejected": 7000,
  "workers": 4,
  "uptime_sec": 120
}

received — total event yang masuk ke sistem
accepted — event unik yang berhasil disimpan
rejected — event duplikat yang diabaikan
workers — jumlah worker yang berjalan
uptime_sec — berapa lama aggregator sudah berjalan


GET /health
Liveness probe untuk mengecek apakah aggregator sudah siap.
bashcurl http://localhost:8080/health
Response: {"status": "ok"}

Cara Menjalankan Tests
Install dependensi test terlebih dahulu:
bashpip install pytest httpx
Pastikan docker compose up sudah berjalan, lalu:
bashcd tests/
pytest -v
Total ada 15 test yang mencakup:

Validasi skema event (field wajib, format, nilai kosong)
Deduplication (duplikat hanya tersimpan sekali)
Konkurensi (40 thread paralel mengirim event sama, hasilnya tetap 1 entri)
Konsistensi statistik (received, accepted, rejected)
Persistensi (event bisa dibaca kembali setelah disimpan)
Stress test throughput (500 event, minimal 200 events/detik)

Untuk mengubah target URL jika aggregator berjalan di port berbeda:
bashBASE_URL=http://localhost:8080 pytest -v

Persistensi Data
Data disimpan di dua named volume:
VolumeIsipg_dataData PostgreSQL (event, stats, audit log)broker_dataData Redis
Volume ini tidak ikut terhapus saat docker compose down, sehingga data tetap ada setelah restart. Ini juga yang memastikan dedup store tetap berfungsi setelah container recreate — event yang sudah pernah diproses tidak akan diproses ulang.

Environment Variables
Aggregator
VariableDefaultKeteranganDATABASE_URLwajib diisiPostgreSQL DSNREDIS_URLredis://broker:6379URL Redis brokerSTREAM_KEYlog_streamNama key Redis queueNUM_WORKERS4Jumlah worker konkuren
Publisher
VariableDefaultKeteranganTARGET_URLhttp://aggregator:8080/publishEndpoint aggregatorSOURCE_NAMEpublisher-1Nama service pengirimTOTAL20000Total event yang dikirimDUP_RATE0.35Persentase duplikatBATCH200Jumlah event per batch

Asumsi Desain

Dedup key adalah kombinasi topic dan event_id. Artinya, event_id yang sama di topic berbeda dianggap dua event yang berbeda dan keduanya disimpan.
Isolation level yang dipilih adalah READ COMMITTED karena INSERT ON CONFLICT DO NOTHING sudah atomik di level row, sehingga SERIALIZABLE tidak diperlukan dan hanya menambah overhead.
Publisher menggunakan at-least-once delivery — event bisa dikirim lebih dari sekali, dan sistem yang memastikan tidak ada double processing.
Ordering tidak dijamin total karena 4 worker memproses secara paralel, tapi setiap event tetap tersimpan sekali dengan timestamp dari publisher.
Semua service berjalan di jaringan internal Docker Compose. Redis dan Postgres tidak expose port ke luar host.