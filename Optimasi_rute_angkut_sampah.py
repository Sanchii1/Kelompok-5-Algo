import pandas as pd
import numpy as np
import random
import math
import time
import re

# ============================================================
# 1. MEMBACA DATASET EXCEL
# ============================================================
# Awalan r pada path dipakai agar tanda \ tidak dianggap karakter escape.
FILE_EXCEL = "D:\AP\projek\Dataset Rute.xlsx"

def angka_dari_teks(nilai):
    """
    Mengubah isi Excel menjadi angka:
    - '2,3 km' menjadi 2.3
    - '2,8 ton' menjadi 2.8
    - '1 jam 5 menit' menjadi 65
    - '52 menit' menjadi 52
    """
    teks = str(nilai).strip().lower().replace(",", ".")

    if teks in ("nan", "", "none"):
        return 0.0

    if "jam" in teks:
        bagian = teks.replace("menit", "").replace("jam", " ").split()
        angka = [float(x) for x in bagian]
        if len(angka) == 2:
            return angka[0] * 60 + angka[1]
        if len(angka) == 1:
            return angka[0] * 60

    cocok = re.search(r"-?\d+(?:\.\d+)?", teks)
    return float(cocok.group()) if cocok else 0.0


def baca_matriks(nama_sheet):
    """Membaca matriks jarak atau waktu dari sheet Excel."""
    df = pd.read_excel(FILE_EXCEL, sheet_name=nama_sheet, header=None)

    # Baris kedua Excel berisi nama lokasi, kolom B sampai M.
    lokasi_sheet = [str(x).strip() for x in df.iloc[1, 1:13].tolist()]

    # Baris ketiga sampai keempat belas berisi nilai matriks.
    matriks = []
    for i in range(2, 14):
        baris = [angka_dari_teks(x) for x in df.iloc[i, 1:13].tolist()]
        matriks.append(baris)

    return lokasi_sheet, np.array(matriks, dtype=float)


lokasi, jarak = baca_matriks("Jarak")
lokasi_waktu, waktu = baca_matriks("waktu")

# Tonase: kolom A sampai L pada baris ketiga sheet kapasitas
# (TPA Terjun = 0, kemudian tonase 11 pasar).
df_kapasitas = pd.read_excel(FILE_EXCEL, sheet_name="kapasitas", header=None)
tonase = [angka_dari_teks(x) for x in df_kapasitas.iloc[2, 0:12].tolist()]

# ============================================================
# 2. KONFIGURASI DAN VALIDASI DATA
# ============================================================

DEPOT = 0
PASAR = list(range(1, len(lokasi)))
KAPASITAS_TRUK = 8.0

# Parameter waktu (menit). Angka ini asumsi, silakan sesuaikan
# dengan aturan dari dosen.
WAKTU_ANGKUT_PASAR = {     # waktu mengangkut sampah di masing-masing pasar
    "Pasar Marelan": 15,
    "Pasar Helvet": 10,
    "Pasar Petisah": 10,
    "Pasar peringgan": 10,
    "Pasar Padang bulan": 10,
    "Pasar Sukaramai": 20,
    "Pasar Melati": 15,
    "Pasar MMTC": 15,
    "Pasar Aksara": 10,
    "Pasar Mandala": 20,
    "Pasar Simpang Limun": 20,
}
WAKTU_BONGKAR_TPA = 10     # waktu membongkar muatan di TPA setiap perjalanan
BATAS_WAKTU_TRIP = 180     # batas waktu maksimum satu perjalanan

# Mengubah dictionary di atas menjadi list berindeks sama dengan lokasi
# (indeks 0 = TPA = 0 menit).
_angkut_per_nama = {k.strip().lower(): v for k, v in WAKTU_ANGKUT_PASAR.items()}
waktu_angkut = [0.0] + [
    float(_angkut_per_nama[lokasi[p].strip().lower()]) for p in PASAR
]

if len(lokasi) != 12:
    raise ValueError("Dataset harus memiliki 1 TPA dan 11 pasar.")

if len(tonase) != len(lokasi):
    raise ValueError("Jumlah data tonase tidak sama dengan jumlah lokasi.")

if any(tonase[p] > KAPASITAS_TRUK for p in PASAR):
    raise ValueError("Ada pasar dengan tonase melebihi kapasitas truk.")

if any(
    waktu[DEPOT][p] + waktu[p][DEPOT]
    + waktu_angkut[p] + WAKTU_BONGKAR_TPA > BATAS_WAKTU_TRIP
    for p in PASAR
):
    raise ValueError("Ada pasar yang tidak bisa dilayani dalam batas waktu satu perjalanan.")

