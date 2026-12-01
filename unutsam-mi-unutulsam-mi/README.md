# Unutsam mı unutulsam mı (Antigravity Eklentisi)

Unutsam mı unutulsam mı, yapay zekâ ajanlarının yazdığı Türkçedeki yapay kalıpları, çeviri kokan ifadeleri ve TDK yazım hatalarını bulur; anlamı koruyarak doğal Türkçeye dönüştürür.

Bu depo; Antigravity 2.0, Antigravity IDE ve `agy` CLI için hazırlanmış yerel eklenti paketidir.

## İçindekiler

- **Denetçi (`unutsam/denetci.py`)**: 103 kural (`sozcuk`, `kalip`, `iletisim`, `ritim`, `bicim`, `yazim`, `veri`), 13 metin türü ve `tur="oto"` otomatik tür algılama. Ek paket gerekmeden çalışır (`zeyrek` kuruluysa ek çözümleme desteği verir).
- **v1.1 Düzeltme ve Anlam Hattı (`unutsam/akis.py`, `unutsam/bilgi.py`, `unutsam/anlam.py`)**: İnsan üslup örnekleriyle ilk yazım, bilgi denetimi, kör okur değerlendirmesi, yeniden yazım, sıkı ve hedefli anlam kilidi.
- **MCP Sunucusu (`mcp_config.json`, `unutsam/mcp_sunucu.py`)**: Saf Python standart kitaplığıyla yazılmış stdio MCP sunucusu (`unutsam-mi-unutulsam-mi_unutsam`): `denetle`, `anlam_kilidi`, `kart`, `istem_hazirla`, `akis_denetimi`, `kurallar`.
- **Eğik Çizgi Becerisi (`skills/unutsam-mi-unutulsam-mi/`)**: `disable-model-invocation: true` ile yalnızca `/unutsam-mi-unutulsam-mi` komutu çağrıldığında devreye girer. Windows, macOS ve Linux için `scripts/unutsam.py` başlatıcısını içerir.
- **Alt Ajanlar (`agents/`)**: Tarafsız kör okur (`unutsam-mi-unutulsam-mi-okur.md`) ve metin editörü (`unutsam-mi-unutulsam-mi-editor.md`).
- **İsteğe Bağlı Kancalar (`hooks.json`, `unutsam/kanca.py`)**: `PostToolUse`, `PostInvocation` ve `Stop` yaşam döngüsü kancaları. Varsayılan olarak kapalıdır.

## Gereksinimler

- Python 3.11 veya üstü (yalnız standart kitaplık kullanır).
- Antigravity 2.0, Antigravity IDE veya `agy` CLI.

## Kurulum

### Seçenek 1: Antigravity CLI (`agy`) ile

Tüm çalışma alanlarında kullanmak için:

```sh
agy plugin install https://github.com/ege2783/unutsam-mi-unutulsam-mi --scope global
```

Yalnız tek bir proje için (proje kökünde):

```sh
agy plugin install https://github.com/ege2783/unutsam-mi-unutulsam-mi --scope workspace
```

### Seçenek 2: Manuel kurulum (Git ile)

**Windows (PowerShell):**

```powershell
git clone https://github.com/ege2783/unutsam-mi-unutulsam-mi.git "$env:USERPROFILE\.gemini\config\plugins\unutsam-mi-unutulsam-mi"
```

**macOS / Linux:**

```sh
git clone https://github.com/ege2783/unutsam-mi-unutulsam-mi.git ~/.gemini/config/plugins/unutsam-mi-unutulsam-mi
```

Yalnızca tek bir projede kullanmak isterseniz depoyu o projenin `.agents/plugins/unutsam-mi-unutulsam-mi` klasörüne klonlayabilirsiniz. Kurulumdan sonra eklenti otomatik yüklenir; Antigravity içindeki **Customizations / Plugins** sayfasından durumunu görebilirsiniz.

### Gündelik insan örneklerini indirme (isteğe bağlı)

