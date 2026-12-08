# Disclaimer — Program Rekomendasi Menu Warteg (Aljabar Linear dan Matriks)

Mohon baca keterangan berikut sebelum menggunakan atau menilai program ini.

## 1. Sumber Data

Data gizi diambil dari dataset **"Indonesian Food and Drink Nutrition Dataset"** (Anas Fikri Hanif, Kaggle), berisi 1.346 data makanan dan minuman Indonesia.

Tautan: <https://www.kaggle.com/datasets/anasfikrihanif/indonesian-food-and-drink-nutrition-dataset>

Menurut keterangan pada dataset tersebut, datanya berasal dari Tabel Komposisi Pangan Indonesia (TKPI) yang diterbitkan Kementerian Kesehatan RI (panganku.org), lalu dibersihkan dan ditambahi tautan sumber serta data harga pasar dari Shopee dan GoFood.

Kolom yang dipakai: `id`, `name`, `calories` (kkal), `proteins` (g), `carbohydrate` (g). Kolom `fat` (lemak) dan `image` tidak dipakai dalam perhitungan.

## 2. Menu yang Digunakan

Kami hanya mengambil **7 menu dari 1.346 data**, sehingga **tidak** mewakili seluruh menu warteg yang sebenarnya. Nilai gizi tiap menu per 100 gram:

| id   | Menu             | Kalori (kkal) | Protein (g) | Karbohidrat (g) |
|-----:|------------------|--------------:|------------:|----------------:|
| 40   | Ayam goreng paha | 287,0         | 31,0        | 1,7             |
| 468  | Ikan Lele goreng | 252,0         | 19,9        | 0,0             |
| 677  | Kangkung tumis   | 52,0          | 1,8         | 3,0             |
| 921  | Nasi             | 180,0         | 3,0         | 39,8            |
| 1187 | Tahu goreng      | 115,0         | 9,7         | 2,5             |
| 1219 | Telur Ayam dadar | 251,0         | 16,3        | 1,4             |
| 1234 | Tempe Goreng     | 328,0         | 18,4        | 12,8            |

Catatan: nilai gizi makanan olahan (goreng/tumis) bergantung pada cara masak, jumlah minyak, dan ukuran porsi, sehingga dapat berbeda dari kondisi nyata. Dataset memiliki banyak varian untuk jenis makanan yang sama; pilihan yang digunakan adalah varian yang paling mendekati kondisi warteg.

## 3. Harga

Harga pada program ini adalah **asumsi / data ilustrasi, bukan data pasar asli**. Harga warteg yang sebenarnya berbeda menurut kota, wilayah, dan warung. Jangan gunakan "estimasi biaya" dari program sebagai acuan harga pasti.

## 4. Satuan

- Nilai gizi dan harga dinyatakan **per 100 gram**.
- Setiap variabel `x_j` adalah faktor pengali per 100 gram. Contoh: `x = 2,50` berarti 2,50 × 100 g = 250 gram.
- Takaran seperti "porsi nasi" atau "porsi sayur" hanyalah perkiraan konversi dari gram, bukan ukuran baku.

## 5. Batas Target Gizi

Rentang target gizi harian yang kami anggap normal dan sebaiknya dimasukkan pengguna:

| Zat gizi    | Rentang            |
|-------------|--------------------|
| Kalori      | 1.500 – 2.500 kkal |
| Protein     | 50 – 100 gram      |
| Karbohidrat | 200 – 300 gram     |

Rentang ini disederhanakan dari rentang umum kebutuhan gizi dewasa (rujukan: Angka Kecukupan Gizi/AKG Kemenkes RI), bukan anjuran medis. Kebutuhan sebenarnya berbeda tiap orang (usia, jenis kelamin, aktivitas, kondisi kesehatan, dan lain-lain).

**Catatan penting:**

- Tidak semua kombinasi target di dalam rentang di atas menghasilkan solusi. Dengan 7 menu yang tersedia, target di sekitar bagian tengah rentang umumnya menghasilkan porsi yang wajar. Tetapi pada beberapa target, solusi dapat menghasilkan porsi ekstrem atau kombinasi yang tidak memadai.
- Program masih dapat menerima masukan di luar rentang normal (contoh: kalori 500 – 4.000 kkal, protein 10 – 250 g, karbohidrat 20 – 600 g), tetapi hasilnya tidak dijamin wajar.

## 6. Cara Menjalankan

Pastikan file `Main.py` dan `Dataset_Warteg_Allin.csv` berada di folder yang sama.

```bash
pip install streamlit pandas numpy sympy
python -m streamlit run Main.py
```

## 7. Keterbatasan Metode (Penting)

1. Program memodelkan target gizi sebagai sistem persamaan linear **A·x = b** (kalori, protein, karbohidrat harus tepat sama dengan target). Karena itu sering tidak ada kombinasi yang wajar, dan program dapat menampilkan status "INKONSISTEN" atau "PORSI NEGATIF".
2. Pencarian biaya termurah memakai grid (1–2 variabel bebas) atau 50.000 sampel acak (3 variabel bebas atau lebih), **bukan optimasi eksak**. Hasilnya merupakan pendekatan dan bisa lebih mahal dari kombinasi lain yang lebih kecil porsi atau lebih mahal dalam penyelesaian linear.
3. Program tidak memperhitungkan lemak, serat, gula, natrium, vitamin, mineral, alergi, pantangan, ataupun batas wajar porsi per menu.
4. Budget hanya menjadi pembanding hasil; program tidak menjamin hasilnya masuk dalam budget.

## 8. Bukan Saran Medis

Program ini dibuat untuk tujuan pembelajaran (penerapan aljabar linear: eliminasi Gauss-Jordan, ruang null, dan solusi parametrik). Keluaran program **bukan pengganti saran dokter atau ahli gizi** dan tidak boleh dianggap sebagai rencana makan, diagnosis, atau rekomendasi medis.
