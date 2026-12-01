"""Unutsam mı unutulsam mı MCP sunucusu (yalnız standart kitaplık, stdio JSON-RPC 2.0)."""
import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    _KOK = Path(__file__).resolve().parent.parent
    if str(_KOK) not in sys.path:
        sys.path.insert(0, str(_KOK))

from unutsam import SURUM, akis, anlam, bilgi, denetci, duzeltici  # noqa: E402
from unutsam.kural import DUZEYLER, SINIFLAR, TURLER  # noqa: E402

DESTEKLENEN_SURUMLER = ("2025-03-26", "2024-11-05")
TUR_SIRALI = sorted(TURLER)
TUR_SECENEK = ["oto", *TUR_SIRALI]


def _tur_coz(tur, metin):
    if not tur or tur == "oto":
        return denetci.tur_tahmin(metin)
    if tur not in TURLER:
        raise ValueError(f"Geçersiz tür: {tur}")
    return tur


def _utf8_akisi():
    for s in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8")
            except Exception:
                pass


def _metin_al(arg, metin_anahtar="metin", dosya_anahtar="dosya_yolu"):
    if arg.get(dosya_anahtar):
        yol = Path(str(arg[dosya_anahtar])).expanduser()
        if not yol.is_file():
            raise ValueError(f"Dosya bulunamadı: {yol}")
        return yol.read_text(encoding="utf-8")
    metin = arg.get(metin_anahtar)
    if isinstance(metin, str):
        return metin
    raise ValueError(f"`{metin_anahtar}` veya `{dosya_anahtar}` gerekli.")


def _arac_denetle(arg):
    metin = _metin_al(arg)
    tur = _tur_coz(arg.get("tur") or "oto", metin)
    yol = arg.get("yol") or "karma"
    en_cok = arg.get("en_cok")
    yalniz = set(arg.get("yalniz") or []) or None
    kapali = set(arg.get("kapat") or [])
    rapor = denetci.denetle(metin, tur, yol=yol, kapali=kapali)
    ozet = denetci.yazdir(rapor, en_cok=en_cok, yalniz=yalniz)
    return ozet + "\n\nJSON:\n" + json.dumps(rapor.sozluk(), ensure_ascii=False, indent=2)


def _arac_anlam_kilidi(arg):
    kaynak = _metin_al(arg, "kaynak", "kaynak_dosya")
    sonuc = _metin_al(arg, "sonuc", "sonuc_dosya")
    farklar = anlam.karsilastir(kaynak, sonuc)
    guclu = sum(1 for f in farklar if f.duzey == "guclu")
    satirlar = [
        f"- [{f.duzey}] {f.tur}: {f.kaynakta!r} -> {f.sonucta!r}. {f.ayrinti}"
        for f in farklar
    ]
    baslik = (
        f"Anlam kilidi: {len(farklar)} fark ({guclu} güçlü)."
        if farklar
        else "Anlam kilidi: fark bulunamadı."
    )
    veri = {
        "guclu_fark_sayisi": guclu,
        "toplam_fark": len(farklar),
        "farklar": [vars(f) for f in farklar],
    }
    govde = "\n".join([baslik, *satirlar])
    return govde + "\n\nJSON:\n" + json.dumps(veri, ensure_ascii=False, indent=2)


def _arac_kart(arg):
    tur = arg.get("tur")
    parcalar = [duzeltici.kart()]
    if tur:
        if tur not in TURLER:
            raise ValueError(f"Geçersiz tür: {tur}")
        notlar = [x for x in (duzeltici.TUR_NOTU.get(tur), duzeltici.BICIM_NOTU.get(tur)) if x]
        if notlar:
            parcalar.append(f"Tür notu ({tur}):\n" + "\n".join(notlar))
    return "\n\n".join(parcalar)


def _arac_istem_hazirla(arg):
    metin = _metin_al(arg)
    tur = _tur_coz(arg.get("tur") or "oto", metin)
    kip = arg.get("kip") or "v11"
    uyari = ""
    if kip == "v11":
        if tur in akis.GUNDELIK and akis.gundelik_havuz() is None:
            uyari = (
                "Not: Bu tür için gündelik insan örnekleri henüz indirilmemiş "
                "(`python3 -m unutsam havuz`). Örneksiz v1.1 istemi ve tür/denetçi notları eklendi.\n\n"
            )
        orn = akis.ornekler(metin, tur)
        istem_metni = akis.ilk_istem(metin, tur, orn)
        if not orn:
            rapor = denetci.denetle(metin, tur)
            ekler = []
            bl = duzeltici.bulgu_listesi(rapor)
            if bl:
                ekler.append("Denetçinin bulduğu yerler (bunları da düzelt):\n" + bl)
            if tur in duzeltici.TUR_NOTU:
                ekler.append(duzeltici.TUR_NOTU[tur])
            if ekler:
                istem_metni = istem_metni.replace("\n\nMetin:\n", "\n\n" + "\n\n".join(ekler) + "\n\nMetin:\n", 1)
        return uyari + f"[Tür: {tur}]\n\n" + istem_metni
    if kip == "v10":
        return f"[Tür: {tur}]\n\n" + duzeltici.istem(metin, tur, denetci.denetle(metin, tur))
    raise ValueError(f"Geçersiz kip: {kip} (v11 veya v10 olmalı)")


