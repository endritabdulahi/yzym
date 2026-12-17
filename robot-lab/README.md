# Küçük Komutlar

**Hazırlayanlar**  Endrit Abdulahi (24290874) ve Mohamed Leyle Lehbib (23291769)
stories260K, İngilizce bir komutu drone için uçuş rotasına veya NAO için güreş stratejisine dönüştürür. **index.html** tarayıcıda çalışan deneyi, **report.html** ise Türkçe raporu açar. Çevrimdışı kullanım için **assets** klasörünü HTML dosyalarıyla birlikte tutun.

## Windows’ta çalıştırma

1. Bu bilgisayarda **Drone.cmd**, **Wrestling.cmd**, **robot-lab** ve **runtime** öğelerinin bulunduğu klasörü açın. Başka bir bilgisayara taşırken **Small-Commands.zip** ile **Windows-runtime.zip** arşivlerini aynı klasöre çıkarın.
2. **Maze.cmd** labirenti açar. **Drone.cmd** kayıtlı uçuşu, **Wrestling.cmd** kayıtlı ring stratejisini başlatır. Webots duraklatılmış açılırsa oynatma düğmesine basın.
3. Farklı bir talimat için aynı robotun önceki simülasyonunu kapatın. Başlatıcıların bulunduğu klasörde PowerShell’i açın ve aşağıdaki örneklerden birini çalıştırın.

~~~powershell
.\Drone.cmd "fly a square"
.\Drone.cmd "fly a triangle"
.\Wrestling.cmd "patrol the ring"
.\Wrestling.cmd "stand your ground"
~~~

Drone kalkıştan sonra köşeleri sırayla ziyaret eder ve başlangıç noktasının üzerinde havada kalır. Ringde kırmızı robot seçilen stratejiyi uygular. Mavi robot da yürür ve döner. İki robot kollarını karşılıklı kaldırıp indirir, dirseklerini büker ve düşüş yönüne göre ayağa kalkmayı dener. Web sitesindeki komut kutusu modelin seçimini gösterir. Robotun hareketini Webots penceresinde izleyebilirsiniz.

## Maç sırasında kararlar

PATROL modunda kırmızı ve mavi, birbirlerine sabit içerikli radyo sinyali gönderir. **perception.py** sinyal gücünden uzaklığı ve sinyal yönünden göreli konumu kestirir. Robot eğildiğinde yükseklik tahmini yanıltıcı olabilir.

İlk sorgu 0,60 saniyede, devamı 0,80 saniyede bir yapılır. **brain.py** açık tuttuğu Node.js sürecine örneğin “rival near ahead” gönderir. **policy.js** her istekte stories260K ile 64 değer üretir. Altı eylemin doğrusal puanlarından en yükseği seçilir. **wrestler.py** seçimi sola veya sağa dönüş, ilerleme, geri adım, yumruk ya da gard hareketine çevirir. İvmeölçer düşüş algıladığında kalkış hareketi öncelik alır. Bu sırada kaydedilen model önerisi uygulanmayabilir. Model yanıtı bozuksa veya üç saniye içinde gelmezse kırmızı gard alır. STAND ve reddedilmiş komutlarda saldırı başlatılmaz.

Mavi, baseline() içindeki açı ve mesafe kurallarını kullanır. Hakem temasları sayar ve maçın bittiğini bildirir. İki robot ayaktayken aktif eldivenin yeni teması bir puandır. Aynı yumruk iki kez sayılamaz. Hakemin düşüş veya ring dışı sayacı 10 saniyeyi aşarsa nakavt kararı verilir. Aksi halde 180 saniye sonunda puan, eşitlikte beraberlik geçerlidir. Hakem robotları kaldırmaz, döndürmez veya konumlarını göndermez.

## Labirent

Drone 1,70 m yüksekliğindeki duvarlar arasında 1,30 m irtifada uçar. Dört mesafe sensörü açık yolları belirler. **maze.py** ziyaret geçmişini tutar. Model her açık geçiş için keşif, geri dönüş ve kaçınma puanları üretir. Keşif puanı ile kaçınma puanı arasındaki farkı en yüksek olan geçiş seçilir. Geri dönüş yalnız son geldiği hücreye yapılabilir. Çıkış kuzey sınırının aşılmasıyla doğrulanır. Pilota harita verilmez.

