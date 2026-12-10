# Kelompok-5-Algo

# Optimasi Rute Pengangkutan Sampah

Program ini dibuat untuk mencari rute pengangkutan sampah dari 11 pasar. Truk berangkat dari TPA Terjun, mengangkut sampah di pasar, lalu kembali lagi ke TPA Terjun. Ada tiga algoritma yang dibandingkan, yaitu Greedy, Ant Colony Optimization (ACO), dan Adaptive Large Neighborhood Search (ALNS).

Tujuan program adalah mencari total jarak yang paling pendek dengan aturan berikut:

- Setiap pasar dikunjungi tepat satu kali
- Kapasitas truk maksimal 8 ton
- Waktu satu perjalanan maksimal 180 menit
- Waktu bongkar di TPA 10 menit
- Waktu angkut di setiap pasar 10 sampai 20 menit

Waktu angkut dan bongkar merupakan asumsi, sehingga bisa disesuaikan.

## Algoritma

### Greedy

Greedy memilih pasar terdekat dari posisi truk saat ini, selama muatan dan waktunya masih mencukupi. Jika tidak ada pasar yang bisa ditambahkan, truk kembali ke TPA lalu memulai perjalanan baru. Cara ini cepat, tetapi pilihan yang sudah dibuat tidak bisa diperbaiki lagi.

### Ant Colony Optimization (ACO)

ACO meniru cara semut mencari jalur. Setiap semut menyusun rute, dan jalur yang menghasilkan jarak pendek diberi jejak (pheromone) lebih banyak. Semakin kuat jejak dan semakin dekat jaraknya, semakin besar peluang jalur tersebut dipilih. Sebagian jejak menguap di setiap iterasi. Program memakai 30 semut, 200 iterasi, dan tingkat penguapan 0,3.

### Adaptive Large Neighborhood Search (ALNS)

ALNS dimulai dari hasil Greedy, kemudian memperbaikinya berulang kali sebanyak 3000 iterasi. Pada setiap iterasi, 2 sampai 4 pasar dikeluarkan dari rute lalu dimasukkan kembali.

Ada tiga cara mengeluarkan pasar:

- Secara acak
- Mengutamakan pasar yang paling menambah jarak
- Memilih pasar yang letaknya berdekatan

Ada dua cara memasukkan pasar kembali:

- Greedy, yaitu mencari posisi dengan tambahan jarak terkecil
- Regret, yaitu mendahulukan pasar yang paling rugi jika tidak mendapat posisi terbaiknya

Cara yang sering memberikan hasil bagus akan lebih sering dipilih. Solusi yang lebih buruk kadang tetap diterima agar pencarian tidak terjebak pada satu hasil saja.

## Struktur Program

1. Membaca dataset Excel
2. Pengaturan dan pemeriksaan data
3. Fungsi perhitungan jarak, waktu, dan muatan
4. Algoritma Greedy
5. Algoritma ACO
6. Algoritma ALNS
7. Menjalankan dan membandingkan hasil

## Dataset

File Dataset Rute.xlsx berisi tiga sheet:

- Jarak: jarak antar lokasi dalam km
- waktu: waktu tempuh antar lokasi dalam menit
- kapasitas: jumlah sampah setiap lokasi dalam ton

Pada sheet Jarak dan waktu, nama lokasi ada di B2 sampai M2 dan nilainya di B3 sampai M14. Pada sheet kapasitas, nilainya ada di A3 sampai L3. TPA Terjun berada di urutan pertama, dan urutan lokasi di semua sheet harus sama.

## Cara Menjalankan

Unduh repositori dan masuk ke foldernya:

    git clone https://github.com/Sanchii1/Kelompok-5-Algo.git
    cd Kelompok-5-Algo

Pasang library yang dibutuhkan:

    pip install pandas numpy openpyxl

Buka file program, lalu pastikan lokasi dataset seperti ini:

    FILE_EXCEL = "Dataset Rute.xlsx"

Jalankan program:

    python Optimasi_rute_angkut_sampah.py

## Hasil

Program menampilkan rute, muatan, jarak, dan waktu setiap perjalanan. Di bagian akhir ada tabel perbandingan ketiga algoritma serta algoritma dengan jarak terpendek. Ketiga algoritma ini tidak menjamin hasil yang paling optimal.
