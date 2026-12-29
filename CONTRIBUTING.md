# Berkontribusi

Terima kasih sudah mau membantu! Kontribusi dalam bahasa Indonesia atau Inggris sama-sama diterima.

## Menyiapkan proyek

Pasang [uv](https://docs.astral.sh/uv/), lalu:

```bash
git clone https://github.com/ariahadid/cuacagempa
cd cuacagempa
uv sync
uv run pytest
```

Sebelum membuka pull request:

```bash
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest
```

Tes biasa tidak memakai internet. Untuk mencoba API BMKG yang asli, jalankan `uv run pytest -m live`.

## Aturan

- Untuk perubahan besar, buka issue dulu supaya arahnya disepakati.
- Setiap perubahan perilaku perlu tes. Contoh data di `tests/data` diambil dari respons asli BMKG.
- Hanya pakai alamat yang didokumentasikan di [Data Terbuka BMKG](https://www.bmkg.go.id/data). Scraping halaman BMKG dilarang oleh ketentuan mereka.
- Jangan menebak informasi keselamatan. Bila BMKG tidak menyebutkannya, kembalikan `None` dan sertakan teks aslinya.
