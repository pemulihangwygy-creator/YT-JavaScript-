"""Single source of truth for the JavaScript-28 explainer.

Narration (VO), on-screen copy and caption text all live here. The renderer and
the alignment step read this file so the video, captions and VO can never drift
apart. Keep the sentence list and the VO string identical.
"""

CHANNEL = "JavaScript-28"

# kunci scene -> (judul bab, palet aksen)
CHAPTERS = {
    "hook":      ("PERKENALAN",      (247, 216, 74)),
    "anatomy":   ("SUSUNAN",         (86, 214, 255)),
    "micro":     ("SKALA MIKRO",     (255, 120, 96)),
    "symptoms":  ("GEJALA",          (247, 216, 74)),
    "cause":     ("PENYEBAB",        (255, 120, 96)),
    "proof":     ("DATA UJI",        (86, 214, 255)),
    "fix":       ("SOLUSI",          (150, 255, 190)),
    "outro":     ("PENUTUP",         (247, 216, 74)),
}

# Setiap scene: kalimat caption = kalimat VO (urutan sama).
VOICE_SCRIPT = [
    {
        "key": "hook",
        "vo": ("Coba bayangkan, cooler CPU dipasang tanpa pasta termal. "
               "Heatsink tetap kencang, dan kipas tetap berputar. "
               "Tapi di bawahnya, CPU bisa mendidih dalam hitungan detik."),
        "sentences": [
            "Coba bayangkan, cooler CPU dipasang tanpa pasta termal.",
            "Heatsink tetap kencang, dan kipas tetap berputar.",
            "Tapi di bawahnya, CPU bisa mendidih dalam hitungan detik.",
        ],
    },
    {
        "key": "anatomy",
        "vo": ("Ada tiga lapisan yang memisahkan chip CPU dari pendinginnya. "
               "Paling bawah CPU, di tengah pasta termal, paling atas alas heatsink. "
               "Pasta bukan cairan pendingin. Tugasnya cuma satu, mengisi celah."),
        "sentences": [
            "Ada tiga lapisan yang memisahkan chip CPU dari pendinginnya.",
            "Paling bawah CPU, di tengah pasta termal, paling atas alas heatsink.",
            "Pasta bukan cairan pendingin. Tugasnya cuma satu, mengisi celah.",
        ],
    },
    {
        "key": "micro",
        "vo": ("Sekarang kita perbesar sampai seribu kali. "
               "Permukaan logam tidak pernah rata sempurna, selalu ada lembah dan bukit mikroskopis. "
               "Kontak logam ke logam pun cuma sekitar satu persen. "
               "Sisanya sembilan puluh sembilan persen adalah kantong udara. "
               "Dan udara isolator yang buruk, sekitar nol koma nol dua enam watt per meter kelvin, "
               "lima belas ribu kali lebih rendah dari tembaga."),
        "sentences": [
            "Sekarang kita perbesar sampai seribu kali.",
            "Permukaan logam tidak pernah rata sempurna, selalu ada lembah dan bukit mikroskopis.",
            "Kontak logam ke logam pun cuma sekitar satu persen.",
            "Sisanya sembilan puluh sembilan persen adalah kantong udara.",
            "Udara isolator buruk, sekitar 0,026 watt per meter kelvin.",
            "Itu lima belas ribu kali lebih rendah dari tembaga.",
        ],
    },
    {
        "key": "symptoms",
        "vo": ("Kalau celah itu dibiarkan, gejalanya muncul berurutan. "
               "Suhu menembus seratus derajat, lalu CPU menurunkan kecepatan sendiri. "
               "Itulah thermal throttling. "
               "Kipas berputar maksimal, jadi suaranya berisik. "
               "Dan performa anjlok, render serta compile jadi jauh lebih lambat."),
        "sentences": [
            "Kalau celah itu dibiarkan, gejalanya muncul berurutan.",
            "Suhu menembus seratus derajat, lalu CPU menurunkan kecepatan sendiri.",
            "Itulah thermal throttling.",
            "Kipas berputar maksimal, jadi suaranya berisik.",
            "Performa anjlok, render dan compile jauh lebih lambat.",
        ],
    },
    {
        "key": "cause",
        "vo": ("Penyebab paling umum bukan lupa memasang, tapi pasta yang sudah tua. "
               "Setelah tiga sampai lima tahun, pasta mengeras, retak, dan kehilangan daya rekat. "
               "Celah udara melebar, dan panas makin sulit keluar dari CPU."),
        "sentences": [
            "Penyebab paling umum bukan lupa memasang, tapi pasta yang sudah tua.",
            "Setelah tiga sampai lima tahun, pasta mengeras, retak, dan kehilangan daya rekat.",
            "Celah udara melebar, dan panas makin sulit keluar dari CPU.",
        ],
    },
    {
        "key": "proof",
        "vo": ("Ini data dari pengujian CPU yang sama, dengan cooler yang sama. "
               "Dengan pasta termal, suhu beban penuh sekitar tujuh puluh tujuh koma lima derajat. "
               "Tanpa pasta, suhunya naik ke sembilan puluh tiga koma enam derajat. "
               "Selisih enam belas derajat hanya karena satu lapisan tipis."),
        "sentences": [
            "Ini data dari pengujian CPU yang sama, dengan cooler yang sama.",
            "Dengan pasta termal, suhu beban penuh sekitar 77,5 derajat.",
            "Tanpa pasta, suhunya naik ke 93,6 derajat.",
            "Selisih enam belas derajat hanya karena satu lapisan tipis.",
        ],
    },
    {
        "key": "fix",
        "vo": ("Memperbaikinya sederhana, dan bisa dilakukan sendiri. "
               "Lepas cooler, lalu bersihkan pasta lama dengan alkohol sembilan puluh persen. "
               "Beri pasta sebesar sebutir jagung di tengah CPU. "
               "Pasang cooler, dan kencangkan sekrup menyilang supaya tekanannya rata. "
               "Terakhir, cek suhunya di aplikasi pemantau."),
        "sentences": [
            "Memperbaikinya sederhana, dan bisa dilakukan sendiri.",
            "Lepas cooler, lalu bersihkan pasta lama dengan alkohol 90 persen.",
            "Beri pasta sebesar sebutir jagung di tengah CPU.",
            "Pasang cooler, dan kencangkan sekrup menyilang supaya tekanan rata.",
            "Terakhir, cek suhunya di aplikasi pemantau.",
        ],
    },
    {
        "key": "outro",
        "vo": ("Satu tetes pasta bisa menyelamatkan CPU kamu. "
               "Jadi sebelum bilang komputer lemot, cek dulu pasta termalnya. "
               "Terima kasih sudah menonton. Sampai jumpa di video berikutnya di JavaScript-28."),
        "sentences": [
            "Satu tetes pasta bisa menyelamatkan CPU kamu.",
            "Sebelum bilang komputer lemot, cek dulu pasta termalnya.",
            "Terima kasih sudah menonton.",
            "Sampai jumpa di video berikutnya di JavaScript-28.",
        ],
    },
]


def scenes():
    return VOICE_SCRIPT


def all_words(key):
    for sc in VOICE_SCRIPT:
        if sc["key"] == key:
            out = []
            for sent in sc["sentences"]:
                out.extend(w for w in sent.replace(",", " ,").split() if w)
            return out
    return []
