# Küçük Komutlar

**Hazırlayanlar**  Endrit Abdulahi (24290874) ve Mohamed Leyle Lehbib (23291769)
stories260K, İngilizce bir komutu drone için uçuş rotasına veya NAO için güreş stratejisine dönüştürür. **index.html** tarayıcıda çalışan deneyi, **report.html** ise Türkçe raporu açar. Çevrimdışı kullanım için **assets** klasörünü HTML dosyalarıyla birlikte tutun.

## Windows’ta çalıştırma

1. Bu bilgisayarda **Drone.cmd**, **Wrestling.cmd**, **robot-lab** ve **runtime** öğelerinin bulunduğu klasörü açın. Başka bir bilgisayara taşırken **Small-Commands.zip** ile **Windows-runtime.zip** arşivlerini aynı klasöre çıkarın.
2. **Drone.cmd** kayıtlı uçuşu, **Wrestling.cmd** kayıtlı ring stratejisini başlatır. Webots duraklatılmış açılırsa oynatma düğmesine basın.
3. Farklı bir talimat için aynı robotun önceki simülasyonunu kapatın. Başlatıcıların bulunduğu klasörde PowerShell’i açın ve aşağıdaki örneklerden birini çalıştırın.

~~~powershell
.\Drone.cmd "fly a square"
.\Drone.cmd "fly a triangle"
.\Wrestling.cmd "patrol the ring"
.\Wrestling.cmd "stand your ground"
~~~

Drone kalkıştan sonra köşeleri sırayla ziyaret eder ve başlangıç noktasının üzerinde havada kalır. Ringde kırmızı robot seçilen stratejiyi uygular. Mavi robot da yürür ve döner. İki robot kollarını karşılıklı kaldırıp indirir, dirseklerini büker ve düşüş yönüne göre ayağa kalkmayı dener. Web sitesindeki komut kutusu modelin seçimini gösterir. Robotun hareketini Webots penceresinde izleyebilirsiniz.

## Güreş maçının kuralları

Robotlar rakibe dönüp yaklaşır, yana adımlarla çevresinde dolaşır, geri çekilir ve yakın mesafede iki kolla itişir. Menzildeyken sağ ve sol yumruklar arasında en az 0,52 saniye vardır. Rakip ayaktayken yumruk hareketini yapan eldivenin yeni fiziksel teması bir puan getirir. Sürekli temas ve aynı yumruğun ikinci teması ek puan getirmez. KIRMIZI ve MAVİ etiketleri her robotun puanını ve düşüş sayısını gösterir. Nakavt maçı bitirir. Üç dakika sonunda nakavt yoksa daha fazla yumruk isabet ettiren robot kazanır. Eşit puanla biten maç beraberedir.

## Ölçümleri tekrarlama

Başlatıcılarla aynı klasörde çalıştırın. Toplu çalıştırma, uçuş veya maç bitince kapanır ve ölçümleri **robot-lab** klasörüne yazar.

~~~powershell
.\runtime\node\node.exe robot-lab\lab.js build
.\runtime\node\node.exe robot-lab\lab.js evaluate
.\runtime\python\python.exe robot-lab\launch.py drone "fly a square" --batch
.\runtime\python\python.exe robot-lab\launch.py drone "fly a triangle" --batch
.\runtime\python\python.exe robot-lab\launch.py ring "patrol the ring" --batch
.\runtime\python\python.exe robot-lab\reference.py
.\runtime\python\python.exe robot-lab\build_site.py
~~~

**commands.json** sınıflandırıcının 32 referans ifadesini, **test-set.json** ayrı 32 test komutunu içerir. **results.json** iki yöntemin tahminlerini ve sürelerini saklar. **webots-FLY_*.json** kayıtlarının her satırı simülasyon zamanı, X, Y, Z ve hedef nokta sırasını verir. **match-PATROL.json** hakemin maç sonucunu, **reference-*.json** dosyaları ise ayrı noktasal kütle testlerini içerir. Rapor, projeyle birlikte sunulan ölçümleri açıklar.