print("=" * 65)
print("DATASET OPTIMASI RUTE PENGANGKUTAN SAMPAH")
print("=" * 65)
print("Lokasi awal/akhir :", lokasi[DEPOT])
print("Jumlah pasar      :", len(PASAR))
print("Total sampah      :", round(sum(tonase[p] for p in PASAR), 2), "ton")
print("Kapasitas truk    :", KAPASITAS_TRUK, "ton")
print("Minimal perjalanan secara kapasitas:",
      math.ceil(sum(tonase[p] for p in PASAR) / KAPASITAS_TRUK))
print("Batas waktu per perjalanan:", BATAS_WAKTU_TRIP, "menit")
print("Waktu bongkar di TPA      :", WAKTU_BONGKAR_TPA, "menit/perjalanan")
print("Waktu angkut di pasar     :")
for p in PASAR:
    print(f"  {lokasi[p]:<22}+{waktu_angkut[p]:.0f} menit")


# ============================================================
# 3. FUNGSI DASAR PERHITUNGAN
# ============================================================
# Satu solusi disimpan sebagai daftar perjalanan (rute_rute),
# contoh: [[1, 8, 9], [2, 7, 5], ...]. Setiap perjalanan dimulai
# dan diakhiri di TPA Terjun, sehingga TPA tidak ditulis di dalam list.

def muatan_rute(rute):
    """Total tonase satu perjalanan."""
    return sum(tonase[p] for p in rute)


def hitung_total(rute_rute, matriks):
    """
    Menghitung seluruh jarak atau waktu.
    Setiap rute dihitung dari TPA -> pasar-pasar -> kembali ke TPA.
    """
    total = 0.0

    for rute in rute_rute:
        posisi_sebelumnya = DEPOT

        for tujuan in rute:
            total += matriks[posisi_sebelumnya][tujuan]
            posisi_sebelumnya = tujuan

        # Menghitung perjalanan kembali ke TPA Terjun.
        total += matriks[posisi_sebelumnya][DEPOT]

    return total


def waktu_total_rute(rute):
    """
    Waktu total satu perjalanan =
    waktu tempuh + waktu angkut di tiap pasar + waktu bongkar di TPA.
    """
    return (
        hitung_total([rute], waktu)
        + sum(waktu_angkut[p] for p in rute)
        + WAKTU_BONGKAR_TPA
    )


def boleh_masuk(rute, pasar, posisi=None):
    """
    Memeriksa apakah pasar boleh ditambahkan ke rute (di posisi tertentu,
    atau di akhir rute jika posisi tidak diisi) tanpa melanggar
    batas kapasitas truk dan batas waktu perjalanan.
    """
    if posisi is None:
        calon = rute + [pasar]
    else:
        calon = rute[:posisi] + [pasar] + rute[posisi:]

    return (
        muatan_rute(calon) <= KAPASITAS_TRUK + 1e-9
        and waktu_total_rute(calon) <= BATAS_WAKTU_TRIP
    )


def biaya(rute_rute):
    """Fungsi objektif: meminimalkan total jarak perjalanan."""
    return hitung_total(rute_rute, jarak)


def solusi_valid(rute_rute):
    """Memeriksa semua pasar terlayani tepat sekali, muatan <= kapasitas, dan waktu <= batas."""
    semua = sorted(p for rute in rute_rute for p in rute)
    return semua == PASAR and all(
        muatan_rute(r) <= KAPASITAS_TRUK + 1e-9
        and waktu_total_rute(r) <= BATAS_WAKTU_TRIP
        for r in rute_rute
    )


