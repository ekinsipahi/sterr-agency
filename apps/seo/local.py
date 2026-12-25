"""What one city page says of its own. Everything here has to hold for that city only; the texts all 81 pages share
are in services.py, and a city without an entry shows only those. We have no office in these cities: never write it.

(service slug, city slug) -> {"h2": heading, "p": paragraphs, "faqs": (question, answer) pairs}; h2 and p are optional.
A paragraph may link to the same city's other service pages: {dpa}, {sma}, {smy} (see KEYS).
"""
DPA, SMA, SMY, DPU = "dijital-pazarlama-ajansi", "sosyal-medya-ajansi", "sosyal-medya-yonetimi-ajansi", "dijital-pazarlama-uzmani"
KEYS = {"dpa": DPA, "sma": SMA, "smy": SMY, "dpu": DPU}

LOCAL = {
    (DPA, "kocaeli"): {
        "h2": "Gebze'nin müşterisi ile İzmit'inki aynı değil",
        "p": (
            "Kocaeli dijital reklamcılık için tek parça bir şehir değildir. Gebze, Çayırova ve Dilovası'nda müşteri çoğu zaman başka bir firmadır: fabrika, lojistik, yan sanayi. Orada iş, teklif formundan ve satın alma sorumlusuna ulaşan bir kampanyadan gelir. İzmit'teki bir klinik, kurs ya da mağaza ise yakın çevredeki ailelere satar; onu Instagram ve mahalleye göre daraltılmış reklam büyütür. Kandıra sahilinde iş yaza sıkışır, bütçe de ona göre dağıtılır.",
            "Şekerpınar, Çayırova'ya bağlıdır ama Tuzla'nın hemen yanındadır. Bu yüzden Şekerpınar dijital pazarlama ajansı ararken il sınırına takılmayın: buradaki bir firmanın müşterisi İstanbul'un Anadolu yakasında da olabilir, kampanya alanını buna göre çizeriz. Web yazılım ajansı Şekerpınar'da da olsa İstanbul'da da olsa aynı soruyu sorun: site bittikten sonra ziyaretçiyi kim getirecek?",
            "Dijital pazarlama fiyatları Kocaeli'de diğer illerden farklı değildir; hizmet bedelimiz 81 ilde aynıdır. Değişen reklam bütçesidir: İstanbul'a yakın ilçelerde aynı kişiye ulaşmak isteyen firma çok olduğu için tıklama pahalılaşabilir. Görüştüğünüz Kocaeli dijital medya ajansı hangisi olursa olsun, reklam hesabının kimin adına açıldığını ve raporda kaç başvuru yazdığını sorun.",
        ),
        "faqs": (
            ("Dijital pazarlama ajansı Şekerpınar'daki işletmeme gelir mi?", "Çekim gerektiğinde evet. Ekibimiz Türkiye'nin 81 ilinde işletmenize gelir; strateji, reklam ve rapor online yürür."),
            ("Dijital pazarlama Kocaeli'de hangi işletmelere yarar?", "Müşterisi internette arama yapan ya da teklif toplayan işletmelere: klinik, kurs, e-ticaret, sanayiye hizmet veren firma. Müşterisi üç büyük firmadan ibaret olan bir tedarikçiye ise reklam az şey katar; bunu ilk görüşmede açıkça söyleriz."),
            ("Kocaeli dijital reklam kampanyası için neler hazırlamalıyım?", "Öne çıkarmak istediğiniz hizmeti, bir müşterinin size ne kazandırdığını, hangi ilçelere gittiğinizi ve varsa eski reklam hesabınızı. Web siteniz yoksa kurulumu paket fiyatının içindedir."),
            ("Gebze reklam ajansı mı aramalıyım, İzmit reklam ajansı mı?", "Tabela ya da baskı işi için yakındaki firma kolaylık sağlar. Google ve Instagram reklamında ise ajansın ilçesi fark etmez. Kocaeli online reklam ajansı ararken kampanyanın hangi ilçelere kurulacağını ve raporda kaç başvuru yazacağını sorun."),
            ("Kocaeli web yazılım ajansı mı, reklam ajansı mı aramalıyım?", "Stok, üretim ya da muhasebe için program istiyorsanız yazılım firması arayın; biz o işi yapmıyoruz. Müşteri getirecek bir web sitesi istiyorsanız doğru yerdesiniz: site, reklam ve başvuru formu tek ekipte kurulur."),
        ),
    },
    (DPA, "istanbul"): {
        "h2": "İstanbul'da önce ilçe, sonra bütçe",
        "p": (
            "Dijital pazarlama İstanbul'da şehre değil, ilçeye yapılır. Kadıköy'deki bir kliniğe Beylikdüzü'nden gelen az olur; bütçeyi iki yakaya birden yaymak hem tıklamayı hem başvuruyu pahalılaştırır.",
            "Tuzla dijital pazarlama ajansı arayan bir üreticiyle Pendik'teki bir diş kliniğinin kampanyası birbirine benzemez. Tuzla'da tersaneler ve organize sanayi bölgeleri var, orada iş firmadan firmaya yürür. Aydınlı dijital pazarlama ajansı arayan bir dükkân sahibi ise birkaç kilometre çevresindeki müşteriye satar; Esenyalı'da da Küçükçekmece'de de hesap budur.",
            "Dijital pazarlama ajansları İstanbul'da çok, teklifleri de birbirine benzer. İstanbul performans pazarlama ajansı seçerken harcanan bütçeyi değil, başvuru başına maliyeti karşılaştırın.",
        ),
        "faqs": (
            ("Dijital pazarlama ajansı Esenyalı, Aydınlı ya da Pendik'teki küçük bir işletmeyle çalışır mı?", "Evet. İşletmenin büyüklüğüne değil, bir müşterinin size ne kazandırdığına bakarız. Bu rakam aylık ajans bedelini karşılıyorsa mahalledeki bir işletme için de mantıklıdır; karşılamıyorsa bunu ilk görüşmede söyleriz."),
            ("İstanbul e-ticaret reklam ajansı seçerken neye bakmalıyım?", "Raporda tıklama değil, sipariş ve reklam harcamasının karşılığı yazmalı. Google Shopping, Meta reklamları ve ürün içeriği aynı ekipteyse hangisinin satış getirdiği daha kolay görülür."),
            ("Beylikdüzü reklam ajansı aramam şart mı, başka ilçeden bir ekip olur mu?", "Tabela, baskı ve açık hava için yakınlık işe yarar. Dijital reklamda ise ajansın değil, kampanyanın ilçesi önemlidir: Beylikdüzü'ndeki bir mağazanın reklamı Büyükçekmece ve Esenyurt'ta da gösterilir, Kadıköy'de gösterilmez. Toplantı ve rapor online yürür, çekim için ekibimiz size gelir."),
            ("“İstanbul en iyi reklam ajansı” listelerine güvenmeli miyim?", "İsim toplamak için bakın, karar vermek için değil. Listeyi kimin hazırladığı ve sıralamanın neye göre yapıldığı yazmıyorsa sıra bir şey ifade etmez. Üç ajans seçin ve hepsine aynı soruyu sorun: benim sektörümde, benim büyüklüğümde bir işletmeye geçen yıl kaç başvuru getirdiniz?"),
            ("İstanbul dijital pazarlama ajansı önerisi alırken kime sormalıyım?", "Sizinle rakip olmayan, benzer büyüklükte bir işletmeye. Ona ajansın kaç başvuru getirdiğini ve hesapların kimde olduğunu sorun; memnuniyet cümlesinden daha çok şey anlatır."),
        ),
    },
    (DPA, "izmir"): {
        "h2": "İzmir tek bir pazar değildir",
        "p": (
            "İyi bir dijital ajans İzmir'i tek parça görmez. Aliağa ve Kemalpaşa'da sanayi, Bornova ve Buca'da üniversite, Çeşme ve Urla'da yaz vardır. Bütçeyi her aya eşit bölmek yerine ilçenin hareketli dönemine taşırız: kursta okullar açılmadan, konaklamada sezon başlamadan.",
        ),
        "faqs": (
            ("İzmir dijital reklam ajansları nasıl karşılaştırılır?", "Hepsine aynı iki soruyu sorun: ilk üç ayda kaç başvuru hedefliyorsunuz ve bunu hangi raporda göreceğim? Cevabı rakamla veren ile genel konuşan arasındaki fark, portföydeki görsellerden daha çok şey anlatır."),
            ("İzmir e-ticaret ajansı olarak mağaza kurulumu da yapıyor musunuz?", "Evet. Mağaza altyapısını, ödeme ve kargo bağlantılarını kuruyor, ardından Google Shopping ve Meta reklamlarını yönetiyoruz. Ürün çekimi gerekiyorsa ekibimiz İzmir'e gelir."),
        ),
    },
    (DPA, "antalya"): {
        "h2": "Müşteriniz Antalya'da mı, yoksa henüz yolda mı?",
        "p": (
            "Antalya dijital ajanslar için alışılmış bir şehir değildir, çünkü müşterinin bir kısmı henüz evindedir. Otel, tur ya da araç kiralama reklamı tatil planlanırken ve tatilcinin kendi dilinde görünmelidir. Muratpaşa'daki bir klinik ya da Kepez'deki bir kurs ise yıl boyu burada yaşayanlara satar.",
            "Antalya dijital reklam ajansları ile görüşürken sezon dışı planını da sorun. Kasımda reklamı tamamen kapatan bir işletme, baharda her şeye yeniden başlar.",
        ),
        "faqs": (
            ("Otel reklam ajansı seçerken ilk ne sorulmalı?", "Rezervasyonun nereden geldiğini ayırıp ayıramadığı. Bir aracı sitenin zaten getireceği misafire reklam gösterip bunu başarı diye raporlamak kolaydır; asıl ölçü, kendi sitenizden ve telefonunuzdan gelen rezervasyondur. Reklam misafirin dilinde yazılmalı ve o ülkede tatilin planlandığı aylarda görünmelidir."),
            ("Alanya reklam ajansı arıyorum, Antalya merkez için kurulan plan bana uyar mı?", "Pek uymaz. Alanya'da yıl boyu yaşayan yabancı çoktur ve ilçe merkeze uzaktır; bir berberin, kliniğin ya da emlak ofisinin reklamı ilçeyle sınırlı ve birkaç dilde olmalıdır. Görüşmeler online yürür, çekim için ekibimiz Alanya'ya da gelir."),
            ("Antalya PR çalışması da yapıyor musunuz?", "Dijital PR, yani markanızdan internette söz ettiren yayın çalışması, Hakimiyet paketinin içindedir. Basın toplantısı ve gazete ilanı ise bizim işimiz değil. Küçük bir işletmede önce siteyi ve yorumlara verilen cevapları düzeltmek çoğu zaman daha çok iş getirir."),
        ),
    },
    (DPA, "ankara"): {
        "h2": "Müşteriniz bir kurum mu, bir aile mi?",
        "p": (
            "Ankara'da pek çok firmanın müşterisi bir kurumdur: bakanlık, belediye, üniversite, hastane. Böyle bir alıcı reklam görüp sipariş vermez, ama adınızı duyunca sizi internette arar. Orada reklamın işi satmak değildir; doğru kişiyi, bitirdiğiniz işleri ve belgelerinizi açıkça gösteren bir sayfaya getirmektir.",
            "Kızılay'daki bir kursun ya da Çayyolu'ndaki bir kliniğin müşterisi ise o gün arama yapan bir ailedir. Ona birkaç ilçeyle sınırlı bir Google kampanyası ve telefonu hemen açan biri yeter. İki işi tek kampanyada toplamak, ikisine de yarım bütçe ayırmak olur.",
        ),
    },
    (DPA, "sakarya"): {
        "h2": "Arifiye'de sanayi, Sapanca'da konaklama",
        "p": (
            "Sakarya dijital reklam firması ararken önce kime sattığınızı yazın. Arifiye ve Hendek'teki sanayi bölgelerinde çalışan bir tedarikçinin müşterisi sayılı satın alma sorumlusudur; ona geniş bir reklam değil, dar ve sabırlı bir kampanya gerekir. Sapanca'daki bir bungalovun müşterisi ise hafta sonu planını telefonunda yapan bir İstanbulludur; reklam ona cumadan önce görünmelidir. Adapazarı'ndaki bir mağaza ya da klinikte bölgeyi birkaç ilçeyle sınırlamak yeter.",
        ),
    },
    (DPA, "hatay"): {
        "h2": "İskenderun ile Antakya'nın işi aynı değil",
        "p": (
            "İskenderun'da liman, demir çelik ve onların çevresinde çalışan firmalar var; bu firmaların müşterisi çoğu zaman başka bir ildedir. Antakya ve Defne'de ise 2023 depremlerinden sonra yeri değişen işletmeler için ilk iş reklam değildir: adres, telefon ve çalışma saatleri haritada ve her hesapta doğru yazmalıdır. Reklam ondan sonra işe yarar.",
        ),
        "faqs": (
            ("İskenderun reklam ajansı ararken neye bakmalıyım?", "Reklamın hangi ilçelere gösterileceğine. İskenderun'daki bir mağazaya ya da kliniğe Arsuz'dan, Payas'tan ve Dörtyol'dan da gelinir; bütçeyi bütün Hatay'a yaymak bu müşterilere daha az görünmek demektir. Ajansın ilçede ofisi olması gerekmez, çekim için ekibimiz işletmenize gelir."),
        ),
    },
    (DPA, "denizli"): {
        "h2": "Aynı havlu, iki ayrı müşteri",
        "p": (
            "Denizli, ajanslar için ilginç bir şehirdir: yan yana duran iki havlu üreticisinden biri yurt dışındaki toptancıya, öbürü internetten tek tek bornoz satar. İlkine fuardan önce açılan ve birkaç ülkeyle sınırlı kalan bir kampanya gerekir, ikincisine Google Shopping ve ürün videosu. Pamukkale'deki bir otelin reklamı ise misafir daha rotasını çizerken görünmelidir.",
        ),
    },
    (DPA, "kayseri"): {
        "h2": "Kayseri'de üretip bütün Türkiye'ye satanlar",
        "p": (
            "Dijital pazarlama Kayseri'de iki farklı işe yarar. Mobilya, çelik kapı ya da tekstil üreten firma bütün Türkiye'ye satar; reklamını yalnızca Kayseri'ye verirse müşterisinin çoğuna hiç ulaşmaz. Melikgazi'deki bir diş kliniğinin müşterisi ise birkaç ilçeden gelir, bütçesi şehir dışına taşmamalıdır.",
            "Kayseri web ajans arayan firmalarda sorun çoğu zaman sitenin olmaması değil, siteye kimsenin uğramamasıdır. Siteniz varsa onunla başlarız; yoksa kurulumu paket fiyatının içindedir.",
        ),
        "faqs": (
            ("Kayseri reklam yönetimi tek başına alınabilir mi?", "Reklamı içerikten ve başvuru akışından ayrı satmıyoruz. Tek kanallı pakette bile üçü birlikte kurulur, çünkü iyi bir reklam zayıf bir sayfada para kaybeder."),
        ),
    },
    (DPA, "konya"): {
        "h2": "Konya'da üretilen malın müşterisi nerede?",
        "p": (
            "Bir reklam ajansı Konya'da önce şunu sormalı: malı nereye satıyorsunuz? Tarım makinesi, döküm ya da değirmen makinesi üreten firmanın alıcısı çoğu zaman başka ildedir, hatta yurt dışındadır. Selçuklu'daki bir klinik ya da Meram'daki bir restoran ise yakın çevresine satar. İlkinde kampanya bütün Türkiye'ye ve hedef ülkelere, ikincisinde birkaç ilçeye açılır.",
        ),
        "faqs": (
            ("Konya 360 derece reklam ajansı arıyorum, siz öyle misiniz?", "Dijital tarafı üstleniyoruz: Google ve Meta reklamı, içerik, web sitesi ve ölçüm. Tabela, baskı ve açık hava reklamı bizim işimiz değil, onlar için ayrı bir firma gerekir. Hangisine ihtiyacınız olduğunu, müşterinizin kararını nerede verdiği belirler."),
        ),
    },
    (DPA, "adiyaman"): {
        "h2": "Önce doğru bilgi, sonra reklam",
        "p": (
            "Adıyaman web ajans arayan bir işletmenin şunu bilmesi iyi olur: site tek başına müşteri getirmez. Nemrut'a gelen misafire oda satan bir otel, sitesini ve reklamını ziyaretçi daha kendi şehrindeyken göstermelidir. Merkezdeki bir mağaza ise telefonunun, adresinin ve çalışma saatlerinin her yerde doğru yazmasıyla başlamalıdır. Siteniz yoksa kurulumu paket fiyatının içindedir.",
        ),
    },
    (DPU, "mersin"): {
        "faqs": (
            ("Mersin performans pazarlama uzmanı ne yapar?", "Reklamı açmaktan çok, hangi reklamın iş getirdiğini bulur. İhracat yapan bir firmada başvurunun satışa dönmesi aylar sürebilir, bir klinikte birkaç gün yeter. Ölçüm buna göre kurulmazsa iyi çalışan kampanya erken kapatılır."),
        ),
    },
    (SMA, "mersin"): {
        "h2": "Limandaki firmaya başka, sahildeki restorana başka içerik",
        "p": (
            "Mersin dijital ajans ararken işe kendi müşterinizden başlayın. İhracatçının ya da lojistik firmasının alıcısı başka bir ülkede olabilir; ona depo, yükleme ve belge düzeni gösterilir. Sahildeki restoranın müşterisi ise bu akşam nereye gideceğine bakar; ona masa, porsiyon ve manzara gösterilir.",
            "Tarsus için reklam bölgesi ayrıca konuşulur: ilçe, Mersin merkez ile Adana'nın arasındadır ve müşteri iki taraftan da gelebilir. Görüştüğünüz Tarsus sosyal medya ajansı reklamı ilçe sınırında kesiyorsa bir kısmını kapıda bırakıyor demektir.",
            "Mersin reklam ajansları ile görüşürken son aylarda çektikleri işleri isteyin. Birkaç yıl önceki tanıtım filmi, bugün telefonda izlenen içerik hakkında pek bir şey söylemez.",
        ),
        "faqs": (
            ("Reklam ajansları Mersin dışından çalışabilir mi?", "Evet. Görüşme, onay ve rapor online yürür, çekim için ekibimiz Mersin'e gelir. Ajansın adresinden çok, hesapların sizde kalması ve raporun açık olması önemlidir."),
        ),
    },
    (SMA, "kocaeli"): {
        "h2": "Vardiyalı şehirde paylaşım saati",
        "p": (
            "Kocaeli'de insanların telefona baktığı saat vardiyaya göre değişir. Fabrikada çalışan biri akışı serviste, vardiya değişirken açar. İzmit'teki bir kafe ya da kurs için paylaşım saatini bu yüzden ezbere seçmez, hesabın kendi istatistiklerine bakarız. Kartepe ve Maşukiye'de ise iş hafta sonuna kayar: kar yağdığı gün çekilen bir video, bir hafta sonra aynı ilgiyi görmez.",
        ),
        "faqs": (
            ("En iyi sosyal medya ajansı Kocaeli'de mi olmalı, İstanbul'dan da olur mu?", "Ajansın adresi sonucu değiştirmez. Görüşme ve onay online yürür, çekim günü ekibimiz Kocaeli'ye gelir. Karar verirken son aylarda çekilmiş içeriklere ve raporda mesaj ile randevu sayısının yazıp yazmadığına bakın."),
            ("Kocaeli Instagram reklam ajansı olarak neyi üstleniyorsunuz?", "Kampanyayı, reklam videosunu ve gelen mesajları. Reklamı işletmenin bulunduğu yere göre kurarız: Gebze'deki bir kliniğe Darıca'dan ve Çayırova'dan gelinir, Körfez'den gelen az olur; İzmit'teki bir kursun bölgesi ise Başiskele ve Kartepe'ye kadar açılabilir."),
        ),
    },
    (SMA, "samsun"): {
        "h2": "Atakum'da tutan video Bafra'da tutmayabilir",
        "p": (
            "Samsun reklam ajansları ile görüşürken ilk soru bütçe değil, ilçe olsun. Atakum'da üniversite ve sahil, Tekkeköy'de sanayi, Bafra, Çarşamba ve Terme'de tarım var. Öğrenciye kısa ve eğlenceli bir video, sanayi firmasına referans ve teslim süresi, çiftçiye ürünün tarladaki hali gösterilir.",
            "Adı Samsun reklam ajansı olan her yer sosyal medya yapmaz: kimi tabela ve baskı işi alır, kimi yalnızca reklam yayınlar. Bizde içerik, reklam ve mesajlar aynı ekiptedir. Google reklamı da düşünüyorsanız ayrıntısı <a href=\"{dpa}\">Samsun dijital pazarlama ajansı</a> sayfamızda.",
        ),
        "faqs": (
            ("Reklam ajansları Samsun'da nasıl ücret alır?", "Tabela ve baskı işi adet başına, sosyal medya ve reklam yönetimi ise genellikle aylık ücretlendirilir. Bizim paketlerimiz aylık 38.499 ₺'den başlar ve 81 ilde aynıdır; reklam bütçesi ayrıca planlanır."),
        ),
    },
    (SMA, "ankara"): {
        "h2": "Ankara'da aynı hesap herkese konuşamaz",
        "p": (
            "Sosyal medya Ankara'da tek bir kitleye seslenmez. Çankaya'daki danışmanlık ofisi karar vericiyi, Bahçelievler'deki kafe öğrenciyi, OSTİM'deki imalatçı satın alma sorumlusunu arar. Üçüne de aynı dil yazılırsa hiçbiri kendine söylendiğini düşünmez.",
            "Paylaşımı, mesajları ve yorumları da bırakmak istiyorsanız <a href=\"{smy}\">Ankara sosyal medya hesap yönetimi</a> sayfamıza bakın.",
        ),
        "faqs": (
            ("Ankara sosyal medya reklamcılığı nasıl yapılır?", "Önce öne çıkarılacak tek bir hizmet seçilir, sonra ilçe ve kitle daraltılır, ardından iki üç farklı video aynı anda denenir. Mesaj getiren devam eder, getirmeyen kapatılır. İlçeyi daraltmak burada ayrıca önemlidir: Çankaya için yazılmış bir teklif Sincan'da aynı sonucu vermeyebilir."),
            ("Ankara'da sosyal medya içerik ajansı ne üretir?", "Reels ve TikTok videosu, ürün ve hizmet çekimi, fotoğraf ve metin. Kamuya ya da kurumlara iş yapan firmalarda içerik referansı ve süreci anlatır; kafede ya da mağazada ise günün kendisi içeriktir."),
        ),
    },
    (SMA, "izmir"): {
        "h2": "Kordon'da çekilen her video birbirine benzer",
        "p": (
            "Sosyal medya İzmir'de manzaraya kolay yaslanır: Kordon, vapur, gün batımı. Rakibinizin hesabında da aynı kare vardır. İçerikte önce işin kendisini gösteririz, yani ustayı, ürünü ve masadaki sohbeti; manzara arka planda kalır.",
            "Hesapların günlük takibini de bırakmak isterseniz, İzmir sosyal medya yönetim ajansı olarak neler yaptığımızı <a href=\"{smy}\">İzmir sosyal medya yönetimi</a> sayfamızda anlattık.",
        ),
        "faqs": (
            ("İzmir influencer ajansı mı, sosyal medya ajansı mı aramalıyım?", "Influencer ajansı içerik üreticileriyle ilgilenir, sosyal medya ajansı işletmenin kendi hesabıyla. İçerik üreticisiyseniz influencer ajansı sayfamıza bakın: hesabınızı gerçek kişilerle büyütürüz. İşletmeyseniz bu sayfadaki hizmet size göredir."),
        ),
    },
    (SMA, "bursa"): {
        "h2": "Nilüfer'e satan ile İnegöl'den satan",
        "p": (
            "Bursa'da otomotiv yan sanayisi, tekstil ve İnegöl mobilyası aynı ilde üretilir. İnegöl'deki mobilyacı ürününü başka şehirdeki alıcıya gösterir, kargoyu ve montajı anlatır. Nilüfer'deki bir klinik ya da spor salonu ise haftada birkaç kez önünden geçen insana seslenir. Aynı video ikisinin işini görmez.",
            "Bursa e-ticaret ajansı arayan üreticiler için mağaza kurulumu, ürün çekimi ve Google Shopping reklamları da aynı ekiptedir.",
        ),
        "faqs": (
            ("Sosyal medya danışmanlığı Bursa'daki işletmeme yeter mi?", "Paylaşımı yapacak bir çalışanınız varsa yetebilir: danışman planı yazar, ekibiniz uygular. Yoksa plan çekmecede kalır; o durumda çekimi, paylaşımı ve mesajları da üstlenen bir paket daha doğrudur."),
        ),
    },
    (SMA, "duzce"): {
        "h2": "İki büyük şehrin arasında",
        "p": (
            "Düzce dijital reklam için küçük ama yol üstünde bir şehirdir: İstanbul ile Ankara'nın arasında, otoyolun kenarında. Merkezdeki bir işletme önce şehirde yaşayanlara ve üniversite öğrencilerine satar. Yol üstündeki bir tesis ya da Akçakoca'daki bir otel ise reklamını, misafir daha İstanbul'dayken göstermelidir. Google ve Meta reklamlarının ayrıntısı <a href=\"{dpa}\">Düzce dijital pazarlama ajansı</a> sayfamızda.",
        ),
    },
    (SMA, "usak"): {
        "h2": "Üreten ile satan aynı videoyu çekmez",
        "p": (
            "Uşak reklam ajansı arayan üretici ile mağaza sahibi farklı şeyler ister. Battaniye, deri ya da seramik üreten firmanın alıcısı başka şehirdedir; ona üretim kalitesi ve sipariş süreci gösterilir. Şehir merkezindeki mağaza ya da kurs ise Uşak'ta yaşayanlara seslenir. Google reklamları için <a href=\"{dpa}\">Uşak dijital pazarlama ajansı</a> sayfamıza da bakın.",
        ),
    },
    (SMY, "mersin"): {
        "h2": "Mersin'de paylaşım takvimi sezona göre yazılır",
        "p": (
            "Narenciye ihracatı eylülde başlar ve kışa yayılır, sahildeki işletmelerin işi ise yazın artar. Depoculuk yapan bir firma ile Mezitli'deki bir kafe bu yüzden aynı takvimle yönetilmez; planı yılda bir kez değil, sezon başında yeniden yazarız. Mersin ajans seçerken de bunu sorun: narenciye sezonunu bilmeyen bir ekip size yazı yoğun, kışı boş bir plan getirebilir. Tarsus sosyal medya yönetimi için de ayrı düşünmek gerekir, çünkü müşteri hem Mersin merkezden hem Adana'dan gelebilir.",
            "Mersin reklam ajansı arayan herkes aynı şeyi istemez. Kimi hesapları dolu olsun, mesajlar cevapsız kalmasın ister; bu sayfadaki hizmet odur. Aradığınız daha çok bir Mersin dijital reklam ajansı ise <a href=\"{dpa}\">Mersin dijital pazarlama ajansı</a> sayfamızda Google ve Meta reklamlarını anlattık.",
        ),
        "faqs": (
            ("Mersin kreatif ajans mı, sosyal medya ajansı mı aramalıyım?", "Kreatif ajans fikri, logoyu ve kampanya filmini üretir, işi teslim eder. Sosyal medya yönetimi ise her ay sürer: plan, çekim, paylaşım, mesajlar ve rapor. Elinizde marka dili ve görsel kimlik varsa ikincisiyle başlayın; yoksa önce onları netleştiririz."),
            ("Mersin web site ajansı olarak da çalışıyor musunuz?", "Evet. Web siteniz yoksa kurulumu paket fiyatının içindedir. Instagram'dan gelen kişinin bir yere varması gerekir: kısa bir sayfa, net bir teklif ve başvuru formu çoğu işletmeye yeter. Yalnızca site yaptırıp bırakacaksanız herhangi bir Mersin web ajansı da işinizi görür."),
        ),
    },
    (SMY, "kayseri"): {
        "h2": "Üreten şehirde hesabı kim izler?",
        "p": (
            "Kayseri mobilya, metal ve tekstil üreten bir şehir. Fabrikanın hesabını bayi ve toptan alıcı izler; yeni koleksiyonu, üretimi ve teslimatı görmek ister. Talas'taki bir kafenin hesabını ise öğrenciler izler ve her hafta yeni bir sebep bekler. İkisine aynı içerik planı yazılmaz.",
            "Kayseri reklam ajansı ararken önce işin adını koyun. Kampanya istiyorsanız <a href=\"{dpa}\">Kayseri dijital pazarlama ajansı</a> sayfamızdaki Google ve Meta reklamları size göredir. Paylaşımın, mesajların ve yorumların takip edilmesini istiyorsanız doğru sayfadasınız.",
            "Adı Kayseri medya ajansı da olsa, reklam ajansı da olsa, teklifte üç satır arayın: hesap kimin, içeriği kim onaylıyor, rapor neyi sayıyor?",
        ),
        "faqs": (
            ("Kayseri reklam ajansları teklif verirken neyi yazmalı?", "Ayda kaç çekim, kaç video ve kaç görsel yapılacağını, mesajlara kimin bakacağını ve reklam bütçesinin fiyatın içinde olup olmadığını. Bizde reklam bütçesi ayrıca planlanır ve doğrudan platforma ödenir."),
            ("Kayseri dijital ajans ile uzaktan çalışmak zor mu?", "Hayır. Plan, onay ve rapor online yürür, çekim için ekibimiz Kayseri'ye gelir. Zor olan, işletmede kimsenin içerik onaylamaya vakit ayırmamasıdır; bunun için ayda bir gün belirlemek çoğu zaman yeter."),
            ("Kayseri influencer ajansı olarak da çalışıyor musunuz?", "İçerik üreticileri için evet: hesaplarını gerçek kişilerle büyütüyoruz, marka anlaşması pazarlığı yapmıyoruz. Ayrıntısı influencer ajansı sayfamızda. Bu sayfadaki hizmet ise işletmelerin kendi hesaplarını yönetmektir."),
        ),
    },
    (SMY, "istanbul"): {
        "h2": "İki yakada şubesi olanlar için",
        "p": (
            "Sosyal medya yönetimi İstanbul'da çoğu zaman birden fazla şubenin işidir. Avrupa yakasındaki şubenin kampanyası Anadolu yakasındaki müşteriye görünürse mesaj gelir ama kimse kalkıp gitmez. Şubelere ayrı konum ve ayrı reklam bölgesi tanımlar, hangisine kaç mesaj geldiğini ayrı yazarız.",
            "Klasik medya ajansları İstanbul'da televizyon, radyo ve açık hava için yer satın alır; hesabınızı onlar yürütmez. İstanbul sosyal medya ajansları arasında seçim yaparken hesabınıza kimin bakacağını sorun. Bizde size atanan bir proje sorumlusu ve doğrudan yazabileceğiniz bir WhatsApp hattı olur.",
        ),
        "faqs": (
            ("Sosyal medya İstanbul dışındaki şubelerimiz için de aynı ekiple mi yürür?", "Evet. Başka illerdeki şubeleriniz aynı plana girer, çekim için ekibimiz 81 ilde yanınıza gelir. Her şehrin reklam bölgesi ve teklifi ayrı yazılır."),
        ),
    },
    (SMY, "ankara"): {
        "h2": "Ankara'da onay sırası uzun olur",
        "p": (
            "Ankara kurumsal sosyal medya yönetimi çoğu zaman onay zinciri demektir. Dernek, vakıf, üniversite ya da kamuya iş yapan bir firma paylaşımı birden fazla kişiye onaylatır. Aylık planı bu yüzden toplu ve erken göndeririz, onay günleri takvimde baştan yazar.",
        ),
        "faqs": (
            ("Ankara e-ticaret ajansı arıyorum, sosyal medya yönetimi tek başına yeter mi?", "Mağaza yeniyse yetmez. Önce ürün sayfaları, ödeme ve kargo düzgün çalışmalı, sonra Google Shopping ve Meta reklamları satışı başlatmalı; hesap yönetimi bunun üstüne eklenir. Oturmuş bir mağazada ise düzenli ürün videosu ve cevapsız kalmayan mesajlar tek başına da fark ettirir."),
            ("Ankara TikTok reklam ajansı olarak da çalışıyor musunuz?", "Evet. Videoyu çeker, hesabı yönetir, ilgi gören videoyu reklamla büyütürüz; TikTok reklamı Hakimiyet paketindeki çok kanallı reklamın içindedir. Kararı uzun süren kurumsal hizmetlerde ise önce LinkedIn ya da YouTube ile başlamak daha doğrudur."),
        ),
    },
    (SMY, "izmir"): {
        "h2": "Kemeraltı sabah, Alsancak akşam",
        "p": (
            "Kemeraltı'ndaki bir dükkânın müşterisi gündüz gelir, Alsancak'taki bir mekânınki mesaiden sonra. Paylaşım saatini buna göre kurarız: biri için sabah, öbürü için iş çıkışından önce. Alaçatı'daki bir işletmede ise hafta içi ile hafta sonu ayrı planlanır, kışın da hesap susturulmaz; yaz rezervasyonu o aylarda sorulmaya başlar.",
            "Adında medya geçen her yer hesap yönetmez: yeni medya ajansı İzmir'de sosyal medyayı da üstlenebilir, yalnızca açık hava ve radyo için yer satın alan bir ekip de olabilir. Teklifte paylaşım, mesaj ve yorum satırlarını arayın.",
        ),
    },
    (SMY, "aksaray"): {
        "h2": "Ihlara'yı görmeye gelen ile Aksaray'da yaşayan",
        "p": (
            "Ihlara Vadisi'ne ya da Hasan Dağı'na gelen misafire oda, yemek ya da tur satıyorsanız hesabınıza bakan kişi çoğu zaman başka şehirdedir; yolu, odayı ve fiyatı bir bakışta görmek ister. Merkezdeki bir mağazanın hesabına ise Aksaray'da yaşayanlar ve üniversite öğrencileri bakar. Organize sanayideki üretici için üçüncü bir yol vardır: teslim edilen iş, referans ve açık bir telefon numarası.",
            "Aksaray web ajans arayan işletmelere önerimiz, siteyi ve hesabı birlikte düşünmeleridir. Instagram'daki teklif başka, sitedeki fiyat başka olursa arayan kişi ikisine de güvenmez. Web siteniz yoksa kurulumu paket fiyatının içindedir.",
        ),
    },
    (SMY, "samsun"): {
        "h2": "Hesabınıza yalnızca Samsunlular bakmaz",
        "p": (
            "Samsun, Karadeniz'in en kalabalık şehridir; çevre illerden hastaneye, üniversiteye ve alışverişe gelen çoktur. Sosyal medya yönetimi Samsun'da bu yüzden yalnızca mahalleye göre yapılmaz. Bir klinik ya da mağaza için Sinop'tan, Ordu'dan ve Amasya'dan gelecek kişiye de hangi gün gelmesi, nereye park etmesi ve kiminle görüşmesi gerektiğini anlatan içerik hazırlarız.",
        ),
        "faqs": (
            ("Samsun dijital ajans ile sosyal medya yönetimi aynı şey mi?", "Dijital ajans reklamdan web sitesine kadar her kanalı kapsar. Sosyal medya yönetimi bunun bir parçasıdır: hesapların planı, çekimi, paylaşımı ve mesajları. İkisini ayrı yerlerden almanız gerekmez, paketlerimizde birlikte yürür."),
        ),
    },
    (SMY, "sakarya"): {
        "h2": "Sapanca hafta sonu, Karasu yazın dolar",
        "p": (
            "Sakarya dijital medya ajansları ile görüşürken önce takvimi konuşun. Sapanca'da konaklama hafta sonuna, Karasu'da yaza, Serdivan'da üniversitenin açık olduğu aylara göre dolar. Hesabı yöneten ekip bu farkı bilmezse paylaşım doğru haftayı kaçırır.",
        ),
        "faqs": (
            ("Sakarya ajans seçenekleri arasında nasıl karar veririm?", "Üç şeye bakın: aylık plan yayından önce onayınıza geliyor mu, hesaplar sizin adınıza mı, rapor kaç mesaj geldiğini yazıyor mu? Bu üçü yazılı değilse, portföy ne kadar iyi olursa olsun acele etmeyin."),
        ),
    },
    (SMY, "malatya"): {
        "h2": "Danışmanlık mı, yönetim mi?",
        "p": (
            "Malatya sosyal medya danışmanlığı ile sosyal medya yönetimi aynı iş değildir. Danışman ne yapılacağını söyler, uygulamayı siz yaparsınız; yönetimde planı, çekimi, paylaşımı ve mesajları ekip üstlenir. Danışmanlıkla başlamak isterseniz ilk adım, <a href=\"{sma}\">Malatya sosyal medya ajansı</a> sayfamızda anlattığımız strateji görüşmesidir.",
            "Kuru kayısı satan bir firmanın alıcısı çoğunlukla Malatya'nın dışındadır; hesabı hasadı, kurutmayı ve sevkiyatı göstermelidir. 2023 depremlerinden sonra yeri değişen işletmelerde ise ilk iş, adresin, telefonun ve çalışma saatlerinin her hesapta aynı olmasıdır.",
        ),
    },
    (SMY, "antalya"): {
        "h2": "Yazın mesaj, kışın içerik",
        "p": (
            "Antalya'da turizme çalışan bir hesabın yazı cevap yazmakla, kışı içerik hazırlamakla geçer. Temmuzda çekim günü bulmak zordur; sezonun görsellerini bu yüzden bahar bitmeden çeker, yazın mesajlara ağırlık veririz.",
        ),
        "faqs": (
            ("Antalya sosyal medya ve web tasarım ajansı aynı ekip mi olmalı?", "Çoğu işletme için evet. Instagram'dan gelen kişi yavaş ya da kendi dilinde olmayan bir siteye düşerse mesaj atmadan çıkar. Web siteniz yoksa kurulumu paket fiyatının içindedir ve hesaplarla birlikte planlanır."),
        ),
    },
}