**rotors.py** GPS, jiroskop ve yönelim sensörüyle dört motorun hızını ayarlar. Webots pervanelerin itki ve torkunu hesaplar. Pervane katsayıları ve motor tepki sınırı simülasyon içindir. Gerçek donanımda doğrulanmadı. **reference.py** ayrı bir ideal kütle hesabıdır.

## Deneylerin tekrarı

Başlatıcıların dizininde komutları sırayla çalıştırın. Testler mevcut kayıtları da okuyabilir. trials.py üç labirent ve on maç yapar. Toplu çalıştırma bitişte Webots’u kapatır. Deneyler aynı dosyalara yazdığı için eşzamanlı çalıştırmayın.

~~~powershell
.\runtime\node\node.exe robot-lab\policy.js train
.\runtime\node\node.exe robot-lab\lab.js build
.\runtime\node\node.exe robot-lab\lab.js evaluate
.\runtime\node\node.exe robot-lab\lab.js command ring "patrol the ring"
.\runtime\python\python.exe robot-lab\launch.py drone "fly a triangle" --batch
.\runtime\python\python.exe robot-lab\launch.py drone "fly a square" --batch
.\runtime\python\python.exe robot-lab\trials.py
.\runtime\python\python.exe robot-lab\test_project.py
.\runtime\python\python.exe robot-lab\build_site.py
~~~

Linux için Webots R2023b, Python 3.11 ve Node.js 24 gerekir. webots ve node PATH içinde olmalıdır. WEBOTS_HOME kurulum dizinini gösterebilir. Örnek komutlar aşağıdadır. Başsız ortamda sanal ekran gerekir. Bu sürüm Windows’ta sınandı.

~~~sh
python3 robot-lab/launch.py ring --batch --seed 11
python3 robot-lab/launch.py maze --batch
~~~

**scenarios.json** durum metinlerini ve etiketleri içerir. stories260K ağırlıkları sabittir. Eğitim yalnız **model/heads.json** içindeki doğrusal katsayıları 350 tur günceller. Sensör metinleri kontrollü bir sözlük kullanır. Maç deneyi serbest dil genellemesini ölçmez. Ayrı komut deneyinde commands.json ve test-set.json ayrıdır.

**evidence/model-11.json** gibi kayıtlarda red ve blue satırları zaman, sensör, metin, durum ve eylemi gösterir. scores ve milisaniye cinsinden ms yalnız model çağrılarında yer alır. **webots-*.json** örneklerinde sırasıyla saniye, X, Y, Z, hedef indeksi ve dört motorun rad/s komutu bulunur. decisions alanı kavşak seçeneklerini gösterir. Maçlar model ve kural için aynı başlangıç aralıkları ve tohumlarla eşleştirilir.

## Kaynaklar

Model ve sözcük parçalama dosyası [stories260K sürümünden](https://huggingface.co/karpathy/tinyllamas/tree/main/stories260K) alınmıştır. İlgili SHA-256 değerleri sırasıyla `b0a507e7ad0f626624f17112325e66691f9076d622e1d3274d103d00299f2696` ve `037cb335abb25d1fa9e8ecae30ed2a3a8ace9302862ebcdc05d51a6bbb10c312` değerleridir. Model uygulaması [llama2.c](https://github.com/karpathy/llama2.c) ağırlık düzenini kullanır.

Ring, NAO, temel hareketler, hakem ve tanıtım görseli [Cyberbotics güreş projesinden](https://github.com/cyberbotics/wrestling) alınmıştır. Yerel dünya sadeleştirilmiş sahne ve yerel varlıklarla çalışır. Hakeme kayıt ve otomatik kapanış eklenmiştir.

Windows çalışma ortamı Webots R2023b, Python 3.11.9 ve Node.js içerir. Web sitesi Manrope yazı tipini ve GSAP 3.13.0 dosyalarını yerel olarak yükler. Ek npm veya pip paketi gerekmez.