## Kod ve kararlar

**model.js** model ağırlıklarını ve sözcük parçalama dosyasını okur. **router.js** komut vektörünü referans örneklerle karşılaştırır veya anahtar sözcük yöntemini çalıştırır. **lab.js** seçilen eylemin ilgili robotta desteklendiğini denetler. Reddedilen komutta drone yerde kalır ve güreşçi ayakta duruş pozuna geçer.

**flight.py** sıradaki uçuş hedefini belirler. **controllers/drone/drone.py** Webots’ta hesaplanan kuvveti gövdeye uygular. **controllers/participant/participant.py** güreşçinin sabit duruş ve yürüyüş hareketlerini oynatır. İki güreşçi **controllers/wrestler.py** denetleyicisini kullanır. Maça 29 cm arayla başlarlar. Yerel hakem her 40 ms’de rakibin yönünü, uzaklığını ve ayakta olup olmadığını bildirir. Robot rakibe döner, uzaktaysa yaklaşır, yakında ayak hareketleriyle sağ ve sol yumrukları birleştirir. STAND komutu yerinde duruşu korur. İvmeölçer kalıcı bir eğim algıladığında devriye ve kol salınımı durur. Robot öne veya arkaya düşüş için uygun kalkış hareketini oynatır. Yana düşüşte önce omzuyla dönmeyi dener. Ring içindeki bir robotun başı 6,8 saniye boyunca 39 cm’nin altında kalırsa yerel demo hakemi başlangıç duruşunu geri yükler, robotu rakibinden ayrı bir noktaya yerleştirir ve çalışan denetleyiciye duruşunu yenilemesi için sinyal gönderir. Bu hakem desteği maç sonucunu etkileyebilir. Destek sayıları maç kaydındaki demo_assists alanında tutulur. Hakem, bir robotun gövdesi merkezin X veya Y ekseninde 82 cm dışına çıktığında iki robotu ring ortasında karşı karşıya getirir. Maç sona erdiğinde robotlar yürümeyi keser.

## Bu bilgisayar için performans ayarları

Güreş sahnesi fiziği 20 ms, robot denetimini 40 ms ve hakem gözlemlerini 40 ms aralıklarla çalıştırır. Görüntüleme sınırı saniyede 25 karedir. Sabit eldivenler parmak eklemlerinin yerine geçer. Robotlar birbirleriyle ve ring ile çarpışır. Aynı robotun uzuvları arasındaki çarpışma hesabı kapalıdır. Sayaç ekranda çizilir.

Bu bilgisayarda görünür Webots penceresinde aynı açılışın ilk dört simülasyon saniyesi önceki sahnede 57,87 sn, güncel sahnede 4,24 sn sürdü. Güncel sahne 30 simülasyon saniyesini 31,46 gerçek saniyede tamamladı. Ölçüm fizik zamanının ilerleyişini gösterir; ekranda sunulan kare sayısı ölçülmedi.

## Kaynaklar

Model ve sözcük parçalama dosyası [stories260K sürümünden](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K) alınmıştır. İlgili SHA-256 değerleri sırasıyla `b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696` ve `037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312` değerleridir. Model uygulaması [llama2.c](https://github.com/karpathy/llama2.c) ağırlık düzenini kullanır.

Ring, NAO, temel hareketler, hakem ve tanıtım görseli [Cyberbotics güreş projesinden](https://github.com/cyberbotics/wrestling) alınmıştır. Yerel dünya sadeleştirilmiş sahne ve yerel varlıklarla çalışır. Hakeme kayıt ve otomatik kapanış eklenmiştir. Yerel demo, robotun ring içinde uzun süre yerde kalmasını önlemek için toparlanma desteği kullanır.

Windows çalışma ortamı Webots R2023b, Python 3.11.9 ve Node.js içerir. Web sitesi Manrope yazı tipini ve GSAP 3.13.0 dosyalarını yerel olarak yükler. Ek npm veya pip paketi gerekmez.