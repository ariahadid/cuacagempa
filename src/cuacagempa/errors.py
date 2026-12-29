"""Kesalahan yang dapat muncul saat memakai cuacagempa."""

from __future__ import annotations


class CuacaGempaError(Exception):
    """Induk semua kesalahan di library ini."""


class KoneksiError(CuacaGempaError):
    """Server BMKG tidak dapat dihubungi atau terlalu lama merespons."""


class HTTPError(CuacaGempaError):
    """BMKG membalas dengan status HTTP selain 200."""

    def __init__(self, status: int, url: str) -> None:
        self.status = status
        self.url = url
        super().__init__(f"BMKG membalas HTTP {status} untuk {url}")


class BatasAksesError(HTTPError):
    """Batas akses BMKG terlampaui (HTTP 429). Tunggu sebelum mencoba lagi."""


class WilayahTidakDitemukanError(CuacaGempaError):
    """Kode wilayah benar formatnya, tetapi tidak dikenal BMKG."""


class ResponsTidakValidError(CuacaGempaError):
    """Isi respons tidak sesuai format yang didokumentasikan BMKG."""
