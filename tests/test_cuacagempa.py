from __future__ import annotations

import io
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from email.message import Message
from pathlib import Path

import pytest

import cuacagempa.client as modul_client
from cuacagempa import (
    ATRIBUSI,
    BMKG,
    BatasAksesError,
    Dirasakan,
    Gempa,
    HTTPError,
    KoneksiError,
    ResponsTidakValidError,
    WilayahTidakDitemukanError,
)
from cuacagempa.__main__ import main

DATA = Path(__file__).parent / "data"
KODE = "31.71.03.1001"
BERKAS = {
    "/gempa": "gempa_terbaru.json",
    "/gempa/m5": "gempa_m5.json",
    "/gempa/dirasakan": "gempa_dirasakan.json",
    f"/cuaca/{KODE}": "cuaca.json",
}


class PengambilPalsu:
    """Membaca contoh respons asli BMKG dari berkas, tanpa internet."""

    def __init__(self) -> None:
        self.dipanggil: list[str] = []

    def __call__(self, url: str, timeout: float) -> bytes:
        self.dipanggil.append(url)
        jalur = url.removeprefix(modul_client.URL_DASAR)
        if jalur not in BERKAS:
            raise HTTPError(404, url)
        return (DATA / BERKAS[jalur]).read_bytes()


@pytest.fixture
def pengambil() -> PengambilPalsu:
    return PengambilPalsu()


@pytest.fixture
def bmkg(pengambil: PengambilPalsu) -> BMKG:
    return BMKG(pengambil=pengambil)


def buat_gempa(**ubahan: str) -> Gempa:
    data = json.loads((DATA / "gempa_terbaru.json").read_text())["Infogempa"]["gempa"]
    return Gempa.dari_bmkg(data | ubahan)


def klien_isi(isi: bytes) -> BMKG:
    return BMKG(pengambil=lambda url, timeout: isi)


# --- Gempa ---------------------------------------------------------------


def test_gempa_terbaru(bmkg: BMKG) -> None:
    gempa = bmkg.gempa_terbaru()
    assert gempa.waktu == datetime(2026, 12, 28, 18, 45, 30, tzinfo=UTC)
    assert gempa.waktu_wib.isoformat() == "2026-12-29T01:45:30+07:00"
    assert (gempa.magnitudo, gempa.kedalaman_km) == (4.7, 14.0)
    assert (gempa.lintang, gempa.bujur) == (0.57, 126.82)
    assert gempa.url_shakemap == "https://cdn.bmkg.go.id/20261229014530.mmi.jpg"
    assert gempa.dirasakan == (Dirasakan("Ternate", 3, 3), Dirasakan("Tidore", 3, 3))


def test_gempa_m5(bmkg: BMKG) -> None:
    daftar = bmkg.gempa_m5()
    assert [g.magnitudo for g in daftar] == [5.2, 5.4, 6.8]
    assert daftar[0].lintang == -3.12
    assert daftar[0].berpotensi_tsunami is False
    assert daftar[0].dirasakan == ()
    assert daftar[0].url_shakemap is None


def test_gempa_dirasakan_dua_gaya_penulisan_rentang(bmkg: BMKG) -> None:
    daftar = bmkg.gempa_dirasakan()
    assert daftar[1].dirasakan[0] == Dirasakan("Plered", 2, 3)  # "II - III Plered"
    assert daftar[2].dirasakan == (Dirasakan("Siberut Selatan", 3, 4),)  # "III-IV ..."
    assert daftar[0].potensi is None


@pytest.mark.parametrize(
    ("potensi", "hasil"),
    [
        ("Tidak berpotensi tsunami", False),
        ("Berpotensi tsunami untuk diteruskan pada masyarakat", True),
        ("Gempa ini dirasakan untuk diteruskan pada masyarakat", None),
        ("Belum dipastikan berpotensi tsunami", None),
        ("", None),
    ],
)
def test_potensi_tsunami_tidak_menebak(potensi: str, hasil: bool | None) -> None:
    assert buat_gempa(Potensi=potensi).berpotensi_tsunami is hasil


def test_dirasakan_yang_tidak_dikenali_tetap_dipertahankan() -> None:
    assert buat_gempa(Dirasakan="Ternate, III Tidore").dirasakan == (
        Dirasakan("Ternate", None, None),
        Dirasakan("Tidore", 3, 3),
    )


