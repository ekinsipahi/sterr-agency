"""Copy for the Turkish hub pages.

- /rehber/, /sektorler/, /hizmet-bolgeleri/: a short guide to the section and its questions, so the list pages
  say something of their own (the Nov 2026 site audit counted 100–155 words on them).
- The four service pages, by service slug: what the service includes ("cards"), how we work ("blocks"), what
  changes in the cities people search it for ("cities": slug, name, text) and the questions. Until 2026-12-22
  this was only on the city pages; they left Google (apps/core/google.py) and their searches moved here. Write
  about a city only when there is something to say about it; never list cities.

Blocks: ("h2" | "p", text) or ("ul", [items]). Never mention search-engine work, never promise a reply time."""

HUBS = {
    "guides": {
        "blocks": (
            ("h2", "Bu rehberler kimin için?"),
            ("p", "İlk kez bir ajansla çalışacak işletme sahipleri için yazdık. Bir ajansın gerçekte ne yaptığını, fiyatların neden bu kadar farklı olduğunu ve sözleşmeye neyin girmesi gerektiğini teklif almadan önce bilirseniz, doğru soruları sorar ve gereksiz ödemeden kaçınırsınız."),
            ("h2", "Nereden başlamalı?"),
            ("ul", (
                "Ajansın ne iş yaptığını merak ediyorsanız: dijital pazarlama ajansı ne iş yapar ve sosyal medya ajansı nedir rehberleri.",
                "Bütçe planlıyorsanız: sosyal medya ajansı fiyatları ve dijital pazarlama ajansı fiyatları rehberleri.",
                "Teklif elinizdeyse: sosyal medya ajans sözleşmesi rehberindeki maddeleri tek tek kontrol edin.",
            )),
            ("p", "Rehberlerde reklam bütçesiyle ajans ücretinin farkını, aylık raporda hangi rakamları görmeniz gerektiğini ve imzadan önce neleri sormanız gerektiğini bulacaksınız. Fiyatlar ve platform kuralları değiştikçe rehberleri güncelliyoruz."),
        ),
        "faqs": (
            ("Bir ajansla çalışmadan önce ne sormalıyım?", "Hesabınızla kimin ilgileneceğini, aylık raporda hangi rakamları göreceğinizi, reklam bütçesinin ajans ücretine dahil olup olmadığını ve sözleşmenin nasıl sona erdiğini sorun. Bunlara net cevap veremeyen ajans, çalışmaya başladıktan sonra da net olmaz."),
            ("Ajans fiyatları neden bu kadar farklı?", "Fiyatı ajansın üstlendiği iş belirler: sadece paylaşım mı yapılıyor, yoksa reklam yönetimi ve içerik üretimi de var mı? Ekibin deneyimi ve raporlamanın düzeyi de fiyatı değiştirir. Aynı fiyata çok farklı işler satılabilir; teklifleri kapsamına göre karşılaştırın."),
            ("Sorum rehberlerde yoksa ne yapmalıyım?", "Bize WhatsApp'tan ya da başvuru formundan yazın. Sık gelen soruları yeni rehberlere dönüştürüyoruz."),
        ),
    },
    "sectors": {
        "blocks": (
            ("h2", "Her sektörde müşteri farklı bir yoldan gelir"),
            ("p", "Özel ders veren bir öğretmenle bir e-ticaret markasının müşterisi aynı yoldan gelmez. Veli öğretmeni tavsiye ve yorumlarla seçer; e-ticaret müşterisi ürünü görür, fiyatı karşılaştırır ve hemen almak ister; klinik hastası önce güven arar. Bu yüzden her sektörde ayrı bir sistem kuruyoruz: hangi platformda görüneceğiniz, ne tür içerik üreteceğiniz ve gelen talebi nasıl karşılayacağınız sektöre göre değişir."),
            ("h2", "Sektörünüz listede yoksa"),
            ("p", "Listede olmayan bir alandaysanız da çalışabiliriz. Belirleyici olan sektör değil, talep: insanlar sunduğunuz hizmeti arıyorsa onlara ulaşmanın bir yolu vardır. İlk görüşmede pazarınıza ve rakiplerinize bakıp size uygun olup olmadığımızı açıkça söyleriz."),
        ),
        "faqs": (
            ("Hangi sektörlerle çalışıyorsunuz?", "Bu sayfada en iyi tanıdıklarımızı anlattık: özel ders, matematik ve fizik öğretmenleri, e-ticaret markaları, klinikler ve profesyonel hizmetler. Bunların dışındaki işletmelerle de talep olduğu sürece çalışıyoruz."),
            ("Sağlık gibi kurallı sektörlerde reklam yapılabiliyor mu?", "Evet, kurallara uygun şekilde. Sağlık alanında reklam dili sınırlıdır; vaat içeren ifadeler kullanmadan, bilgilendirici içerikle güven oluşturuyoruz."),
            ("Sonuçları ne zaman görürüm?", "Reklam kampanyaları ilk haftalarda veri üretmeye başlar; içerik ve sosyal medya tarafı birkaç ayda birikir. Her ayın sonunda neyin işe yaradığını gösteren bir rapor alırsınız."),
        ),
    },
    "regions": {
        "blocks": (
            ("h2", "81 ilde nasıl çalışıyoruz?"),
            ("p", "Strateji görüşmeleri, reklam yönetimi ve raporlama online yürür; hangi ilde olduğunuz hizmetin kalitesini değiştirmez. Fotoğraf ve video çekimi gereken işlerde ekibimiz işletmenize gelir."),
            ("p", "Yerel bir işletme için konum her şeydir. Reklamlarınızı ilinizdeki, gerekirse ilçenizdeki insanlara gösteririz; içerikte de bölgenizin dilini ve yerlerini kullanırız. Aşağıdan ilinizi seçerek o ile özel sayfayı görebilirsiniz."),
        ),
        "faqs": (
            ("İlimde ofisiniz yoksa nasıl çalışacağız?", "Görüşmeler online yapılır, raporları her ay paylaşırız ve WhatsApp'tan her zaman ulaşabilirsiniz. Çekim gereken durumlarda ekibimiz işletmenize gelir."),
            ("Reklamlarım sadece benim ilimde mi gösterilir?", "Siz nasıl isterseniz. Yerel bir işletmeyseniz reklamları ilinize, hatta belirli ilçelere sınırlarız; Türkiye geneline satış yapıyorsanız hedefi genişletiriz."),
            ("Fiyatlar ile göre değişir mi?", "Ajans ücretimiz ilden ile değişmez. Reklam bütçesi ise rekabete göre değişir: büyük şehirlerde aynı sonuç için genellikle daha fazla bütçe gerekir."),
        ),
    },
    "dijital-pazarlama-ajansi": {
        "cards": (
            ("Google ve Meta reklamları", "Hizmetinizi o anda arayan ya da almaya yakın duran kişiye ulaşan kampanyalar. Çalışmayan reklamı kapatır, bütçeyi çalışana kaydırırız."),
            ("Başvuru akışı", "Reklamdan gelen kişi önce birkaç kısa soruyu yanıtlar. Yalnızca fiyat soranla gerçekten almak isteyeni burada ayırırız."),
            ("İçerik üretimi", "Video, fotoğraf ve metin. İvme paketinden itibaren ekibimiz ayda bir gün işletmenize gelir ve çeker."),
            ("Yapay zekâda görünürlük", "Müşteriniz artık ChatGPT'ye de soruyor. Markanızı ve ne yaptığınızı internette açık ve tutarlı anlatan içerikler hazırlarız."),
            ("Aylık rapor", "Harcanan her liranın kaç görüşmeye ve satışa dönüştüğünü görürsünüz."),
        ),
        "blocks": (
            ("h2", "Reklam, içerik ve mesajlar neden aynı ekipte?"),
            ("p", "Reklamı birine, sosyal medyayı başkasına, web sitesini üçüncü kişiye verdiğinizde sonuçtan kimse sorumlu olmaz. Reklamcı talep getirdiğini, içerikçi paylaşımı yaptığını söyler, telefon yine çalmaz. Dijital pazarlama ajansı olarak üçünü aynı ekipte topluyoruz: reklamda hangi cümle çalışıyorsa içerik de onu anlatıyor, gelen mesaj da aynı yerden cevaplanıyor. Reklam, sosyal medya ve içerik işini tek sistemde yürüten böyle bir ekibe entegre pazarlama ajansı da denir."),
            ("h2", "İlk görüşmede üç soru sorarız"),
            ("ul", (
                "Müşteriniz sizi nerede arıyor: Google'da mı, Instagram'da mı, haritada mı?",
                "Sizi rakibinizden ayıran ne? Tek cümleyle söyleyemiyorsanız önce onu buluruz.",
                "Bir müşteri size ne kazandırıyor? Reklam bütçesi bu cevaba göre belirlenir.",
            )),
            ("p", "Üçüncü soru en önemlisi. Bir müşteriden 2.000 ₺ kazanan işletmeyle 50.000 ₺ kazanan işletme aynı reklamı aynı bütçeyle veremez. Hesap tutmuyorsa bunu başlamadan söyleriz."),
            ("h2", "Dijital pazarlama ajansı ücretini ne belirler?"),
            ("p", "Paketlerimiz aylık 38.499 ₺'den başlar, ödeme ayın başında alınır. Fiyatı yönetilen kanal sayısı, üretilen içerik miktarı ve reklamın kapsamı belirler; hangi ilde olduğunuz değiştirmez. Reklam bütçesi ayrıdır ve doğrudan Google'a ya da Meta'ya ödenir. Bir dijital reklam ajansı size tek bir rakam söylüyorsa, reklam bütçesinin bunun içinde olup olmadığını sorun."),
        ),
        "cities_title": "Dijital pazarlamada şehir neyi değiştirir?",
        "cities": (
            ("istanbul", "İstanbul", "İstanbul'da bir dijital pazarlama ajansından ilk isteyeceğiniz şey, bütçeyi bütün şehre dağıtmaması olmalı. Tıklamanın en pahalı olduğu şehir burası. İşletmenizin bulunduğu yakadan ve müşterinin gerçekten gelebileceği ilçelerden başlarız. Online satıyorsanız şehir değil, ürün hedeflenir."),
            ("antalya", "Antalya", "Antalya'da talep mevsime göre iner çıkar. Turizme çalışıyorsanız dijital pazarlama sezon başlamadan başlamalı, anlatım da İngilizce, Almanca ya da Rusça olmalı. Yıl boyu şehirde yaşayanlara satıyorsanız plan bambaşkadır."),
        ),
        "faqs": (
            ("Ajansla çalışmak için ofisinize gelmem gerekiyor mu?", "Hayır. Görüşmeler ve raporlar online yürür, çekim gerektiğinde ekibimiz işletmenize gelir. Türkiye'nin 81 ilinde böyle çalışıyoruz."),
            ("Sonucu ne zaman görürüm?", "Reklamda ilk nitelikli talepler genellikle ilk haftalarda gelir. İçerik ve marka tarafı daha yavaştır, etkisini 3–6 ayda gösterir. Bu yüzden ikisini birlikte yürütürüz."),
            ("Hangi sektörlerle çalışıyorsunuz?", "En iyi bildiğimiz alanlar özel ders öğretmenleri, e-ticaret markaları, klinikler ve profesyonel hizmetler; her birinde nasıl çalıştığımızı sektörler sayfamızda anlatıyoruz. Talebin ölçülebildiği her işle çalışabiliriz; size uygun değilsek baştan söyleriz."),
            ("Reklam hesapları kimin adına açılır?", "Sizin. Hesaplar ve içindeki veriler, çalışmayı bıraksak da sizde kalır. Hangi internet reklam ajansı ile çalışırsanız çalışın, bunu baştan yazılı isteyin."),
            ("Google reklam ajansı mı aramalıyım, dijital pazarlama ajansı mı?", "Siteniz, içeriğiniz ve gelen talebe cevap verecek biri hazırsa yalnızca reklamı yöneten bir ekip yetebilir. Reklama tıklayan aradığını bulamıyor ya da mesajı cevapsız kalıyorsa sorun reklamda değildir; o zaman reklamı, içeriği ve başvuru akışını birlikte kuran bir ekip gerekir. Biz Google Ads ve Meta reklamlarını bu bütünün içinde yönetiyoruz."),
        ),
    },
    "sosyal-medya-ajansi": {
        "cards": (
            ("İçerik planı", "Müşterinizin neye tepki verdiğine bakar, ayın içerik planını ona göre çıkarırız."),
            ("Çekim ve kurgu", "Reels, TikTok videoları, ürün ve hizmet çekimleri. İçeriğiniz yoksa biz üretiriz."),
            ("Instagram, TikTok ve Facebook reklamları", "Konuma, ilgi alanına ve davranışa göre doğru kişiye ulaşan kampanyalar."),
            ("Mesaj ve yorumlar", "Gelen soruları marka dilinizle cevaplar, satın almak isteyeni size yönlendiririz."),
            ("Marka dili", "Sizi rakibinizden ayıran net bir mesaj ve onu taşıyan görsel dil."),
            ("Aylık rapor", "Raporun başında erişim değil, kaç mesaj, kaç randevu ve kaç satış geldiği yazar."),
        ),
        "blocks": (
            ("h2", "Sosyal medya pazarlama ajansı ne satar, siz ne alırsınız?"),
            ("p", "Çoğu ajans paylaşım adedi satar: ayda şu kadar gönderi, bu kadar hikâye, birkaç Reels. Adet tutar ama müşteri gelmez, çünkü o gönderilerin neye hizmet ettiğini kimse sormamıştır. Biz önce satışı konuşuruz. Hangi hizmeti satmak istiyorsunuz, müşteri kararını neye bakarak veriyor, sizden önce kime soruyor? İçerik planı bu cevaplardan çıkar. Sosyal medya içerik ajansı olarak bu soruların cevabını almadan çekime başlamayız."),
            ("h2", "Takipçi mi, müşteri mi?"),
            ("p", "İkisi aynı şey değil. Birkaç yüz takipçili bir klinik her hafta randevu dolduruyor olabilir, on binlerce takipçili bir kafe boş kalabilir. Hesabınızı büyütürüz, ama hedefi takipçi sayısına değil, gelen mesaja ve randevuya koyarız."),
            ("h2", "Hangi platformdan başlamalı?"),
            ("ul", (
                "Instagram: yerel hizmetler, klinikler, yeme içme ve güzellik için ilk durak.",
                "TikTok: gösterince ilgi çeken işler için. Yeni açılmış bir hesap da keşfedilebilir.",
                "YouTube ve LinkedIn: kararı uzun süren, önce güven isteyen hizmetler için.",
            )),
            ("p", "Hepsinde birden olmak zorunda değilsiniz. Bir platformu iyi kullanan işletme, dördünde idare edenden daha çok müşteri alır. Bir sosyal medya reklamcılığı ajansı olarak da kampanyaları konuma, ilgi alanına ve davranışa göre kurarız."),
            ("h2", "Sosyal medya ajansı ücretini ne belirler?"),
            ("p", "Paketlerimiz aylık 38.499 ₺'den başlar; içerik üretimi, reklam yönetimi ve rapor bu fiyatın içindedir. Reklam bütçesi ayrıca planlanır ve doğrudan platforma ödenir. Ücret 81 ilde aynıdır."),
        ),
        "cities_title": "Sosyal medya ajansı ararken şehriniz neyi değiştirir?",
        "cities": (
            ("istanbul", "İstanbul", "Aynı akışta yüzlerce işletme var, genel paylaşımlar kaybolur. İstanbul'da insanı durduran, semti, ekibi ve yapılan gerçek işi gösteren videodur. Reklamı da bütün şehre değil, müşterinizin gelebileceği ilçelere veririz."),
            ("ankara", "Ankara", "Memur, öğrenci ve kurumsal müşteri aynı şehirde yaşar ama aynı içeriğe bakmaz. Ankara'da önce hangisine satacağınızı seçeriz; paylaşım saati, dil ve teklif ona göre belirlenir."),
            ("izmir", "İzmir", "Yazın şehrin bir bölümü Çeşme, Urla ve Foça'ya kayar. İzmir'deki yeme içme, konaklama ve etkinlik işletmelerinde içerik takvimini bu harekete göre kurarız."),
            ("mersin", "Mersin", "Liman, tarım ya da ihracat firmasının müşterisi çoğu zaman başka bir şehirde ya da ülkededir; sahildeki kafe ve klinik ise mahalleye satar. Mersin'de ikisinin sosyal medyası aynı şekilde yönetilmez."),
        ),
        "faqs": (
            ("İçerik çekimi için işletmeme gelir misiniz?", "Evet. İvme paketinden itibaren ayda bir çekim günü fiyatın içindedir; ekibimiz bunun için Türkiye'nin 81 ilinde işletmenize gelir."),
            ("Hangi platformları yönetiyorsunuz?", "Instagram, Facebook, TikTok, YouTube ve LinkedIn. Sektörünüzde en çok müşteri getiren kanaldan başlarız."),
            ("Instagram reklam ajansı ile sosyal medya ajansı arasında ne fark var?", "Instagram reklam ajansı yalnızca ücretli kampanyaları kurar; sosyal medya ajansı içeriği, mesajları ve reklamı birlikte yürütür. Meta reklam ajansı dendiğinde Facebook da işin içindedir, çünkü iki platformun reklamı aynı panelden verilir. Hangisini seçerseniz seçin, reklama tıklayan kişi önce profilinize bakar; orası boşsa tıklamaya ödediğiniz para boşa gider."),
            ("Sözleşme süresi ne kadar?", "Aylık abonelikle çalışıyoruz. Ödeme ayın başında alınır, sonuçlar her ay raporlanır."),
            ("Yalnızca takipçi istiyorum, bu hizmet bana uygun mu?", "Değil, bu hizmet müşteri getirmek içindir. Yalnızca hesabınızı büyütmek istiyorsanız Instagram ve TikTok için aylık büyüme paketlerimiz var; onlar çok daha düşük bir bütçeyle başlar."),
        ),
    },
    "sosyal-medya-yonetimi-ajansi": {
        "cards": (
            ("Aylık içerik planı", "Sektörünüze ve müşterinize göre hazırlanır, yayından önce onayınıza gelir."),
            ("Çekim ve kurgu", "Reels, hikâye ve gönderi için profesyonel üretim."),
            ("Paylaşım", "Doğru saatte, doğru biçimde, açıklaması yazılmış olarak yayına girer."),
            ("Mesaj ve yorum yönetimi", "Sorular marka dilinizle cevaplanır, satın almak isteyen size aktarılır."),
            ("Reklam yönetimi", "İyi giden gönderiyi reklamla büyütür, talep getiren kampanyalar kurarız."),
            ("Rapor ve görüşme", "Her ay neyin işe yaradığını konuşur, planı güncelleriz."),
        ),
        "blocks": (
            ("h2", "Sosyal medyayı kendiniz yönetmek neden zor?"),
            ("p", "Fikir bulmak, çekmek, kurgulamak, yazmak, paylaşmak, cevap vermek. İşletme sahibi bunu genellikle akşamları yapar ve birkaç hafta sonra bırakır. Hesap durur, sonra da sosyal medyanın işe yaramadığı düşünülür. Yönetimi devrettiğinizde sizden üç şey isteriz: planı onaylamanız, çekim günü orada olmanız ve bize işinizi anlatmanız."),
            ("h2", "Sosyal medya yönetimi nasıl yapılır? Bir ayın sırası"),
            ("ul", (
                "Plan: ay başlamadan hangi hizmetin öne çıkacağı ve hangi gün ne paylaşılacağı yazılır, onayınıza gelir.",
                "Çekim: ekip işletmenize gelir, ayın videolarını ve fotoğraflarını aynı gün çeker. Yerinde çekim İvme paketinden itibaren fiyatın içindedir.",
                "Paylaşım ve mesajlar: gönderiler takvime göre yayına girer, yorumlar ve mesajlar cevaplanır.",
                "Reklam: iyi giden gönderi, müşterinizin yaşadığı ilçelere reklamla gösterilir.",
                "Rapor: kaç mesaj, kaç randevu ve kaç satış geldiğini konuşur, sonraki ayın planını buna göre değiştiririz.",
            )),
            ("h2", "Kontrol sizde kalır"),
            ("ul", (
                "Hesapların sahibi sizsiniz; biz yetkili kullanıcı olarak çalışırız.",
                "Hiçbir gönderi onayınız olmadan yayına girmez.",
                "Çalışmayı bırakırsanız hesap, içerikler ve reklam verileri sizde kalır.",
            )),
            ("h2", "Ajans mı, içeriden biri mi?"),
            ("p", "İçeriden biri işinizi her gün görür, bu büyük bir avantajdır. Ama tek kişiden çekim, kurgu, metin, reklam ve analiz beklemek zordur; izne çıktığında hesap da durur. Günlük anları çeken bir çalışanınız varsa onunla birlikte yürütürüz: o çeker, biz planlar, kurgular ve reklamını veririz."),
            ("h2", "Büyük şehirde değilseniz"),
            ("p", "Mersin'de, Kayseri'de ya da Trabzon'da olmanız sosyal medya yönetimini zorlaştırmaz. Plan, onay ve mesajlar online yürür, çekim için ekibimiz bulunduğunuz ile gelir. Değişen içeriktir: yerel bir işletmede müşteri kendi sokağını, meydanını, tanıdığı yeri görmek ister."),
            ("h2", "Sosyal medya yönetimi fiyatını ne belirler?"),
            ("p", "Kanal sayısı, aylık içerik miktarı ve reklam kapsamı. Sosyal medya yönetimi paketleri aylık 38.499 ₺'den başlar ve bulunduğunuz ile göre değişmez."),
        ),
        "faqs": (
            ("Sosyal medya yönetimi nedir, paylaşım yapmaktan farkı ne?", "Bir işletmenin hesaplarını planı, çekimi, paylaşımı, mesajları ve raporuyla tek elden yürütmektir. Paylaşım bunun yalnızca görünen kısmıdır. Asıl iş, hangi içeriğin neden hazırlandığını bilmek ve soru soran kimseyi cevapsız bırakmamaktır."),
            ("Sosyal medya yönetimine neler dahil?", "İçerik planı, çekim ve kurgu, paylaşım, mesaj ve yorum yönetimi, reklam ve aylık rapor. İçerik adedi ve kanal sayısı pakete göre değişir."),
            ("Paylaşımları önceden görebilir miyim?", "Evet. Aylık plan yayından önce onayınıza gelir, değişiklik isteyebilirsiniz."),
            ("Daha önce kötü bir ajansla çalıştım, bu sefer neye bakmalıyım?", "Hesapların kimin adına olduğuna, içerik onayının yazılı olup olmadığına ve raporda satışla ilgili bir rakam bulunup bulunmadığına. Sosyal medya yönetimi ajansları bu üçünü sözleşmeye yazabilir; yazmak istemeyen biri ne kadar iyi anlatırsa anlatsın işi denetleyemezsiniz."),
        ),
    },
    "dijital-pazarlama-uzmani": {
        "cards": (
            ("Reklam uzmanı", "Google Ads ve Meta kampanyalarınızı kuran ve her gün takip eden kişi."),
            ("İçerik ekibi", "Metin, video ve görsel üretimi; gerekirse yerinde çekim."),
            ("Strateji", "Sektörünüze, rakiplerinize ve müşterinize bakıp yönü belirleyen kıdemli göz."),
            ("Ölçüm", "GA4 ve dönüşüm takibi. Telefonun hangi reklamdan çaldığını bilirsiniz."),
            ("Aylık rapor", "Ne çalıştı, ne çalışmadı, gelecek ay ne yapılacak."),
        ),
        "blocks": (
            ("h2", "Dijital pazarlama uzmanı mı almalısınız, ekip mi?"),
            ("p", "Cevap işin büyüklüğüne bağlı. Her gün ürün yükleyen ve sürekli kampanya yapan bir e-ticaret markasının içeride bir dijital pazarlama uzmanı olmalı. Tek şubeli bir klinikte ya da yeni açılmış bir markada ise bir kişinin maaşı, yazılımları ve öğrenme süresi genellikle dışarıdan bir ekibin aylık ücretini geçer."),
            ("h2", "Tek kişiden beklenmeyecek işler"),
            ("p", "Reklam yönetmek analiz işidir, video çekmek üretim işi, metin yazmak başka bir iş. Üçünü de iyi yapan kişi nadirdir. Bizde her işi o işin uzmanı yapar, siz tek bir proje sorumlusuyla konuşursunuz."),
            ("h2", "İçeride bir uzmanınız zaten varsa"),
            ("p", "Onun yerine geçmeyiz. Reklam hesabını birlikte kurar, çekim ve kurguyu üstlenir, stratejide ikinci göz oluruz. Zamanla bir tarafı tamamen içeri almak isterseniz hesaplar ve veriler zaten sizdedir."),
            ("h2", "Dijital pazarlama uzmanı maliyeti"),
            ("p", "İlanda gördüğünüz dijital pazarlama uzmanı maaş aralığı işin yalnızca başıdır. Bir çalışanın maliyeti maaşla bitmez: sigorta, yan haklar, reklam ve tasarım yazılımları, işe alım süresi. Paketlerimiz aylık 38.499 ₺'den başlar ve bu kalemlerin yerine tek bir bedel koyar. Reklam bütçesi iki durumda da ayrıdır."),
        ),
        "faqs": (
            ("Uzmanlarınızla doğrudan konuşabilir miyim?", "Evet. Bir proje sorumlunuz olur, ona WhatsApp'tan yazarsınız."),
            ("Hangi araçları kullanıyorsunuz?", "Google Ads, Meta Business, GA4 ve kendi yapay zekâ destekli içerik altyapımız."),
            ("Çalışmaya başlamak ne kadar sürer?", "İlk hafta pazarınıza ve rakiplerinize bakarız, kurulum birkaç hafta sürer. Takvimi ilk görüşmede netleştiririz."),
            ("Ödeme nasıl yapılıyor?", "Aylık. Paket bedeli ayın başında alınır, reklam bütçesi doğrudan platforma ödenir."),
        ),
    },
}