`eposta`, `ajan`, `sosyal` ve `blog` türlerinde düzeltici, Türkçe Vikipedi tartışma arşivlerinden (2005–2021, CC BY-SA 4.0) alınan gerçek insan örneklerine bakar. Örnekleri bir kez bilgisayarınıza indirmek için eklenti klasöründe şunu çalıştırın (yaklaşık 2 dakika sürer):

```sh
python -m unutsam havuz
```

Örnekler `~/.cache/unutsam-mi-unutulsam-mi` klasörüne kaydedilir. Farklı bir konum için `UMU_GUNDELIK_HAVUZ` ortam değişkenini ayarlayabilirsiniz. İndirilen dosyaları Git deposuna eklemeyin.

## Antigravity içinde kullanım

Eklenti varsayılan olarak normal sohbetlerinize ve dosya yazımlarınıza karışmaz. Yalnızca `/` komutuyla çalışır:

### Denetim (yapay zekâ izi ve TDK kontrolü)

```text
/unutsam-mi-unutulsam-mi bu metni denetle: <metin>
```

Hem 103 kurallı denetçiyi çalıştırır hem de `unutsam-mi-unutulsam-mi-okur` alt ajanıyla kör okuma yaparak insan yazısı olasılığını (`0–100`) ve doğallık puanını (`1–5`) bildirir.

### Düzeltme ve doğallaştırma

```text
/unutsam-mi-unutulsam-mi bunu eposta türünde düzelt: <metin>
```

Dosya üzerinde çalıştırmak için:

```text
/unutsam-mi-unutulsam-mi rapor.md dosyasını denetle ve düzelt
```

Tür belirtilmezse metne bakılarak uygun tür (`oto`) otomatik seçilir. Düzeltmeden sonra anlam kilidi (`anlam_kilidi`) ile sayılar, adlar, tarihler, olumsuzluklar ve yön ifadeleri doğrulanır.

### Yazım kartını görüntüleme

```text
/unutsam-mi-unutulsam-mi kart
```

### İsteğe bağlı: Otomatik yazım kancasını açma

Türkçe `.md`, `.txt`, `.rst`, `.html` veya `.tex` dosyaları yazılırken otomatik denetim uyarısı almak isterseniz `hooks.json` dosyasındaki `unutsam-mi-unutulsam-mi-yazim` altında `"enabled": true` yapın.

## Komut satırından kullanım

Eklenti klasöründen `python -m unutsam` ile veya herhangi bir klasörden `skills/unutsam-mi-unutulsam-mi/scripts/unutsam.py` üzerinden çalıştırabilirsiniz:

```sh
python -m unutsam denetle METIN.md --tur genel
python -m unutsam anlam KAYNAK.md DUZELTILMIS.md
python -m unutsam istem METIN.md --tur eposta --v11
python -m unutsam duzelt METIN.md --tur blog --motor oto > DUZELTILMIS.md
python -m unutsam kurallar
```

`--tur` için desteklenen değerler: `genel`, `ajan`, `rapor`, `blog`, `kurumsal`, `teknik`, `haber`, `ansiklopedik`, `akademik`, `hukuk`, `anlati`, `sosyal`, `eposta`.

`duzelt` alt komutu dış model motoru (`--motor oto|agy|sdk|claude`) kullanır. Ortamda `agy` CLI veya `google-antigravity` Python SDK yoksa düzeltmeyi doğrudan Antigravity sohbetinde `/unutsam-mi-unutulsam-mi` ile çalıştırabilirsiniz.

## Testler

```sh
python -m unittest discover -s tests -t . -q
```

Testler ağ ve harici model çağrısı olmadan çalışır.

## Lisans ve atıflar

Kod MIT lisanslıdır ([LICENSE](LICENSE)). Taban proje, üçüncü taraf kural kaynakları ve örnek metin lisansları [UCUNCU-TARAF.md](UCUNCU-TARAF.md) ile [unutsam/ornekler/KAYNAK.md](unutsam/ornekler/KAYNAK.md) dosyalarında listelenir.