def _arac_akis_denetimi(arg):
    adim = arg.get("adim")
    tur = arg.get("tur") or "genel"
    if tur not in TURLER:
        raise ValueError(f"Geçersiz tür: {tur}")
    if adim in ("bilgi", "siki", "hedef"):
        kaynak = _metin_al(arg, "kaynak", "kaynak_dosya")
        duzeltilmis = _metin_al(arg, "duzeltilmis", "duzeltilmis_dosya")
        kip = False if adim == "bilgi" else adim
        return bilgi.ISTEMLER[kip](kaynak, duzeltilmis)
    if adim == "okur":
        duzeltilmis = _metin_al(arg, "duzeltilmis", "duzeltilmis_dosya")
        return akis.okur_istem(duzeltilmis)
    if adim == "yeniden":
        duzeltilmis = _metin_al(arg, "duzeltilmis", "duzeltilmis_dosya")
        yapay = arg.get("yapay") or []
        gerekce = arg.get("gerekce") or ""
        return akis.yeniden_istem(duzeltilmis, tur, yapay, gerekce)
    if adim == "bilgi_coz":
        rapor = bilgi.coz(str(arg.get("yanit_json") or ""), tam=bool(arg.get("tam")))
        return json.dumps(rapor.sozluk(), ensure_ascii=False, indent=2)
    if adim == "bilgi_onarim":
        kaynak = _metin_al(arg, "kaynak", "kaynak_dosya")
        duzeltilmis = _metin_al(arg, "duzeltilmis", "duzeltilmis_dosya")
        rapor = bilgi.coz(str(arg.get("yanit_json") or ""))
        return duzeltici.bilgi_istem(kaynak, duzeltilmis, rapor.satirlar(), tur)
    if adim == "okur_coz":
        return json.dumps(akis._okur_kaydi(str(arg.get("yanit_json") or "")), ensure_ascii=False, indent=2)
    raise ValueError(f"Geçersiz akış adımı: {adim}")


def _arac_kurallar(arg):
    tur = arg.get("tur")
    sinif = arg.get("sinif")
    duzey = arg.get("duzey")
    if tur and tur not in TURLER:
        raise ValueError(f"Geçersiz tür: {tur}")
    if sinif and sinif not in SINIFLAR:
        raise ValueError(f"Geçersiz sınıf: {sinif}")
    if duzey and duzey not in DUZEYLER:
        raise ValueError(f"Geçersiz düzey: {duzey}")
    cikti = []
    for k in denetci.kurallar():
        if tur and not k.gecerli(tur):
            continue
        if sinif and k.sinif != sinif:
            continue
        if duzey and k.duzey != duzey:
            continue
        cikti.append({
            "kimlik": k.kimlik,
            "ad": k.ad,
            "sinif": k.sinif,
            "duzey": k.duzey,
            "grup": k.grup,
            "aciklama": k.aciklama,
            "oneri": k.oneri,
        })
    return json.dumps(cikti, ensure_ascii=False, indent=2)


