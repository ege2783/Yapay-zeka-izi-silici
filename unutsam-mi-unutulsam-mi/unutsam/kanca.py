"""Antigravity ve Claude Code kancaları: yazarken koruma.

Antigravity yaşam döngüsü:
- `yazim_sonrasi` (PostToolUse): yazılan/düzenlenen Türkçe dosyayı sıraya alır ve `{}` döner.
- `davet_sonrasi` (PostInvocation): sıradaki dosyaları denetler; güçlü bulgu varsa en çok 3 tanesini
  `injectSteps` (`systemMessage`) ile ajana iletir. Aynı dosya için konuşma başına bir kez uyarır.
- `dur` (Stop): `PostInvocation` çalışmadıysa kalan dosyaları son kontrol olarak denetler.
- `yanit` (Stop, isteğe bağlı): son sohbet yanıtını (`transcript_full.jsonl` / `transcript.jsonl`)
  `ajan` türüyle denetler; `continuationActive` iken susar.

Geriye dönük uyumluluk için Claude Code `yazim` kipi de korunmuştur.
Kanca hiçbir durumda işi durdurmaz: hata, zaman aşımı ya da Türkçe olmayan metinde sessiz çıkar.
"""
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

UZANTI = {".md", ".markdown", ".txt", ".rst", ".html", ".tex"}
EN_COK = 3
TR_HARF = re.compile(r"[çğışöüÇĞİŞÖÜ]")
TR_SOZ = re.compile(r"\b(?:ve|bir|bu|için|ile|olarak|daha|gibi|değil|çok)\b", re.I)
DOSYA_ANAHTARLARI = ("Path", "TargetFile", "path", "file_path", "target_file")
STOP_VARSAYILAN = {"decision": "allow"}


def _utf8_akisi():
    for akis in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            try:
                akis.reconfigure(encoding="utf-8")
            except Exception:
                pass


def turkce_mi(metin):
    harf = sum(ch.isalpha() for ch in metin)
    if harf < 200:
        return False
    return len(TR_HARF.findall(metin)) / harf > 0.015 and len(TR_SOZ.findall(metin)) >= 5


def _durum_kok():
    return (
        os.environ.get("XDG_STATE_HOME")
        or os.environ.get("PLUGIN_DATA")
        or tempfile.gettempdir()
    )


def _durum_yolu(oturum):
    kok = Path(_durum_kok()) / "unutsam-mi-unutulsam-mi-kanca"
    kok.mkdir(parents=True, exist_ok=True)
    ad = hashlib.sha256((oturum or "yok").encode("utf-8")).hexdigest()[:16]
    return kok / f"{ad}.json"


