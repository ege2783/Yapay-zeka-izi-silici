"""Komut satırı: python3 -m unutsam denetle|duzelt|anlam|istem|havuz|kart|kurallar|mcp."""
import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path
from subprocess import TimeoutExpired

from . import SURUM, akis, havuz, model
from .denetci import denetle, kurallar, yazdir
from .kural import TURLER


def _utf8_akisi():
    for s in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            try:
                s.reconfigure(encoding="utf-8")
            except Exception:
                pass


def _oku(yol):
    return sys.stdin.read() if yol == "-" else Path(yol).read_text(encoding="utf-8")


def _havuz_uyar(tur):
    if tur in akis.GUNDELIK and akis.gundelik_havuz() is None:
        print("Gündelik örnekleri indirmek için `python3 -m unutsam havuz` komutunu çalıştırın.", file=sys.stderr)


def main(argv=None):
    _utf8_akisi()
    p = argparse.ArgumentParser(prog="unutsam", description="Unutsam mı unutulsam mı: Türkçe metinde yapay zekâ izi denetçisi.")
    p.add_argument("--surum", action="version", version=SURUM)
    alt = p.add_subparsers(dest="komut", required=True)
    d = alt.add_parser("denetle", help="metni denetle")
    d.add_argument("metin", help="dosya yolu ya da - (standart girdi)")
    d.add_argument("--tur", default="genel", choices=sorted(TURLER))
    d.add_argument("--json", action="store_true")
    d.add_argument("--en-cok", type=int, default=None, help="her sınıfta en çok bu kadar bulgu")
    d.add_argument("--yalniz", default="", help="düzeyler, virgülle: guclu,orta")
    d.add_argument("--kapat", default="", help="kapatılacak kural kimlikleri, virgülle")
    d.add_argument("--yol", default="karma", choices=["dar", "zeyrek", "karma"])
    dz = alt.add_parser("duzelt", help="Antigravity (veya Claude) ile metni düzelt ve bilgiyi denetle")
    dz.add_argument("metin", help="dosya yolu ya da - (standart girdi)")
    dz.add_argument("--tur", required=True, choices=sorted(TURLER))
    dz.add_argument("--anlam", default=akis.ANLAM_VARSAYILAN, choices=akis.ANLAM_KIPLERI)
    dz.add_argument("--motor", default="oto", choices=model.MOTORLAR, help="model motoru: oto, agy, sdk, claude")
    dz.add_argument("--yazar-model", default=None, help="yazar adımı için model adı")
    dz.add_argument("--okur-model", default=None, help="kör okur adımı için model adı")
    dz.add_argument("--denetci-model", default=None, help="bilgi denetimi adımı için model adı")
    dz.add_argument("--json", action="store_true")
    h = alt.add_parser("havuz", help="Vikipedi arşivlerini indir ve gündelik örnek havuzlarını kur")
    h.add_argument("--kok", type=Path, metavar="DIR", help="ham arşivlerin ve havuzların kayıt klasörü")
    an = alt.add_parser("anlam", help="kaynak ile düzeltilmiş metni anlam kilidiyle karşılaştır")
    an.add_argument("kaynak")
    an.add_argument("sonuc")
    an.add_argument("--json", action="store_true")
    alt.add_parser("kart", help="kısa yazım kartını yazdır")
    i = alt.add_parser("istem", help="metin için ölçülen düzeltme istemini yazdır (bulgular, kart, tür notu)")
    i.add_argument("metin", help="dosya yolu ya da - (standart girdi)")
    i.add_argument("--tur", default="genel", choices=sorted(TURLER))
    i.add_argument("--v11", action="store_true", help="v1.1 akışının insan örnekli ilk istemini yazdır")
    k = alt.add_parser("kurallar", help="kuralları listele")
    k.add_argument("--json", action="store_true")
    alt.add_parser("mcp", help="stdio MCP sunucusunu başlat")
    a = p.parse_args(argv)
    if a.komut == "mcp":
        from .mcp_sunucu import main as mcp_main
        return mcp_main()
    if a.komut == "anlam":
        from .anlam import main as anlam_main
        return anlam_main([a.kaynak, a.sonuc] + (["--json"] if a.json else []))
    if a.komut == "kart":
        from .duzeltici import kart
        print(kart())
        return 0
    if a.komut == "havuz":
        try:
            kok = a.kok.expanduser() if a.kok else havuz.varsayilan_kok()
            havuz.indir(kok)
            sayilar = havuz.kur(havuz.bol(kok / "ham"), kok / "havuz")
        except (OSError, RuntimeError, ValueError) as e:
            print(f"unutsam: {e}", file=sys.stderr)
            return 1
        print(", ".join(f"{tur} {sayi}" for tur, sayi in sorted(sayilar.items())))
        print("Metinler CC BY-SA 4.0 lisanslıdır. Yazarlar sayfa geçmişlerinde yer alır. "
              "Arşiv dosyaları bu bilgisayarda kalır. "
              "`duzelt` komutu, seçtiği birkaç kısa örneği modele gönderdiği isteme ekler. "
              "Dosyaları Git deposuna eklemeyin ve paylaşmayın.")
        return 0
    if a.komut == "istem":
        from .duzeltici import istem
        metin = _oku(a.metin)
        if a.v11:
            _havuz_uyar(a.tur)
            sys.stdout.write(akis.ilk_istem(metin, a.tur, akis.ornekler(metin, a.tur)))
        else:
            print(istem(metin, a.tur, denetle(metin, a.tur)))
        return 0
    if a.komut == "duzelt":
        _havuz_uyar(a.tur)
        try:
            yazar = model.sec(a.motor, "yazar", a.yazar_model)
            okur = model.sec(a.motor, "okur", a.okur_model)
            bilgi_denetci = model.sec(a.motor, "denetci", a.denetci_model)
            sonuc = akis.duzelt(_oku(a.metin), a.tur, yazar, okur, bilgi_denetci, anlam=a.anlam)
        except (OSError, TimeoutExpired, akis.AkisHatasi, model.ModelHatasi) as e:
            print(f"unutsam: {e}", file=sys.stderr)
            return 1
        print(json.dumps(asdict(sonuc), ensure_ascii=False, indent=1) if a.json else sonuc.metin)
        return 0
    if a.komut == "kurallar":
        ks = kurallar()
        if a.json:
            print(json.dumps([{x: getattr(r, x) for x in ("kimlik", "ad", "grup", "sinif", "duzey", "agirlik",
                                                          "turler", "haric_turler", "kaynak")} for r in ks],
                             ensure_ascii=False, indent=1))
        else:
            for r in ks:
                print(f"{r.kimlik}\t{r.sinif}\t{r.duzey}\t{r.ad}")
        return 0
    rapor = denetle(_oku(a.metin), a.tur, yol=a.yol, kapali=set(filter(None, a.kapat.split(","))))
    yalniz = set(filter(None, a.yalniz.split(","))) or None
    if a.json:
        print(json.dumps(rapor.sozluk(), ensure_ascii=False, indent=1))
    else:
        print(yazdir(rapor, a.en_cok, yalniz))
    return 0


if __name__ == "__main__":
    sys.exit(main())