def tampilkan_hasil(nama_algoritma, rute_rute, durasi):
    """Menampilkan rute, muatan, jarak, dan waktu setiap perjalanan."""
    if not solusi_valid(rute_rute):
        raise ValueError("Solusi tidak valid.")

    print("\n" + "=" * 65)
    print(nama_algoritma)
    print("=" * 65)

    for nomor, rute in enumerate(rute_rute, start=1):
        nama_rute = ["TPA Terjun"] + [lokasi[i] for i in rute] + ["TPA Terjun"]

        print(f"\nPerjalanan {nomor}:")
        print(" -> ".join(nama_rute))
        print(f"Muatan : {muatan_rute(rute):.2f} ton")
        print(f"Jarak  : {hitung_total([rute], jarak):.2f} km")
        print(f"Waktu tempuh : {hitung_total([rute], waktu):.0f} menit")
        for p in rute:
            print(f"Angkut {lokasi[p]} : +{waktu_angkut[p]:.0f} menit")
        print(f"Bongkar di TPA : +{WAKTU_BONGKAR_TPA:.0f} menit")
        print(f"Waktu total  : {waktu_total_rute(rute):.0f} menit")

    total_jarak = hitung_total(rute_rute, jarak)
    total_tempuh = hitung_total(rute_rute, waktu)
    total_waktu = sum(waktu_total_rute(r) for r in rute_rute)
    total_muatan = sum(muatan_rute(r) for r in rute_rute)

    print("\nRingkasan:")
    print(f"Jumlah perjalanan : {len(rute_rute)}")
    print(f"Total muatan      : {total_muatan:.2f} ton")
    print(f"Total jarak       : {total_jarak:.2f} km")
    print(f"Total waktu tempuh: {total_tempuh:.0f} menit")
    print(f"Total waktu angkut + bongkar: {total_waktu - total_tempuh:.0f} menit")
    print(f"Total waktu       : {total_waktu:.0f} menit")
    print(f"Waktu komputasi   : {durasi:.4f} detik")

    return total_jarak, total_waktu, total_muatan, len(rute_rute), durasi


# ============================================================
# 4. ALGORITMA GREEDY
# ============================================================

def algoritma_greedy():
    """
    Prinsip Greedy:
    1. Mulai dari TPA Terjun.
    2. Cari pasar terdekat dari posisi sekarang.
    3. Pastikan tonase pasar masih muat di truk.
    4. Kunjungi pasar tersebut dan perbarui posisi serta muatan.
    5. Jika tidak ada pasar yang muat, kembali ke TPA.
    6. Ulangi sampai semua pasar dikunjungi.

    Greedy hanya memilih keputusan terbaik pada langkah saat ini.
    """
    belum_dikunjungi = set(PASAR)
    semua_rute = []

    while belum_dikunjungi:
        rute = []
        posisi = DEPOT
        muatan = 0.0

        while True:
            kandidat = [
                p for p in belum_dikunjungi
                if boleh_masuk(rute, p)
            ]

            if not kandidat:
                break

            # Pilih pasar dengan jarak paling dekat dari posisi sekarang.
            berikutnya = min(kandidat, key=lambda p: jarak[posisi][p])

            rute.append(berikutnya)
            belum_dikunjungi.remove(berikutnya)
            muatan += tonase[berikutnya]
            posisi = berikutnya

        semua_rute.append(rute)

    return semua_rute


# ============================================================
# 5. ALGORITMA ANT COLONY OPTIMIZATION (ACO)
# ============================================================

def algoritma_aco(
    jumlah_semut=30,
    iterasi=200,
    alpha=1.0,
    beta=3.0,
    evaporasi=0.3,
    Q=100.0
):
    """
    Prinsip ACO meniru perilaku semut mencari jalur makanan.

    - Pheromone: jejak virtual pada jalur yang pernah dipilih.
    - Alpha: pengaruh pheromone.
    - Beta: pengaruh jarak (heuristik).
    - Evaporasi: pengurangan pheromone setiap iterasi.
    - Q: konstanta penambahan pheromone.

    Langkah setiap iterasi:
    1. Setiap semut membangun solusi lengkap. Pasar berikutnya dipilih
       secara acak berbobot: pheromone^alpha * (1/jarak)^beta.
       Batas kapasitas 8 ton tetap diperiksa ketika memilih pasar.
    2. Pheromone menguap sebesar nilai evaporasi.
    3. Semut terbaik iterasi dan solusi terbaik sepanjang waktu
       (elitist) menambah pheromone sebesar Q / total jarak.
    """
    n = len(lokasi)

    # Awalnya semua jalur memiliki pheromone yang sama.
    pheromone = np.ones((n, n), dtype=float)

    # Nilai heuristik: jarak pendek memiliki nilai lebih besar.
    heuristik = 1.0 / (jarak + 1e-9)
    np.fill_diagonal(heuristik, 0)

    solusi_terbaik = None
    biaya_terbaik = float("inf")

    def tambah_pheromone(rute_rute, tambahan):
        """Menambah pheromone pada semua jalur yang dilewati solusi."""
        for rute in rute_rute:
            jalur = [DEPOT] + rute + [DEPOT]
            for a, b in zip(jalur, jalur[1:]):
                pheromone[a][b] += tambahan
                pheromone[b][a] += tambahan

    for _ in range(iterasi):
        solusi_iterasi = []

        for _ in range(jumlah_semut):
            belum = set(PASAR)
            semua_rute = []
            rute = []
            posisi = DEPOT
            muatan = 0.0

            while belum:
                # Hanya pasar yang masih muat dan masih dalam batas waktu yang boleh dipilih.
                kandidat = [
                    p for p in belum
                    if boleh_masuk(rute, p)
                ]

                # Jika tidak ada yang muat, truk kembali ke depot.
                if not kandidat:
                    semua_rute.append(rute)
                    rute, posisi, muatan = [], DEPOT, 0.0
                    continue

                # Bobot probabilitas setiap kandidat.
                bobot = np.array([
                    (pheromone[posisi][p] ** alpha)
                    * (heuristik[posisi][p] ** beta)
                    for p in kandidat
                ])

                # Memilih pasar berdasarkan probabilitas.
                berikutnya = random.choices(
                    kandidat, weights=bobot / bobot.sum(), k=1
                )[0]

                rute.append(berikutnya)
                belum.remove(berikutnya)
                muatan += tonase[berikutnya]
                posisi = berikutnya

            semua_rute.append(rute)
            solusi_iterasi.append((semua_rute, biaya(semua_rute)))

        rute_baik, biaya_baik = min(solusi_iterasi, key=lambda x: x[1])

        if biaya_baik < biaya_terbaik:
            biaya_terbaik = biaya_baik
            solusi_terbaik = [r[:] for r in rute_baik]

        # Evaporasi: agar pencarian tidak terpaku pada jalur yang sama.
        pheromone *= (1.0 - evaporasi)

        tambah_pheromone(rute_baik, Q / biaya_baik)
        tambah_pheromone(solusi_terbaik, Q / biaya_terbaik)

    return solusi_terbaik