ARACLAR = [
    {
        "name": "denetle",
        "description": "Türkçe metni veya dosyayı Unutsam mı unutulsam mı denetçisiyle (103 kural) tarar; yapay zekâ izlerini, TDK yazım hatalarını ve 100 kelime başına puanı döndürür.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "metin": {"type": "string", "description": "Denetlenecek Türkçe metin."},
                "dosya_yolu": {"type": "string", "description": "`metin` yerine okunacak dosya yolu."},
                "tur": {"type": "string", "enum": TUR_SECENEK, "default": "oto"},
                "en_cok": {"type": "integer", "minimum": 1, "description": "Her sınıfta gösterilecek en fazla bulgu sayısı."},
                "yalniz": {"type": "array", "items": {"type": "string", "enum": ["guclu", "orta", "zayif"]}},
                "kapat": {"type": "array", "items": {"type": "string"}, "description": "Devre dışı bırakılacak kural kimlikleri."},
                "yol": {"type": "string", "enum": ["karma", "dar", "zeyrek"], "default": "karma"},
            },
        },
        "handler": _arac_denetle,
    },
    {
        "name": "anlam_kilidi",
        "description": "Kaynak metin ile düzeltilmiş metin arasındaki sayı, ad, olumsuzluk, artış/azalış yönü, ihtiyat sözü ve alıntı farklarını deterministik olarak bulur.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "kaynak": {"type": "string"},
                "kaynak_dosya": {"type": "string"},
                "sonuc": {"type": "string"},
                "sonuc_dosya": {"type": "string"},
            },
        },
        "handler": _arac_anlam_kilidi,
    },
    {
        "name": "kart",
        "description": "Türkçe yazarken uyulacak 10 maddelik Unutsam mı unutulsam mı yazım kartını ve seçilen türe ait üslup notlarını döndürür.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tur": {"type": "string", "enum": TUR_SIRALI},
            },
        },
        "handler": _arac_kart,
    },
    {
        "name": "istem_hazirla",
        "description": "Ölçülmüş v1.1 (insan üslup örnekli) veya v1.0 düzeltme istemini hazırlar.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "metin": {"type": "string"},
                "dosya_yolu": {"type": "string"},
                "tur": {"type": "string", "enum": TUR_SECENEK, "default": "oto"},
                "kip": {"type": "string", "enum": ["v11", "v10"], "default": "v11"},
            },
        },
        "handler": _arac_istem_hazirla,
    },
    {
        "name": "akis_denetimi",
        "description": "v1.1 çok adımlı düzeltme akışının bilgi, kör okur, yeniden yazım, sıkı ve hedefli anlam kilidi istemlerini üretir veya JSON yanıtlarını çözümler.",
        "inputSchema": {
            "type": "object",
            "required": ["adim"],
            "properties": {
                "adim": {
                    "type": "string",
                    "enum": ["bilgi", "okur", "yeniden", "siki", "hedef", "bilgi_coz", "bilgi_onarim", "okur_coz"],
                },
                "kaynak": {"type": "string"},
                "kaynak_dosya": {"type": "string"},
                "duzeltilmis": {"type": "string"},
                "duzeltilmis_dosya": {"type": "string"},
                "tur": {"type": "string", "enum": TUR_SECENEK, "default": "oto"},
                "yanit_json": {"type": "string"},
                "tam": {"type": "boolean"},
                "yapay": {"type": "array", "items": {"type": "string"}},
                "gerekce": {"type": "string"},
            },
        },
        "handler": _arac_akis_denetimi,
    },
    {
        "name": "kurallar",
        "description": "Unutsam mı unutulsam mı kurallarını tür, sınıf (yz/tdk/uslup) ve düzey (guclu/orta/zayif) süzgeçleriyle listeler.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "tur": {"type": "string", "enum": TUR_SIRALI},
                "sinif": {"type": "string", "enum": sorted(SINIFLAR)},
                "duzey": {"type": "string", "enum": sorted(DUZEYLER)},
            },
        },
        "handler": _arac_kurallar,
    },
]
ARAC_HARITASI = {a["name"]: a["handler"] for a in ARACLAR}


def istek_isle(istek):
    """Tek bir JSON-RPC 2.0 mesajını işler; bildirimlerde None döner."""
    if not isinstance(istek, dict):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Geçersiz istek"}}
    kimlik = istek.get("id")
    yontem = istek.get("method", "")
    params = istek.get("params") or {}

    if kimlik is None:
        return None  # bildirim (notifications/initialized vb.)

    if yontem == "initialize":
        istenen = params.get("protocolVersion")
        surum = istenen if istenen in DESTEKLENEN_SURUMLER else DESTEKLENEN_SURUMLER[0]
        return {
            "jsonrpc": "2.0",
            "id": kimlik,
            "result": {
                "protocolVersion": surum,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "unutsam-mi-unutulsam-mi", "version": SURUM},
            },
        }
    if yontem == "ping":
        return {"jsonrpc": "2.0", "id": kimlik, "result": {}}
    if yontem == "tools/list":
        arac_listesi = [
            {"name": a["name"], "description": a["description"], "inputSchema": a["inputSchema"]}
            for a in ARACLAR
        ]
        return {"jsonrpc": "2.0", "id": kimlik, "result": {"tools": arac_listesi}}
    if yontem == "tools/call":
        ad = params.get("name", "")
        handler = ARAC_HARITASI.get(ad)
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": kimlik,
                "error": {"code": -32602, "message": f"Bilinmeyen araç: {ad}"},
            }
        try:
            metin = handler(params.get("arguments") or {})
            sonuc = {"content": [{"type": "text", "text": metin}], "isError": False}
        except Exception as e:
            sonuc = {"content": [{"type": "text", "text": f"Hata: {e}"}], "isError": True}
        return {"jsonrpc": "2.0", "id": kimlik, "result": sonuc}

    return {"jsonrpc": "2.0", "id": kimlik, "error": {"code": -32601, "message": f"Yöntem desteklenmiyor: {yontem}"}}


def _mesaj_oku(akis_girdi):
    while True:
        satir = akis_girdi.readline()
        if not satir:
            return None
        temiz = satir.strip()
        if not temiz:
            continue
        if temiz.lower().startswith("content-length:"):
            uzunluk = int(temiz.split(":", 1)[1].strip())
            while True:
                baslik = akis_girdi.readline()
                if not baslik or not baslik.strip():
                    break
            govde = akis_girdi.read(uzunluk)
            return json.loads(govde)
        return json.loads(temiz)


def main():
    _utf8_akisi()
    while True:
        try:
            istek = _mesaj_oku(sys.stdin)
        except ValueError as e:
            yanit = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"JSON hatası: {e}"}}
            sys.stdout.write(json.dumps(yanit, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        if istek is None:
            break
        yanit = istek_isle(istek)
        if yanit is not None:
            sys.stdout.write(json.dumps(yanit, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
