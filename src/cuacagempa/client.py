"""Klien untuk Data Terbuka BMKG."""

from __future__ import annotations

import json
import re
import threading
import time
import urllib.error
import urllib.request
from collections import deque
from collections.abc import Callable
from http.client import HTTPException
from typing import Any

from .errors import (
    BatasAksesError,
    HTTPError,
    KoneksiError,
    ResponsTidakValidError,
    WilayahTidakDitemukanError,
)
from .models import Gempa, PrakiraanCuaca

URL_DASAR = "https://www.bmkg.go.id/publik"
_POLA_KODE = re.compile(r"\d{2}\.\d{2}\.\d{2}\.\d{4}")

Pengambil = Callable[[str, float], bytes]
"""Fungsi ``(url, timeout) -> isi respons``. Bisa diganti untuk pengujian."""


def _ambil_http(url: str, timeout: float) -> bytes:
    from . import __version__

    permintaan = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": (f"cuacagempa/{__version__} (+https://github.com/ariahadid/cuacagempa)"),
        },
    )
    try:
        with urllib.request.urlopen(permintaan, timeout=timeout) as respons:
            isi: bytes = respons.read()
            return isi
    except urllib.error.HTTPError as e:
        e.close()
        if e.code == 429:
            raise BatasAksesError(e.code, url) from e
        raise HTTPError(e.code, url) from e
    except (OSError, HTTPException) as e:
        raise KoneksiError(f"Gagal menghubungi BMKG: {e}") from e


class _PembatasAkses:
    """Menahan permintaan agar tidak melewati ``maks`` per ``periode`` detik."""

    def __init__(self, maks: int, periode: float = 60.0) -> None:
        self._maks = maks
        self._periode = periode
        self._riwayat: deque[float] = deque()
        self._kunci = threading.Lock()

    def tunggu(self) -> None:
        with self._kunci:
            sekarang = time.monotonic()
            while self._riwayat and sekarang - self._riwayat[0] >= self._periode:
                self._riwayat.popleft()
            if len(self._riwayat) >= self._maks:
                time.sleep(self._periode - (sekarang - self._riwayat[0]))
                self._riwayat.popleft()
            self._riwayat.append(time.monotonic())


class BMKG:
    """Klien Data Terbuka BMKG.

    >>> bmkg = BMKG()
    >>> bmkg.gempa_terbaru().magnitudo  # doctest: +SKIP
    4.7

    Args:
        timeout: Batas waktu tunggu tiap permintaan, dalam detik.
        cache_gempa: Lama data gempa disimpan di memori, dalam detik (0 = mati).
        cache_cuaca: Lama prakiraan cuaca disimpan di memori, dalam detik (0 = mati).
        maks_per_menit: Batas permintaan. Ketentuan BMKG adalah 60 per menit per IP.
        pengambil: Pengganti fungsi HTTP bawaan, berguna untuk pengujian.
    """

    def __init__(
        self,
        *,
        timeout: float = 10.0,
        cache_gempa: float = 30.0,
        cache_cuaca: float = 1800.0,
        maks_per_menit: int = 60,
        pengambil: Pengambil | None = None,
    ) -> None:
        if not 1 <= maks_per_menit <= 60:
            raise ValueError("maks_per_menit harus 1-60, sesuai batas akses BMKG")
        self._timeout = timeout
        self._cache_gempa = cache_gempa
        self._cache_cuaca = cache_cuaca
        self._pengambil = pengambil or _ambil_http
        self._pembatas = _PembatasAkses(maks_per_menit)
        self._cache: dict[str, tuple[float, Any]] = {}

    def gempa_terbaru(self) -> Gempa:
        """Gempa bumi terbaru."""
        return self._daftar_gempa("gempa")[0]

    def gempa_m5(self) -> list[Gempa]:
        """15 gempa terakhir dengan magnitudo 5,0 ke atas."""
        return self._daftar_gempa("gempa/m5")

    def gempa_dirasakan(self) -> list[Gempa]:
        """15 gempa terakhir yang dirasakan masyarakat."""
        return self._daftar_gempa("gempa/dirasakan")

    def prakiraan_cuaca(self, kode_wilayah: str) -> PrakiraanCuaca:
        """Prakiraan cuaca 3 hari untuk satu kelurahan/desa.

        Args:
            kode_wilayah: Kode tingkat IV Kemendagri, misalnya ``"31.71.03.1001"``.

        Raises:
            ValueError: Format kode salah.
            WilayahTidakDitemukanError: Kode tidak dikenal BMKG.
        """
        if not _POLA_KODE.fullmatch(kode_wilayah):
            raise ValueError(
                f"Kode wilayah {kode_wilayah!r} salah. Gunakan kode kelurahan/desa "
                "seperti '31.71.03.1001'."
            )
        try:
            data = self._ambil(f"cuaca/{kode_wilayah}", self._cache_cuaca)
        except HTTPError as e:
            if e.status == 404:
                raise WilayahTidakDitemukanError(
                    f"BMKG tidak mengenal kode wilayah {kode_wilayah}"
                ) from e
            raise
        return PrakiraanCuaca.dari_bmkg(data)

    def _daftar_gempa(self, jalur: str) -> list[Gempa]:
        data = self._ambil(jalur, self._cache_gempa)
        try:
            isi = data["Infogempa"]["gempa"]
        except (KeyError, TypeError) as e:
            raise ResponsTidakValidError("Respons tidak memuat Infogempa.gempa") from e
        daftar = isi if isinstance(isi, list) else [isi]
        if not daftar:
            raise ResponsTidakValidError("BMKG mengirim daftar gempa kosong")
        return [Gempa.dari_bmkg(item) for item in daftar]

    def _ambil(self, jalur: str, umur_cache: float) -> Any:
        url = f"{URL_DASAR}/{jalur}"
        tersimpan = self._cache.get(url)
        if tersimpan and time.monotonic() < tersimpan[0]:
            return tersimpan[1]
        self._pembatas.tunggu()
        mentah = self._pengambil(url, self._timeout)
        try:
            data = json.loads(mentah)
        except ValueError as e:
            raise ResponsTidakValidError(f"Respons dari {url} bukan JSON") from e
        if umur_cache > 0:
            kini = time.monotonic()
            # Buang yang kedaluwarsa agar memori tidak terus tumbuh di proses panjang.
            for kunci in [k for k, (batas, _) in list(self._cache.items()) if batas <= kini]:
                self._cache.pop(kunci, None)
            self._cache[url] = (kini + umur_cache, data)
        return data
