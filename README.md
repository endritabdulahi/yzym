# Küçük Komutlar

**Endrit Abdulahi (24290874) · Mohamed Leyle Lehbib (23291769)**

Webots R2023b’de kırmızı NAO robotu her 0,8 simülasyon saniyesinde rakibinin radyo sinyalini kısa bir durum metnine dönüştürür. stories260K ve eğittiğimiz doğrusal katman altı hareketten birini seçer. Mavi robot aynı sensörlerle sabit kurallar uygular.

## Sonuçlar ve kanıtlar

| Görev | Sonuç | Kayıt |
|---|---|---|
| Robot güreşi | Kırmızı modelle 5 maçın 4’ünü, kurallarla 5 maçın 3’ünü kazandı. | [76 model çağrısı](robot-lab/evidence/model-11.json) · [Kural karşılığı](robot-lab/evidence/rules-11.json) |
| Labirent | Dört pervaneli drone üç düzende de çıkışa ulaştı. Standart düzende çıkmazdan dönüp 25,36 saniyede bitirdi. | [GPS, motorlar ve kavşak kararları](robot-lab/webots-MAZE.json) |
| Komut tanıma | Ayrı 32 komutta model 26, anahtar sözcük yöntemi 24 doğru cevap verdi. | [Tahminler](robot-lab/results.json) |

29 cm arayla başlayan üç tekrar aynı sonucu verdi. İki geniş başlangıçta modelin yönettiği kırmızı robot puan alamadı. Bu maçlar nakavtla sonuçlandı. Sınırlı sayıdaki denemeden genel bir üstünlük çıkarılamaz.

## Çalıştırma

1. [Güncel proje paketini](https://github.com/endritabdulahi/yzym/releases/download/v2.0/Small-Commands.zip) ve [Windows çalışma ortamını](https://github.com/endritabdulahi/yzym/releases/download/v1.0/Windows-runtime.zip) aynı klasöre çıkarın.
2. **Wrestling.cmd**, **Maze.cmd** veya **Drone.cmd** dosyasını açın. Model dosyaları pakettedir.
3. Deney sitesi için **robot-lab/index.html**, Türkçe rapor için **robot-lab/report.html** dosyasını tarayıcıda açın. İki sayfa da çevrimdışı çalışır.

[Kullanım ve yeniden üretim](robot-lab/README.md) · [Ham karşılaştırmalar](robot-lab/evidence) · [Otomatik testler](robot-lab/test_project.py) · [Model eğitimi](robot-lab/policy.js)

## Katkı kaydı

İlk iki commit ortak “Robot Lab” adıyla kaydedildi. Bu geçmiş kişisel iş paylaşımını göstermiyor. Bu güncellemede yapay zekâ desteğiyle yapılan değişiklikler konu bazında ayrı commit’lere ayrıldı.
