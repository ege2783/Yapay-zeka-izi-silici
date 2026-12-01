"""Antigravity CLI (`agy`), Antigravity Python SDK ve Claude CLI için model çağrıları."""
import asyncio
import importlib.util
import json
import os
import shutil
import subprocess
from tempfile import TemporaryDirectory

OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
MOTORLAR = ("oto", "agy", "sdk", "claude")


class ModelHatasi(RuntimeError):
    """Model çağrısı tamamlanamadı."""


def agy_komut(model_adi=None):
    cmd = ["agy", "-p", "--output-format", "json"]
    if model_adi:
        cmd.extend(["--model", model_adi])
    return cmd


def agy_sonuc(stdout):
    try:
        kayit = json.loads(stdout)
    except ValueError as e:
        raise ModelHatasi("agy çıktısı JSON değil") from e
    if not isinstance(kayit, dict):
        raise ModelHatasi("agy çıktısı JSON nesnesi değil")
    if "status" in kayit:
        if str(kayit.get("status", "")).upper() != "SUCCESS":
            hata = kayit.get("error") or kayit.get("message") or kayit.get("status")
            raise ModelHatasi(f"agy sonucu başarısız: {str(hata)[:200]}")
        metin = kayit.get("response")
        if not isinstance(metin, str):
            raise ModelHatasi("agy yanıtı metin değil")
        return metin.strip()
    if kayit.get("type") == "result":
        return claude_sonuc(stdout)
    raise ModelHatasi("agy çıktısında tanınan yanıt alanı yok")


def agy(model_adi=None):
    """Antigravity CLI (`agy`) üzerinden temiz klasörde istem çalıştırır."""
    def cagir(istem):
        with TemporaryDirectory() as bos:
            r = subprocess.run(
                agy_komut(model_adi),
                input=istem,
                cwd=bos,
                env=dict(os.environ),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=900,
            )
        if r.returncode != 0:
            raise ModelHatasi(f"agy çıkış kodu {r.returncode}: {(r.stderr or r.stdout)[-500:]}")
        return agy_sonuc(r.stdout)
    return cagir


def sdk(model_adi=None):
    """`google-antigravity` Python SDK üzerinden salt-okunur ajanla istem çalıştırır."""
    try:
        from google.antigravity import Agent, LocalAgentConfig
    except ImportError as e:
        raise ModelHatasi("google-antigravity Python SDK kurulu değil (`pip install google-antigravity`).") from e

    async def _calistir(istem):
        ayar = {"system_instructions": "Sadece verilen talimatı uygula; araç çağırma veya ek açıklama yazma."}
        if model_adi:
            ayar["model"] = model_adi
        config = LocalAgentConfig(**ayar)
        parcalar = []
        async with Agent(config) as agent:
            yanit = await agent.chat(istem)
            async for parca in yanit:
                parcalar.append(parca)
        return "".join(parcalar).strip()

    def cagir(istem):
        try:
            return asyncio.run(_calistir(istem))
        except Exception as e:
            if isinstance(e, ModelHatasi):
                raise
            raise ModelHatasi(f"Antigravity SDK çağrısı başarısız: {e}") from e
    return cagir


def claude_komut(model):
    return ["claude", "-p", "--output-format", "json", "--setting-sources", "", "--tools", "",
            "--strict-mcp-config", "--no-session-persistence", "--model", model]


def claude_ortam():
    ortam = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
    ortam.update(CLAUDE_CODE_DISABLE_CLAUDE_MDS="1", CLAUDE_CODE_DISABLE_AUTO_MEMORY="1")
    return ortam


def claude_sonuc(stdout):
    try:
        kayit = json.loads(stdout)
    except ValueError as e:
        raise ModelHatasi("claude çıktısı JSON değil") from e
    if not isinstance(kayit, dict):
        raise ModelHatasi("claude çıktısı JSON nesnesi değil")
    if kayit.get("type") != "result" or kayit.get("subtype") != "success" or kayit.get("is_error") is not False:
        raise ModelHatasi(f"claude sonucu başarısız: {kayit.get('subtype')} {str(kayit.get('result'))[:200]}")
    if kayit.get("stop_reason") != "end_turn":
        raise ModelHatasi(f"claude yarım kaldı: {kayit.get('stop_reason')}")
    metin = kayit.get("result") or ""
    if not isinstance(metin, str):
        raise ModelHatasi("claude sonucu metin değil")
    return metin.strip()


def claude(model):
    """İstemi standart girdiden alan Claude CLI model çağrısı döndürür."""
    def cagir(istem):
        with TemporaryDirectory() as bos:
            r = subprocess.run(
                claude_komut(model),
                input=istem,
                cwd=bos,
                env=claude_ortam(),
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=900,
            )
        if r.returncode != 0:
            raise ModelHatasi(f"claude çıkış kodu {r.returncode}: {(r.stderr or r.stdout)[-500:]}")
        return claude_sonuc(r.stdout)
    return cagir


def _rol_modeli(rol, acik_model=None):
    if acik_model:
        return acik_model
    ortam_anahtari = f"UMU_{rol.upper()}_MODEL"
    return os.environ.get(ortam_anahtari) or os.environ.get("UMU_MODEL") or None


def _sdk_var():
    try:
        return (
            importlib.util.find_spec("google") is not None
            and importlib.util.find_spec("google.antigravity") is not None
        )
    except (ModuleNotFoundError, ValueError):
        return False


def sec(motor="oto", rol="yazar", model_adi=None):
    """Motor ve rol seçimine göre (istem -> metin) çağrılabilir nesnesi döndürür."""
    secilen = (motor or os.environ.get("UMU_MOTOR") or "oto").lower()
    if secilen == "oto" and os.environ.get("UMU_MOTOR"):
        secilen = os.environ["UMU_MOTOR"].lower()
    if secilen not in MOTORLAR:
        raise ValueError(f"geçersiz motor: {secilen}")
    hedef_model = _rol_modeli(rol, model_adi)

    if secilen == "agy":
        return agy(hedef_model)
    if secilen == "sdk":
        return sdk(hedef_model)
    if secilen == "claude":
        return claude(hedef_model or (OPUS if rol == "yazar" else SONNET))

    if shutil.which("agy"):
        return agy(hedef_model)
    if _sdk_var():
        return sdk(hedef_model)
    if shutil.which("claude"):
        return claude(hedef_model or (OPUS if rol == "yazar" else SONNET))
    raise ModelHatasi(
        "Çalıştırılabilir model arka ucu bulunamadı (`agy`, `google-antigravity` SDK veya `claude`). "
        "Antigravity oturumu içinde doğrudan düzeltme için `unutsam-mi-unutulsam-mi` becerisini veya MCP araçlarını "
        "kullanın; komut satırından çalıştırmak için `agy` CLI ya da `pip install google-antigravity` kurun."
    )