def _durum(oturum):
    try:
        ham = json.loads(_durum_yolu(oturum).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {"warned": {}, "pending": []}
    if not isinstance(ham, dict):
        return {"warned": {}, "pending": []}
    if "warned" in ham or "pending" in ham:
        warned = ham.get("warned") if isinstance(ham.get("warned"), dict) else {}
        pending = ham.get("pending") if isinstance(ham.get("pending"), list) else []
        return {"warned": dict(warned), "pending": [str(x) for x in pending if x]}
    return {"warned": {str(k): int(v) for k, v in ham.items()}, "pending": []}


def _kaydet(oturum, d):
    try:
        _durum_yolu(oturum).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _oturum_id(girdi):
    return str(girdi.get("conversationId") or girdi.get("session_id") or "")


def _arac_argumanlari(girdi):
    arac = (girdi.get("toolCall") or {}).get("args") or girdi.get("tool_input") or {}
    if isinstance(arac, str):
        try:
            arac = json.loads(arac)
        except ValueError:
            return {}
    return arac if isinstance(arac, dict) else {}


def _dosya_yolu(girdi):
    if girdi.get("error"):
        return None
    arac = _arac_argumanlari(girdi)
    yol = next((arac.get(k) for k in DOSYA_ANAHTARLARI if arac.get(k)), None)
    if not yol:
        return None
    p = Path(str(yol))
    if not p.is_absolute() and girdi.get("cwd"):
        p = Path(str(girdi["cwd"])) / p
    if p.suffix.lower() not in UZANTI:
        return None
    if not p.is_file() or p.stat().st_size > 400_000:
        return None
    return p


def bulgu_metni(rapor, kaynak):
    guclu = [b for b in rapor.yz if b.duzey == "guclu"][:EN_COK]
    if not guclu:
        return ""
    satir = [f"Unutsam mı unutulsam mı denetimi ({kaynak}): Türkçe metinde {len(guclu)} güçlü yapay zekâ izi var."]
    for b in guclu:
        yer = f"{b.cumle + 1}. cümle" if b.cumle >= 0 else "metnin geneli"
        alinti = f" «{b.alinti}»" if b.alinti else ""
        satir.append(f"- {yer}:{alinti} {b.mesaj}. Öneri: {b.oneri}")
    satir.append("Bu yerleri bir kez düzelt. Bilgiyi, sayıları ve anlamı koru; yeni bilgi ekleme. "
                 "Düzeltmeden sonra bu denetim tekrar istenmez.")
    return "\n".join(satir)


def _dosya_bulgu_mesaji(p, durum):
    anahtar = str(p.resolve())
    if durum["warned"].get(anahtar, 0) >= 1:
        return ""
    try:
        metin = p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""
    if not turkce_mi(metin):
        return ""
    from .denetci import denetle
    rapor = denetle(metin, os.environ.get("UNUTSAM_TUR", "genel"))
    mesaj = bulgu_metni(rapor, p.name)
    if mesaj:
        durum["warned"][anahtar] = durum["warned"].get(anahtar, 0) + 1
    return mesaj


def _bekleyen_denetle(oturum):
    d = _durum(oturum)
    bekleyen = list(dict.fromkeys(d["pending"]))
    if not bekleyen:
        return ""
    d["pending"] = []
    mesajlar = []
    for yol in bekleyen:
        p = Path(yol)
        if not p.is_file() or p.stat().st_size > 400_000:
            continue
        mesaj = _dosya_bulgu_mesaji(p, d)
        if mesaj:
            mesajlar.append(mesaj)
    _kaydet(oturum, d)
    return "\n\n".join(mesajlar)


def yazim_sonrasi(girdi):
    """Antigravity PostToolUse: Türkçe metin dosyasını denetim sırasına alır."""
    p = _dosya_yolu(girdi)
    if p is None:
        return {}
    metin = p.read_text(encoding="utf-8", errors="ignore")
    if not turkce_mi(metin):
        return {}
    oturum = _oturum_id(girdi)
    d = _durum(oturum)
    anahtar = str(p.resolve())
    if d["warned"].get(anahtar, 0) >= 1:
        return {}
    if anahtar not in d["pending"]:
        d["pending"].append(anahtar)
        _kaydet(oturum, d)
    return {}


def davet_sonrasi(girdi):
    """Antigravity PostInvocation: bekleyen Türkçe dosyalar için sistem uyarısı enjekte eder."""
    mesaj = _bekleyen_denetle(_oturum_id(girdi))
    if not mesaj:
        return {}
    return {
        "injectSteps": [{"systemMessage": {"systemMessage": mesaj}}],
        "terminationBehavior": "",
    }


def _durabilir_mi(girdi):
    if girdi.get("continuationActive") or girdi.get("stop_hook_active"):
        return True
    sebep = girdi.get("terminationReason")
    return bool(sebep and sebep != "NO_TOOL_CALL")


def dur(girdi):
    """Antigravity Stop emniyet ağı: işlenmemiş bekleyen dosya kaldıysa durdurup uyarır."""
    if _durabilir_mi(girdi):
        return dict(STOP_VARSAYILAN)
    mesaj = _bekleyen_denetle(_oturum_id(girdi))
    if not mesaj:
        return dict(STOP_VARSAYILAN)
    return {"decision": "continue", "reason": mesaj}


def yazim(girdi):
    """Claude Code PostToolUse uyumluluğu: doğrudan block/reason döner."""
    p = _dosya_yolu(girdi)
    if p is None:
        return None
    oturum = _oturum_id(girdi)
    d = _durum(oturum)
    mesaj = _dosya_bulgu_mesaji(p, d)
    if not mesaj:
        return None
    _kaydet(oturum, d)
    return {"decision": "block", "reason": mesaj}


def _transcript_yolu(transcript):
    if not transcript:
        return None
    p = Path(transcript)
    tam = p.with_name("transcript_full.jsonl")
    if tam.is_file():
        return tam
    return p if p.is_file() else None


def son_yanit(transcript):
    """Konuşma kaydından (Antigravity veya Claude Code) son asistan metnini alır."""
    yol = _transcript_yolu(transcript)
    if yol is None:
        return None
    try:
        satirlar = yol.read_text(encoding="utf-8", errors="ignore").splitlines()
    except OSError:
        return None
    son = None
    for s in reversed(satirlar):
        try:
            d = json.loads(s)
        except ValueError:
            continue
        tip = d.get("type")
        if tip in ("USER_INPUT", "user"):
            break
        if tip == "PLANNER_RESPONSE":
            icerik = d.get("content")
            if isinstance(icerik, str) and icerik.strip():
                son = icerik + ("\n" + son if son else "")
            continue
        if tip == "assistant":
            icerik = (d.get("message") or {}).get("content") or []
            parca = [c.get("text", "") for c in icerik if isinstance(c, dict) and c.get("type") == "text"]
            if parca:
                son = "\n".join(parca) + ("\n" + son if son else "")
    return son


def yanit(girdi):
    """Stop kancası: asistanın son Türkçe sohbet yanıtını ajan türüyle denetler."""
    antigravity_kipi = ("continuationActive" in girdi or "terminationReason" in girdi
                        or "transcriptPath" in girdi or "conversationId" in girdi)
    if _durabilir_mi(girdi):
        return dict(STOP_VARSAYILAN) if antigravity_kipi else None
    metin = son_yanit(girdi.get("transcriptPath") or girdi.get("transcript_path") or "")
    if not metin or not turkce_mi(metin) or len(metin.split()) < 60:
        return dict(STOP_VARSAYILAN) if antigravity_kipi else None
    from .denetci import denetle
    mesaj = bulgu_metni(denetle(metin, "ajan"), "son yanıt")
    if not mesaj:
        return dict(STOP_VARSAYILAN) if antigravity_kipi else None
    tam_mesaj = mesaj + " Yanıtını düzeltilmiş hâliyle yeniden ver."
    if antigravity_kipi:
        return {"decision": "continue", "reason": tam_mesaj}
    return {"decision": "block", "reason": tam_mesaj}


ISLEVLER = {
    "yazim_sonrasi": yazim_sonrasi,
    "davet_sonrasi": davet_sonrasi,
    "dur": dur,
    "yanit": yanit,
    "yazim": yazim,
}
HATA_CIKTI = {
    "yazim_sonrasi": {},
    "davet_sonrasi": {},
    "dur": STOP_VARSAYILAN,
    "yanit": STOP_VARSAYILAN,
}


def main(argv=None):
    _utf8_akisi()
    argv = sys.argv[1:] if argv is None else argv
    kip = argv[0] if argv else "yazim_sonrasi"
    islev = ISLEVLER.get(kip)
    if islev is None:
        return 0
    try:
        girdi = json.loads(sys.stdin.read() or "{}")
        cikti = islev(girdi)
    except Exception:
        cikti = HATA_CIKTI.get(kip)
    if cikti is not None:
        print(json.dumps(cikti, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