# ============================================================
# 6. ALGORITMA ADAPTIVE LARGE NEIGHBORHOOD SEARCH (ALNS)
# ============================================================

def destroy_random(rute_rute, jumlah_hapus):
    """Destroy operator 1: menghapus pasar secara acak."""
    dihapus = random.sample(PASAR, jumlah_hapus)
    return dihapus


def destroy_worst(rute_rute, jumlah_hapus):
    """
    Destroy operator 2: menghapus pasar yang kontribusi jaraknya besar.
    Skor = jarak masuk + keluar - jarak langsung tetangga sebelum
    dan sesudahnya. Pemilihan diberi sedikit unsur acak.
    """
    skor_pasar = []

    for rute in rute_rute:
        jalur = [DEPOT] + rute + [DEPOT]
        for k in range(1, len(jalur) - 1):
            sebelum, pasar, sesudah = jalur[k - 1], jalur[k], jalur[k + 1]
            skor = (
                jarak[sebelum][pasar]
                + jarak[pasar][sesudah]
                - jarak[sebelum][sesudah]
            )
            skor_pasar.append((skor, pasar))

    skor_pasar.sort(reverse=True)

    dihapus = []
    while len(dihapus) < jumlah_hapus:
        indeks = int(random.random() ** 3 * len(skor_pasar))
        dihapus.append(skor_pasar.pop(indeks)[1])
    return dihapus


def destroy_related(rute_rute, jumlah_hapus):
    """
    Destroy operator 3: menghapus satu pasar acak beserta
    pasar-pasar yang paling dekat dengannya.
    """
    awal = random.choice(PASAR)
    urut = sorted(PASAR, key=lambda p: jarak[awal][p])
    return urut[:jumlah_hapus]


def opsi_penyisipan(rute_rute, pasar):
    """
    Semua kemungkinan menyisipkan satu pasar, berupa
    (tambahan jarak, indeks rute, posisi). Indeks -1 berarti
    membuka perjalanan baru khusus untuk pasar tersebut.
    """
    opsi = []

    for indeks, rute in enumerate(rute_rute):
        jalur = [DEPOT] + rute + [DEPOT]
        for posisi in range(len(jalur) - 1):
            # Cek per posisi karena urutan memengaruhi waktu perjalanan.
            if not boleh_masuk(rute, pasar, posisi):
                continue

            a, b = jalur[posisi], jalur[posisi + 1]
            tambahan = jarak[a][pasar] + jarak[pasar][b] - jarak[a][b]
            opsi.append((tambahan, indeks, posisi))

    opsi.append((2 * jarak[DEPOT][pasar], -1, 0))
    return sorted(opsi)


