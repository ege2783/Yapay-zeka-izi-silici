---
name: unutsam-mi-unutulsam-mi
description: Türkçe metin yazarken ya da yazılmış bir Türkçe metni düzeltirken kullan. Yapay zekâ izlerini (tekdüze -mektedir sonları, şişirme sözler, çeviri kalıpları, şablon kapanış, uzun tire) denetçiyle bulur ve anlamı koruyarak düzeltir.
disable-model-invocation: true
---

# Unutsam mı unutulsam mı

Türkçe bir metin yazacaksan aşağıdaki kartı uygula. Bitmiş bir metni düzelteceksen "Çalışma kipleri" bölümünü izle.

Türkçe yazarken (Unutsam mı unutulsam mı kartı)
1. Cümle sonlarını çeşitlendir. Art arda `-mektedir`, `-dır`, `-mıştır` dizme. Türün doğal zamanını kullan: haberde `-dı`, anlatıda `-dı` ya da `-mış`, konuşur gibi yazarken `-iyor`.
2. Cümle uzunluğunu değiştir. Uzun bir cümleden sonra kısa bir cümle gelebilir. Her paragrafı aynı kalıpla kurma.
3. Cümleleri "Ayrıca", "Bunun yanı sıra", "Öte yandan", "Sonuç olarak" ile açmayı alışkanlık yapma.
4. Şişirme sözleri at: önemli bir rol oynamak, kritik, kapsamlı, dönüm noktası, yadsınamaz, âdeta, geniş bir yelpaze, belirgin biçimde. Değer yargısı yerine bilgiyi ver.
5. Çeviri kalıplarından kaçın: "-e sahip olmak", gereksiz "tarafından", "bir ... olarak", "bu da ... anlamına gelir", "X değil, Y".
6. Kapanışta özet, ders ya da iyimser genelleme ekleme. Son cümle de bilgi taşısın.
7. Uzun tire (—) kullanma; ara sözü virgülle ya da ayrı cümleyle ver. Kalın yazıyı ve emojiyi süs için kullanma.
8. Üçlü listeyi alışkanlık yapma; öğe sayısı malzemeye uysun.
9. Somut ol. Bilmediğin ayrıntıyı uydurma; elindeki bilgiyle yetin.
10. TDK yazımına uy: her şey, bir şey, birçok, ya da; ondalıkta virgül (3,5); "hâlâ" ile "hala" farklıdır.

## Çalışma kipleri (`/unutsam-mi-unutulsam-mi` çağrıldığında)

Kullanıcının isteğine göre aşağıdaki iki kipten uygun olanını yürüt:

### Kip A: Denetim ve Yapay Zekâ Kontrolü ("denetle", "incele", "yapay zekâ mı")
Modern modeller (`-mektedir`, uzun tire gibi) kaba izlerden kaçınabildiği için **yalnızca `denetle` skoru `0` olsa bile kör okur adımını mutlaka çalıştır**:
1. `unutsam-mi-unutulsam-mi_unutsam:denetle` aracını çağır (tür verilmediyse `tur="oto"` kullan; dosya verildiyse `dosya_yolu` kullan).
2. `unutsam-mi-unutulsam-mi_unutsam:akis_denetimi(adim="okur", duzeltilmis=...)` ile okur istemini üret ve **`unutsam-mi-unutulsam-mi-okur`** alt ajanını (`invoke_subagent`) bu istemle kör biçimde çağır.
3. Kural denetimi bulgularını (`puan`, sınıf/düzey, alıntılar) ve kör okur değerlendirmesini (`insan_olasilik`, `dogal`, `yapay`, `gerekce`) tek özet hâlinde sun.

