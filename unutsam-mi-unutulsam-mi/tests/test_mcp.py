import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from unutsam import mcp_sunucu


class McpSunucuTest(unittest.TestCase):
    def cagir(self, method, params=None, kimlik=1):
        return mcp_sunucu.istek_isle({"jsonrpc": "2.0", "id": kimlik, "method": method, "params": params or {}})

    def test_initialize_ping_ve_bildirim(self):
        init = self.cagir("initialize", {"protocolVersion": "2025-03-26"})
        self.assertEqual(init["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual(init["result"]["serverInfo"]["name"], "unutsam-mi-unutulsam-mi")
        self.assertEqual(self.cagir("ping")["result"], {})
        self.assertIsNone(mcp_sunucu.istek_isle({"jsonrpc": "2.0", "method": "notifications/initialized"}))

    def test_tools_list_tum_araclari_listeler(self):
        araclar = self.cagir("tools/list")["result"]["tools"]
        adlar = {a["name"] for a in araclar}
        self.assertEqual(adlar, {"denetle", "anlam_kilidi", "kart", "istem_hazirla", "akis_denetimi", "kurallar"})

    def test_denetle_ve_dosya_denetle(self):
        yanit = self.cagir("tools/call", {
            "name": "denetle",
            "arguments": {"metin": "Bu bir testtir — kontrol edelim.", "tur": "genel"},
        })["result"]
        self.assertFalse(yanit["isError"])
        metin = yanit["content"][0]["text"]
        self.assertIn("B001", metin)

        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "ornek.md"
            yol.write_text("Herşey hazırlandı.", encoding="utf-8")
            yanit2 = self.cagir("tools/call", {
                "name": "denetle",
                "arguments": {"dosya_yolu": str(yol)},
            })["result"]
            self.assertFalse(yanit2["isError"])
            self.assertIn("Y001", yanit2["content"][0]["text"])

    def test_anlam_kilidi_ve_kart(self):
        yanit = self.cagir("tools/call", {
            "name": "anlam_kilidi",
            "arguments": {"kaynak": "Toplantı saat 14.00'te.", "sonuc": "Toplantı saat 15.00'te."},
        })["result"]
        self.assertFalse(yanit["isError"])
        self.assertIn('"guclu_fark_sayisi": 2', yanit["content"][0]["text"])

        kart = self.cagir("tools/call", {"name": "kart", "arguments": {"tur": "haber"}})["result"]
        self.assertIn("Cümle sonlarını çeşitlendir", kart["content"][0]["text"])
        self.assertIn("Haber dili", kart["content"][0]["text"])

    def test_istem_hazirla_ve_akis_adimlari(self):
        ist = self.cagir("tools/call", {
            "name": "istem_hazirla",
            "arguments": {"metin": "Bu bir deneme metnidir.", "tur": "haber", "kip": "v11"},
        })["result"]
        self.assertFalse(ist["isError"])
        self.assertIn("Örnek 1:", ist["content"][0]["text"])

        okur = self.cagir("tools/call", {
            "name": "akis_denetimi",
            "arguments": {"adim": "okur", "duzeltilmis": "Metin burada."},
        })["result"]
        self.assertIn("insan_olasilik", okur["content"][0]["text"])

        coz = self.cagir("tools/call", {
            "name": "akis_denetimi",
            "arguments": {
                "adim": "okur_coz",
                "yanit_json": '{"insan_olasilik": 82, "dogal": 4, "yapay": ["Örnek"], "gerekce": "İyi"}',
            },
        })["result"]
        self.assertIn('"insan_olasilik": 82', coz["content"][0]["text"])

        bilgi_coz = self.cagir("tools/call", {
            "name": "akis_denetimi",
            "arguments": {
                "adim": "bilgi_coz",
                "yanit_json": '{"eksik": [], "degisen": [], "eklenen": []}',
                "tam": True,
            },
        })["result"]
        self.assertIn('"hata": ""', bilgi_coz["content"][0]["text"])

    def test_kurallar_ve_hata_durumu(self):
        ks = self.cagir("tools/call", {"name": "kurallar", "arguments": {"sinif": "tdk"}})["result"]
        self.assertFalse(ks["isError"])
        self.assertIn("Y001", ks["content"][0]["text"])

        hata = self.cagir("tools/call", {"name": "denetle", "arguments": {"metin": "a", "tur": "yoktur"}})["result"]
        self.assertTrue(hata["isError"])

    def test_oto_tur_tahmini_ve_ornek_olmadan_istem(self):
        eposta = "Merhaba Ayşe Hanım,\nToplantıyı yarın saat 14.00'te yapalım.\nSaygılarımla,\nAli"
        yanit = self.cagir("tools/call", {"name": "denetle", "arguments": {"metin": eposta}})["result"]
        self.assertFalse(yanit["isError"])
        self.assertIn("tür eposta", yanit["content"][0]["text"])

        eposta2 = "Merhaba, yarınki toplantıyı saat 14.00 yerine 15.30'a alabilir miyiz? Teşekkürler."
        yanit_ep2 = self.cagir("tools/call", {"name": "denetle", "arguments": {"metin": eposta2}})["result"]
        self.assertIn("tür eposta", yanit_ep2["content"][0]["text"])

        hukuk = "MADDE 1 – (1) Bu yönetmelik usulleri belirler."
        yanit2 = self.cagir("tools/call", {"name": "denetle", "arguments": {"metin": hukuk, "tur": "oto"}})["result"]
        self.assertIn("tür hukuk", yanit2["content"][0]["text"])

        kurumsal = "Değerli İş Ortaklarımız,\nYeni modülü sizlerle paylaşmaktan memnuniyet duyuyoruz. Detaylı bilgi almak için temsilcinizle iletişime geçebilirsiniz."
        with patch("unutsam.akis.gundelik_havuz", return_value=None):
            ist = self.cagir("tools/call", {"name": "istem_hazirla", "arguments": {"metin": kurumsal, "tur": "oto"}})["result"]
        self.assertIn("[Tür: kurumsal]", ist["content"][0]["text"])
        self.assertIn("paylaşmaktan memnuniyet duyuyoruz", ist["content"][0]["text"])

    def test_stdio_dongusu_ve_content_length(self):
        satir = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "ping"}) + "\n"
        govde = json.dumps({"jsonrpc": "2.0", "id": 8, "method": "ping"})
        cerceve = f"Content-Length: {len(govde)}\r\n\r\n{govde}"
        girdi = io.StringIO(satir + cerceve)
        cikti = io.StringIO()
        with patch("sys.stdin", girdi), patch("sys.stdout", cikti):
            self.assertEqual(mcp_sunucu.main(), 0)
        yanitlar = [json.loads(x) for x in cikti.getvalue().strip().splitlines()]
        self.assertEqual([y["id"] for y in yanitlar], [7, 8])


if __name__ == "__main__":
    unittest.main()