def pasang_pasar(rute_rute, pasar, indeks, posisi):
    """Memasukkan pasar ke rute sesuai hasil opsi_penyisipan."""
    if indeks == -1:
        rute_rute.append([pasar])
    else:
        rute_rute[indeks].insert(posisi, pasar)


def repair_greedy(rute_rute, dihapus):
    """
    Repair operator 1: memasukkan kembali setiap pasar pada posisi
    yang menambah jarak paling kecil.
    """
    random.shuffle(dihapus)
    for pasar in dihapus:
        _, indeks, posisi = opsi_penyisipan(rute_rute, pasar)[0]
        pasang_pasar(rute_rute, pasar, indeks, posisi)
    return rute_rute


def repair_regret(rute_rute, dihapus):
    """
    Repair operator 2 (regret-2): pasar yang paling rugi jika tidak
    mendapat posisi terbaiknya dimasukkan lebih dahulu.
    Regret = selisih tambahan jarak terbaik ke-1 dan ke-2 (beda rute).
    """
    sisa = list(dihapus)

    while sisa:
        pilihan, regret_terbesar, opsi_pilihan = None, -1.0, None

        for pasar in sisa:
            terbaik_per_rute = {}
            for tambahan, indeks, posisi in opsi_penyisipan(rute_rute, pasar):
                if indeks not in terbaik_per_rute:
                    terbaik_per_rute[indeks] = (tambahan, indeks, posisi)

            urut = sorted(terbaik_per_rute.values())
            regret = urut[1][0] - urut[0][0] if len(urut) > 1 else 1e6

            if regret > regret_terbesar:
                pilihan, regret_terbesar, opsi_pilihan = pasar, regret, urut[0]

        _, indeks, posisi = opsi_pilihan
        pasang_pasar(rute_rute, pilihan, indeks, posisi)
        sisa.remove(pilihan)

    return rute_rute


def pilih_operator(operator, bobot):
    """Memilih operator berdasarkan bobot adaptif (roulette wheel)."""
    return random.choices(range(len(operator)), weights=bobot, k=1)[0]


def algoritma_alns(
    iterasi=3000,
    suhu_awal_persen=0.05,
    pendinginan=0.998,
    segmen=100,
    reaksi=0.2
):
    """
    ALNS menggunakan beberapa operator penghancuran dan perbaikan.

    Operator destroy:
    - Random removal  : menghapus pasar secara acak.
    - Worst removal   : menghapus pasar dengan kontribusi jarak terbesar.
    - Related removal : menghapus pasar yang berdekatan.

    Operator repair:
    - Greedy insertion : memasukkan pasar pada posisi jarak terbaik.
    - Regret insertion : mendahulukan pasar yang paling rugi bila gagal
                         mendapat posisi terbaik.

    ADAPTIVE:
    Bobot operator diperbarui setiap satu segmen iterasi berdasarkan
    skor yang dihasilkan. Operator yang lebih sering menghasilkan
    solusi baik memperoleh bobot lebih tinggi.

    Simulated Annealing:
    Solusi yang lebih baik diterima. Solusi yang lebih buruk masih
    mungkin diterima berdasarkan suhu untuk menghindari optimum lokal.
    """
    operator_destroy = [destroy_random, destroy_worst, destroy_related]
    operator_repair = [repair_greedy, repair_regret]

    # Semua operator diawali dengan bobot yang sama.
    bobot_destroy = [1.0] * len(operator_destroy)
    bobot_repair = [1.0] * len(operator_repair)

    skor_destroy = [0.0] * len(operator_destroy)
    skor_repair = [0.0] * len(operator_repair)
    pakai_destroy = [0] * len(operator_destroy)
    pakai_repair = [0] * len(operator_repair)

    solusi_sekarang = algoritma_greedy()
    biaya_sekarang = biaya(solusi_sekarang)

    solusi_terbaik = [r[:] for r in solusi_sekarang]
    biaya_terbaik = biaya_sekarang

    suhu = suhu_awal_persen * biaya_sekarang

    for nomor_iterasi in range(1, iterasi + 1):
        i_destroy = pilih_operator(operator_destroy, bobot_destroy)
        i_repair = pilih_operator(operator_repair, bobot_repair)
        pakai_destroy[i_destroy] += 1
        pakai_repair[i_repair] += 1

        # Destroy: hapus 2 sampai 40% dari jumlah pasar.
        jumlah_hapus = random.randint(2, max(2, int(0.4 * len(PASAR))))
        kandidat = [r[:] for r in solusi_sekarang]
        dihapus = operator_destroy[i_destroy](kandidat, jumlah_hapus)
        kandidat = [[p for p in r if p not in dihapus] for r in kandidat]
        kandidat = [r for r in kandidat if r]

        # Repair: masukkan kembali pasar yang dihapus.
        kandidat = operator_repair[i_repair](kandidat, dihapus)
        biaya_kandidat = biaya(kandidat)

        diterima = False
        selisih = biaya_kandidat - biaya_sekarang

        if selisih < 0:
            diterima = True
        elif random.random() < math.exp(-selisih / max(suhu, 1e-9)):
            diterima = True

        # Skor reward:
        # 33 = menemukan solusi terbaik baru.
        # 9  = memperbaiki solusi saat ini.
        # 3  = solusi tidak lebih baik tetapi diterima.
        # 0  = solusi ditolak.
        reward = 0.0

        if biaya_kandidat < biaya_terbaik - 1e-9:
            solusi_terbaik = [r[:] for r in kandidat]
            biaya_terbaik = biaya_kandidat
            reward = 33.0
        elif diterima and selisih < 0:
            reward = 9.0
        elif diterima:
            reward = 3.0

        skor_destroy[i_destroy] += reward
        skor_repair[i_repair] += reward

        if diterima:
            solusi_sekarang = kandidat
            biaya_sekarang = biaya_kandidat

        suhu *= pendinginan

        # Pembaruan bobot operator setiap satu segmen iterasi.
        if nomor_iterasi % segmen == 0:
            for bobot, skor, pakai in (
                (bobot_destroy, skor_destroy, pakai_destroy),
                (bobot_repair, skor_repair, pakai_repair),
            ):
                for i in range(len(bobot)):
                    if pakai[i] > 0:
                        rata_rata = skor[i] / pakai[i]
                        bobot[i] = (1 - reaksi) * bobot[i] + reaksi * rata_rata
                    skor[i], pakai[i] = 0.0, 0

    return solusi_terbaik, bobot_destroy, bobot_repair


