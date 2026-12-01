"""Extra copy for the Turkish hub pages (/rehber/, /sektorler/, /hizmet-bolgeleri/): a short guide to the
section and its questions, so the list pages say something of their own (the Nov 2026 site audit counted
100–155 words on them). Blocks: ("h2" | "p", text) or ("ul", [items]). Never mention search-engine work."""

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
            ("p", "Rehberlerde reklam bütçesiyle ajans ücretinin farkını, aylık raporda hangi rakamları görmeniz gerektiğini ve hangi vaatlerin uyarı işareti olduğunu bulacaksınız. Fiyatlar ve platform kuralları değiştikçe rehberleri güncelliyoruz."),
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
            ("Hangi sektörlerle çalışıyorsunuz?", "Özel ders öğretmenleri, matematik ve fizik öğretmenleri, e-ticaret markaları, klinikler ve profesyonel hizmetler için ayrı sayfalarımız var. Bunların dışındaki işletmelerle de talep olduğu sürece çalışıyoruz."),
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
}