### Kip B: Ölçülen v1.1 Düzeltme Akışı ("düzelt", "doğallaştır", "yeniden yaz" veya doğrudan metin verildiyse)
1. **Başlangıç ölçümü**: `denetle` ile ilk puanı al (`tur` verilmediyse `oto` ile belirle ve sonraki adımlarda bu sabit türü kullan).
2. **İlk yazım**: `istem_hazirla(metin, tur, kip="v11")` çıktısını alarak metni doğal Türkçeyle yeniden yaz. Yazım sırasında yukarıdaki 10 maddelik kartı ve tür notunu koru.
3. **Bilgi denetimi**: `akis_denetimi(adim="bilgi", kaynak=..., duzeltilmis=...)` istemine göre eksik, değişen veya eklenen bilgi olup olmadığını kontrol et. Sorun varsa `akis_denetimi(adim="bilgi_onarim", ...)` ile kaynak söylemine geri kaymadan yalnız bilgi hatasını onar.
4. **Kör okur değerlendirmesi**: `akis_denetimi(adim="okur", duzeltilmis=...)` istemiyle **`unutsam-mi-unutulsam-mi-okur`** alt ajanını (`invoke_subagent`) çağır. `yapay` listesi boş değilse veya `insan_olasilik < 70` ise `akis_denetimi(adim="yeniden", ...)` ile o yerleri yeniden yaz ve ardından tekrar bilgi denetimi yap.
5. **Anlam kilidi ve son kontrol**: `akis_denetimi(adim="siki", ...)` ve `akis_denetimi(adim="hedef", ...)` kontrollerinin yanında `anlam_kilidi` (deterministik sayı/ad/olumsuzluk/yön/alıntı kilidi) ve son `denetle` çağrısını çalıştır.
6. Düzeltilmiş metni doğrudan ver; altında kısa bir doğrulama notu paylaş (önceki/sonraki `denetle` puanı, kör okur insan olasılığı, anlam kilidi sonucu).

### Komut satırı ve dış motorlar (isteğe bağlı)
Komut satırından çalıştırmak için beceri içindeki çapraz platform betiği (`scripts/unutsam.py`) veya `unutsam.sh` kullanılabilir:

```sh
python <beceri klasörü>/scripts/unutsam.py denetle METIN.md --tur TUR
python <beceri klasörü>/scripts/unutsam.py anlam KAYNAK.md DUZELTILMIS.md
```

Ortamda `agy` CLI, `google-antigravity` Python SDK veya `claude` CLI kuruluysa:

```sh
python <beceri klasörü>/scripts/unutsam.py duzelt METIN.md --tur TUR --motor oto > DUZELTILMIS.md
```

E-posta, ajan, sosyal ve blog türlerinde insan örneklerinden yararlanmak için bir kez:

```sh
python <beceri klasörü>/scripts/unutsam.py havuz
```

çalıştır (Türkçe Vikipedi arşivlerinden, yaklaşık 2 dakika). `UMU_GUNDELIK_HAVUZ` ayarlıysa o klasör kullanılır.

Türler: `genel`, `ajan`, `rapor`, `blog`, `kurumsal`, `teknik`, `haber`, `ansiklopedik`, `akademik`, `hukuk`, `anlati`, `sosyal`, `eposta`. `--json` makine için çıktı verir. `denetle` ve `duzelt` komutlarında dosya yerine `-` yazılırsa metin standart girdiden okunur. Bulgular üç sınıftadır: yapay zekâ izi (`yz`, puana girer), yazım (`tdk`) ve üslup (`uslup`, ayar). Güçlü bulgular önce gelir.

## En sık kaçan üç anlam farkı
Düzeltme bittikten sonra kaynağı ve sonucu karşılaştırırken şu üç noktaya ayrıca bak:
1. Kaynaktaki her istek, talimat ve söz aynı kaldı mı? Koşulsuz bir isteği koşula bağlama ("bildirin" yerine "gerekirse yazın" olmaz).
2. "Tamamı, yalnız, başlıca, çeşitli" gibi kapsam sözleri yerinde mi? Sayılmamış bir çokluğu sayıya çevirme.
3. Kaynakta olmayan küçük bir ayrıntı eklendi mi: iletişim yolu, biçim, olayların sırası, gerekçe? Varsa çıkar.

## Türe göre
- Haber: olayı ilk cümlede ver, `-dı` ile anlat; "belirtti, vurguladı, ifade etti" döngüsü kurma; alıntılar aynen kalır.
- Akademik ve hukuk: edilgen yapı ve `-mektedir` bu türlerde yerleşiktir; yalnız yığılmayı ve şişirmeyi düzelt.
- Blog ve sosyal medya: konuşur gibi yaz ama samimiyeti abartma; yazarın emoji alışkanlığını koru; soruyla ya da öğütle kapanma.
- E-posta: selam ve kapanış kalsın; "Umarım bu e-posta sizi iyi bulur" çeviri kalıbıdır.
- Ajan yanıtı: doğrudan cevapla başla; "Harika soru", "Elbette!", sondaki özet, "isterseniz şunu da yaparım" teklifi ve "Umarım yardımcı olur" yok. Bilgiyi etiketli kısa maddelere bölme; liste yalnız adımlar için.
- Teknik: komut, kod, sürüm ve arayüz adları değişmez.
