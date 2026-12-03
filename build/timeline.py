"""Story beats + caption script for the video. Timings in seconds."""

CHANNEL = "JavaScript-28"

SCENES = [
    # (key, start, duration)
    ("hook",     0.0, 12.6),
    ("anatomy", 12.6, 11.6),
    ("micro",   24.2, 19.4),
    ("symptoms", 43.6, 14.2),
    ("cause",   57.8, 17.6),
    ("proof",   75.4, 13.4),
    ("fix",     88.8, 17.6),
    ("outro",  106.4, 10.0),
]

# (start, end, text) — burned-in captions near the lower third
CAPTIONS = [
    (0.55, 3.10, "Ini yang bakal kamu lihat kalau cooler CPU dipasang tanpa pasta termal."),
    (3.20, 5.55, "Kelihatannya aman: heatsink kencang, kipas muter, semua normal."),
    (5.65, 8.55, "Tapi di bawahnya, CPU-nya bakal mendidih dalam hitungan detik."),
    (8.70, 11.85, "Panas naik ke lebih dari 100°C, dan komputer langsung mati sendiri."),
    (12.75, 15.90, "Coba kita bedah. Ada tiga lapisan yang memisahkan CPU dan pendinginnya."),
    (16.00, 18.95, "Paling bawah CPU, lalu pasta termal, lalu alas heatsink atau cooler."),
    (19.05, 22.55, "Pasta itu bukan cairan pendingin. Tugasnya cuma satu: mengisi celah."),
    (22.65, 24.15, "Karena permukaannya nggak pernah rata sempurna."),
    (24.35, 27.60, "Kalau dibesarkan seribu kali, dua permukaan logam itu bergelombang."),
    (27.70, 31.05, "Kontak aslinya cuma sekitar satu persen. Sisanya celah berisi udara."),
    (31.15, 34.75, "Dan udara itu isolator terburuk: sekitar 0,026 W per meter-kelvin."),
    (34.90, 38.35, "Bandingkan dengan tembaga yang sekitar 400. Bedanya lebih dari 15.000 kali."),
    (38.45, 41.75, "Jadi udara di celah itu bekerja seperti selimut yang menahan panas."),
    (41.85, 43.55, "Pasta termal menggantikan udara itu dengan bahan yang jauh lebih baik."),
    (43.75, 46.60, "Efeknya langsung kelihatan. Pertama, suhu mental di angka 100°C."),
    (46.70, 49.60, "Begitu batas tercapai, CPU menurunkan kecepatan sendiri: thermal throttling."),
    (49.70, 52.75, "Kedua, kipas berputar maksimal terus, jadi berisik dan panas."),
    (52.85, 55.90, "Ketiga, performa anjlok: FPS turun, render dan compile jadi lambat."),
    (56.00, 57.70, "Dan yang paling parah, CPU bisa mati mendadak saat dipakai."),
    (57.95, 61.10, "Penyebab utamanya sering sepele: pasta termal yang sudah kering."),
    (61.20, 64.85, "Setelah tiga sampai lima tahun, pasta mengeras dan mulai pecah."),
    (64.95, 68.60, "Kontak logam makin sempit, celah udara makin lebar, dan panas makin terjebak."),
    (68.70, 72.10, "Panasnya nggak bisa lari ke heatsink, jadi menumpuk di CPU."),
    (72.20, 75.35, "Gejalanya: suhu naik pelan-pelan tiap bulan, bukan langsung sekaligus."),
    (75.55, 79.30, "Ini data nyata dari pengujian CPU yang sama dengan cooler yang sama."),
    (79.40, 82.85, "Dengan pasta termal, suhu beban penuh sekitar 77,5 derajat Celsius."),
    (82.95, 86.35, "Tanpa pasta, suhunya melonjak ke 93,6 derajat Celsius. Selisih 16 derajat."),
    (86.45, 88.75, "Dan itu masih pakai kipas. Tanpa kipas, langsung thermal trip."),
    (88.95, 92.20, "Solusinya sederhana. Lepas cooler, lalu bersihkan pasta lama."),
    (92.30, 95.55, "Pakai alkohol 90 persen dan kain yang nggak meninggalkan serat."),
    (95.65, 99.30, "Kasih sebutir jagung pasta di tengah CPU. Nggak perlu penuhi seluruh permukaan."),
    (99.40, 103.00, "Pasang cooler-nya, kencangkan sekrup menyilang supaya tekanannya rata."),
    (103.10, 106.30, "Terakhir, cek suhu di HWiNFO saat idle dan saat beban penuh."),
    (106.55, 109.90, "Satu tetes pasta bisa bikin beda sampai 16 derajat Celsius."),
    (110.00, 113.20, "Jadi sebelum bilang CPU-mu lemot, cek dulu pasta termalnya."),
    (113.35, 116.10, "Subscribe buat tips PC lainnya di JavaScript-28."),
]