def test_jarak_km() -> None:
    gempa = buat_gempa(Coordinates="0,0")
    assert gempa.jarak_km(0, 0) == 0
    assert gempa.jarak_km(0, 1) == pytest.approx(111.195, abs=0.01)


# --- Cuaca ---------------------------------------------------------------


def test_prakiraan_cuaca(bmkg: BMKG) -> None:
    hasil = bmkg.prakiraan_cuaca(KODE)
    assert hasil.lokasi.desa == "Kemayoran"
    assert hasil.waktu_analisis == datetime(2026, 12, 28, 12, tzinfo=UTC)
    assert len(hasil.prakiraan) == 22

    awal = hasil.prakiraan[0]
    assert awal.waktu == datetime(2026, 12, 29, 1, tzinfo=UTC)
    assert awal.waktu_lokal.isoformat() == "2026-12-29T08:00:00+07:00"
    assert awal.waktu_lokal.utcoffset() == timedelta(hours=7)
    assert (awal.suhu_c, awal.kelembapan_persen, awal.cuaca) == (28, 83, "Berawan")
    assert awal.jarak_pandang is None


@pytest.mark.parametrize(
    "kode", ["", "31", "31.71.03", "3171031001", f"{KODE}/../gempa", f"{KODE}\n"]
)
def test_format_kode_salah_tidak_dikirim(bmkg: BMKG, pengambil: PengambilPalsu, kode: str) -> None:
    with pytest.raises(ValueError, match="Kode wilayah"):
        bmkg.prakiraan_cuaca(kode)
    assert pengambil.dipanggil == []


def test_wilayah_tidak_ditemukan(bmkg: BMKG) -> None:
    with pytest.raises(WilayahTidakDitemukanError):
        bmkg.prakiraan_cuaca("99.99.99.9999")


# --- Respons rusak -------------------------------------------------------


@pytest.mark.parametrize(
    "isi",
    [
        b"<html>gangguan</html>",
        b"[]",
        b'{"Infogempa": {}}',
        b'{"Infogempa": {"gempa": []}}',
        b'{"Infogempa": {"gempa": {"Magnitude": "5"}}}',
    ],
)
def test_respons_gempa_tidak_valid(isi: bytes) -> None:
    with pytest.raises(ResponsTidakValidError):
        klien_isi(isi).gempa_terbaru()


@pytest.mark.parametrize("isi", [b"{}", b"[]", b'{"lokasi": {}, "data": [{}]}'])
def test_respons_cuaca_tidak_valid(isi: bytes) -> None:
    with pytest.raises(ResponsTidakValidError):
        klien_isi(isi).prakiraan_cuaca(KODE)


# --- Cache dan batas akses -----------------------------------------------


class JamPalsu:
    def __init__(self, monkeypatch: pytest.MonkeyPatch) -> None:
        self.kini = 1000.0
        self.tidur: list[float] = []
        monkeypatch.setattr(time, "monotonic", lambda: self.kini)
        monkeypatch.setattr(time, "sleep", self._tidur)

    def _tidur(self, detik: float) -> None:
        self.tidur.append(detik)
        self.kini += detik


def test_cache_dipakai_lalu_kedaluwarsa(
    monkeypatch: pytest.MonkeyPatch, pengambil: PengambilPalsu
) -> None:
    jam = JamPalsu(monkeypatch)
    bmkg = BMKG(pengambil=pengambil, cache_gempa=30)
    bmkg.gempa_terbaru()
    jam.kini += 29
    bmkg.gempa_terbaru()
    assert len(pengambil.dipanggil) == 1
    jam.kini += 1
    bmkg.gempa_terbaru()
    assert len(pengambil.dipanggil) == 2


def test_cache_kedaluwarsa_dibuang(
    monkeypatch: pytest.MonkeyPatch, pengambil: PengambilPalsu
) -> None:
    jam = JamPalsu(monkeypatch)
    bmkg = BMKG(pengambil=pengambil)
    bmkg.gempa_terbaru()
    jam.kini += 31
    bmkg.gempa_m5()
    assert [url.rsplit("/", 1)[-1] for url in bmkg._cache] == ["m5"]