# ============================================================
# 7. MENJALANKAN DAN MEMBANDINGKAN ALGORITMA
# ============================================================

if __name__ == "__main__":

    # Seed membuat hasil percobaan lebih mudah direproduksi.
    random.seed(42)
    np.random.seed(42)

    hasil = {}

    # ---------------- GREEDY ----------------
    mulai = time.perf_counter()
    rute_greedy = algoritma_greedy()
    durasi = time.perf_counter() - mulai

    hasil["Greedy"] = tampilkan_hasil("ALGORITMA GREEDY", rute_greedy, durasi)

    # ---------------- ACO ----------------
    mulai = time.perf_counter()
    rute_aco = algoritma_aco()
    durasi = time.perf_counter() - mulai

    hasil["ACO"] = tampilkan_hasil(
        "ALGORITMA ANT COLONY OPTIMIZATION", rute_aco, durasi
    )

    # ---------------- ALNS ----------------
    mulai = time.perf_counter()
    rute_alns, bobot_destroy, bobot_repair = algoritma_alns()
    durasi = time.perf_counter() - mulai

    hasil["ALNS"] = tampilkan_hasil(
        "ALGORITMA ADAPTIVE LARGE NEIGHBORHOOD SEARCH", rute_alns, durasi
    )

    print("\nBobot akhir operator destroy [random, worst, related]:",
          [round(b, 2) for b in bobot_destroy])
    print("Bobot akhir operator repair  [greedy, regret]        :",
          [round(b, 2) for b in bobot_repair])

    # ---------------- PERBANDINGAN ----------------
    print("\n" + "=" * 65)
    print("PERBANDINGAN HASIL ALGORITMA")
    print("=" * 65)

    print(
        f"{'Algoritma':<12}"
        f"{'Jarak (km)':<14}"
        f"{'Waktu Total (menit)':<22}"
        f"{'Total Muatan (ton)':<21}"
        f"{'Jumlah Perjalanan':<20}"
        f"{'Waktu Komputasi (detik)':<24}"
    )

    for nama, (jarak_total, waktu_total, muatan_total, jumlah, durasi) in hasil.items():
        print(
            f"{nama:<12}"
            f"{jarak_total:<14.2f}"
            f"{waktu_total:<22.0f}"
            f"{muatan_total:<21.2f}"
            f"{jumlah:<20d}"
            f"{durasi:<24.4f}"
        )

    terbaik = min(hasil, key=lambda nama: hasil[nama][0])

    print("\nJarak terpendek pada percobaan ini:", terbaik)