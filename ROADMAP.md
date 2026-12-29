# Roadmap

Lima pekerjaan awal yang cocok dijadikan issue. Tandai nomor 1-3 dengan label `good first issue`.

1. **Tabel kode cuaca.** Buat enum dari tabel [Kode Cuaca BMKG](https://www.bmkg.go.id/data/prakiraan-cuaca) (0 Cerah, 3 Berawan, 61 Hujan Ringan, dan seterusnya) beserta tesnya.
2. **Contoh notifikasi.** Tambahkan contoh di `examples/` yang mengirim pesan ke Telegram saat ada gempa baru dalam radius tertentu, lengkap dengan atribusi BMKG.
3. **Contoh notebook.** Peta 15 gempa terakhir dengan data dari `gempa_dirasakan()`.
4. **Pencarian kode wilayah.** Cari kode dari nama kelurahan, misalnya `cari_wilayah("Kemayoran")`. Perlu diskusi soal sumber data dan ukurannya.
5. **Klien async.** Versi `async` dengan perilaku cache dan batas akses yang sama.

Setelah itu: peringatan dini cuaca (CAP), cuaca maritim, dan kualitas udara, yang juga tersedia di Data Terbuka BMKG.