def test_batas_akses_menahan_permintaan(
    monkeypatch: pytest.MonkeyPatch, pengambil: PengambilPalsu
) -> None:
    jam = JamPalsu(monkeypatch)
    bmkg = BMKG(pengambil=pengambil, cache_gempa=0, maks_per_menit=2)
    bmkg.gempa_terbaru()
    jam.kini += 10
    bmkg.gempa_terbaru()
    assert jam.tidur == []
    bmkg.gempa_terbaru()
    assert jam.tidur == [50.0]


@pytest.mark.parametrize("batas", [0, 61])
def test_batas_akses_harus_sesuai_ketentuan(batas: int) -> None:
    with pytest.raises(ValueError, match="1-60"):
        BMKG(maks_per_menit=batas)


# --- HTTP ----------------------------------------------------------------


def ganti_urlopen(monkeypatch: pytest.MonkeyPatch, fungsi: Callable[..., object]) -> None:
    monkeypatch.setattr(urllib.request, "urlopen", fungsi)


def test_http_berhasil(monkeypatch: pytest.MonkeyPatch) -> None:
    diterima: list[urllib.request.Request] = []

    def palsu(permintaan: urllib.request.Request, timeout: float) -> io.BytesIO:
        diterima.append(permintaan)
        return io.BytesIO((DATA / "gempa_terbaru.json").read_bytes())

    ganti_urlopen(monkeypatch, palsu)
    assert BMKG().gempa_terbaru().magnitudo == 4.7
    assert diterima[0].full_url == "https://www.bmkg.go.id/publik/gempa"
    assert "cuacagempa/" in (diterima[0].get_header("User-agent") or "")


@pytest.mark.parametrize(("status", "jenis"), [(429, BatasAksesError), (500, HTTPError)])
def test_http_gagal(monkeypatch: pytest.MonkeyPatch, status: int, jenis: type[HTTPError]) -> None:
    def palsu(permintaan: urllib.request.Request, timeout: float) -> object:
        raise urllib.error.HTTPError(permintaan.full_url, status, "gagal", Message(), io.BytesIO())

    ganti_urlopen(monkeypatch, palsu)
    with pytest.raises(jenis) as info:
        BMKG().prakiraan_cuaca(KODE)
    assert info.value.status == status


@pytest.mark.parametrize("sebab", [urllib.error.URLError("putus"), TimeoutError("lama")])
def test_koneksi_gagal(monkeypatch: pytest.MonkeyPatch, sebab: Exception) -> None:
    def palsu(permintaan: urllib.request.Request, timeout: float) -> object:
        raise sebab

    ganti_urlopen(monkeypatch, palsu)
    with pytest.raises(KoneksiError):
        BMKG().gempa_terbaru()


# --- Terminal ------------------------------------------------------------


@pytest.mark.parametrize(
    ("argumen", "isi"),
    [
        (["gempa"], "M 4.7"),
        (["gempa", "m5"], "Tidak berpotensi tsunami"),
        (["gempa", "dirasakan"], "III-IV Siberut Selatan"),
        (["cuaca", KODE], "Kemayoran"),
    ],
)
def test_cli_selalu_menampilkan_atribusi(
    bmkg: BMKG, capsys: pytest.CaptureFixture[str], argumen: list[str], isi: str
) -> None:
    assert main(argumen, bmkg) == 0
    keluaran = capsys.readouterr().out
    assert isi in keluaran
    assert ATRIBUSI in keluaran


def test_cli_json(bmkg: BMKG, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["gempa", "--json"], bmkg) == 0
    hasil = json.loads(capsys.readouterr().out)
    assert hasil["atribusi"] == ATRIBUSI
    assert hasil["data"][0]["waktu"] == "2026-12-28T18:45:30+00:00"


def test_cli_kesalahan(bmkg: BMKG, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["cuaca", "31"], bmkg) == 1
    assert "Kesalahan" in capsys.readouterr().err


# --- API asli (jalankan manual: pytest -m live) --------------------------


@pytest.mark.live
def test_api_asli() -> None:
    bmkg = BMKG()
    assert bmkg.gempa_terbaru().magnitudo > 0
    assert bmkg.gempa_m5()
    assert bmkg.gempa_dirasakan()
    assert bmkg.prakiraan_cuaca(KODE).prakiraan
