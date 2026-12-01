import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from unutsam import kanca

YZ = (
    "Bu yöntem verimliliği artırmaktadır. Ayrıca maliyetleri düşürmektedir. Kullanıcılar da memnun kalmaktadır. "
    "Şirket bu çalışmayla önemli bir adım atmaktadır ve sektörde öncü bir konuma gelmektedir. Ekip de yeni "
    "projeler geliştirmektedir. Yönetim bu süreci yakından izlemektedir — çalışanlara da destek vermektedir."
)
TEMIZ = (
    "Sabah erkenden yola çıktık ve öğlene doğru köye vardık. Muhtar bizi meydanda karşıladı, çay içtik. "
    "Okulun çatısı geçen kış akmış ama köy halkı imeceyle onarmış. Çocuklar bahçede top oynuyordu. "
    "Öğleden sonra dere kenarındaki eski değirmene yürüdük, taş duvarları hâlâ sağlam duruyordu."
)


class KancaTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.eski_state = os.environ.get("XDG_STATE_HOME")
        os.environ["XDG_STATE_HOME"] = self.d.name

    def tearDown(self):
        if self.eski_state is None:
            os.environ.pop("XDG_STATE_HOME", None)
        else:
            os.environ["XDG_STATE_HOME"] = self.eski_state
        self.d.cleanup()

    def calistir(self, kip, girdi):
        import sys
        eski = sys.stdin
        sys.stdin = io.StringIO(json.dumps(girdi))
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                kanca.main([kip])
        finally:
            sys.stdin = eski
        return out.getvalue().strip()

    def test_antigravity_post_tool_use_ve_post_invocation_bir_kez_uyarir(self):
        p = Path(self.d.name) / "yazi.md"
        p.write_text(YZ, encoding="utf-8")
        tool_girdi = {
            "conversationId": "conv-1",
            "cwd": self.d.name,
            "toolCall": {"id": "t1", "name": "write_file", "args": {"Path": "yazi.md"}},
        }
        # PostToolUse Antigravity'de her zaman {} döner ve dosyayı sıraya alır.
        self.assertEqual(json.loads(self.calistir("yazim_sonrasi", tool_girdi)), {})

        # PostInvocation enjekte edilecek sistem uyarısını üretir.
        inv = json.loads(self.calistir("davet_sonrasi", {"conversationId": "conv-1"}))
        mesaj = inv["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("uzun tire", mesaj)

        # Aynı dosya ikinci kez düzenlenirse artık sessiz kalır.
        self.assertEqual(json.loads(self.calistir("yazim_sonrasi", tool_girdi)), {})
        self.assertEqual(json.loads(self.calistir("davet_sonrasi", {"conversationId": "conv-1"})), {})
        self.assertEqual(json.loads(self.calistir("dur", {"conversationId": "conv-1", "terminationReason": "NO_TOOL_CALL"})),
                         {"decision": "allow"})

    def test_antigravity_stop_emniyet_agi(self):
        p = Path(self.d.name) / "not.md"
        p.write_text(YZ, encoding="utf-8")
        self.calistir("yazim_sonrasi", {
            "conversationId": "conv-2",
            "toolCall": {"name": "replace_file_content", "args": {"TargetFile": str(p)}},
        })
        # PostInvocation çalışmadıysa Stop emniyet ağı uyarır.
        sonuc = json.loads(self.calistir("dur", {
            "conversationId": "conv-2",
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }))
        self.assertEqual(sonuc["decision"], "continue")
        self.assertIn("uzun tire", sonuc["reason"])

        # continuationActive iken döngüye girmez.
        self.calistir("yazim_sonrasi", {
            "conversationId": "conv-3",
            "toolCall": {"name": "write_file", "args": {"Path": str(p)}},
        })
        self.assertEqual(
            json.loads(self.calistir("dur", {"conversationId": "conv-3", "continuationActive": True})),
            {"decision": "allow"},
        )

    def test_antigravity_transcript_ve_transcript_full_okuma(self):
        kayit = Path(self.d.name) / "transcript.jsonl"
        tam = Path(self.d.name) / "transcript_full.jsonl"
        kayit.write_text(json.dumps({"type": "PLANNER_RESPONSE", "content": "kısa"}) + "\n", encoding="utf-8")
        uzun_yanit = (YZ + " ") * 4
        tam_satirlar = [
            {"type": "USER_INPUT", "content": "Bunu yaz"},
            {"type": "PLANNER_RESPONSE", "thinking": "Bu da düşünce — uzun tireli ama sayılmamalı."},
            {"type": "PLANNER_RESPONSE", "content": uzun_yanit},
        ]
        tam.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in tam_satirlar) + "\n", encoding="utf-8")
        sonuc = json.loads(self.calistir("yanit", {
            "conversationId": "conv-4",
            "transcriptPath": str(kayit),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }))
        self.assertEqual(sonuc["decision"], "continue")
        self.assertIn("uzun tire", sonuc["reason"])

        # continuationActive=True olduğunda izin verir.
        sonuc2 = json.loads(self.calistir("yanit", {
            "conversationId": "conv-4",
            "transcriptPath": str(kayit),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": True,
        }))
        self.assertEqual(sonuc2, {"decision": "allow"})

    def test_turkce_dosyada_bir_kez_uyarir_claude_uyumu(self):
        p = Path(self.d.name) / "yazi.md"
        p.write_text(YZ, encoding="utf-8")
        girdi = {"session_id": "s1", "tool_name": "Write", "tool_input": {"file_path": str(p)}}
        ilk = self.calistir("yazim", girdi)
        self.assertEqual(json.loads(ilk)["decision"], "block")
        self.assertIn("uzun tire", ilk)
        self.assertEqual(self.calistir("yazim", girdi), "")

    def test_kod_ve_ingilizce_dosyada_sessiz(self):
        p = Path(self.d.name) / "a.py"
        p.write_text(YZ, encoding="utf-8")
        self.assertEqual(json.loads(self.calistir("yazim_sonrasi", {"toolCall": {"args": {"Path": str(p)}}})), {})
        self.assertEqual(json.loads(self.calistir("davet_sonrasi", {})), {})
        q = Path(self.d.name) / "b.md"
        q.write_text("This is an English text. " * 40, encoding="utf-8")
        self.assertEqual(json.loads(self.calistir("yazim_sonrasi", {"toolCall": {"args": {"Path": str(q)}}})), {})
        self.assertEqual(json.loads(self.calistir("davet_sonrasi", {})), {})

    def test_bozuk_girdide_sessiz(self):
        import sys
        eski = sys.stdin
        for kip, beklenen in (("yazim_sonrasi", {}), ("davet_sonrasi", {}), ("dur", {"decision": "allow"})):
            sys.stdin = io.StringIO("{bozuk")
            out = io.StringIO()
            try:
                with redirect_stdout(out):
                    self.assertEqual(kanca.main([kip]), 0)
            finally:
                sys.stdin = eski
            self.assertEqual(json.loads(out.getvalue()), beklenen)

    def test_temiz_yanit_izin_verir(self):
        kayit = Path(self.d.name) / "transcript.jsonl"
        satirlar = [
            {"type": "USER_INPUT", "content": "Köyü anlat."},
            {"type": "PLANNER_RESPONSE", "content": TEMIZ * 2},
        ]
        kayit.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in satirlar) + "\n", encoding="utf-8")
        sonuc = json.loads(self.calistir("yanit", {
            "transcriptPath": str(kayit),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }))
        self.assertEqual(sonuc, {"decision": "allow"})

    def test_stop_kancasi_dongu_yapmaz(self):
        self.assertEqual(self.calistir("yanit", {"stop_hook_active": True, "transcript_path": "/yok"}), "")


if __name__ == "__main__":
    unittest.main()
