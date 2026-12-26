"""The day the text of a page last changed, for the pages the searches were written on after 23 December 2026. The sitemaps
read it before their own rules (`_lastmod` in apps/core/views.py). Add a page only when a sentence on it really changed that
day: a date that moves without a new text teaches Google to ignore it."""

# First step. Only pages that never left Google are listed: the others came back that day and carry google.REOPENED_ON anyway.
FIRST = """
    /en/instagram-followers/instagram-growth-agency/ /rehber/dijital-pazarlama-ajansi-fiyatlari/
""".split()

# Second and third step. The 81 city pages of an agency service where only a sentence they all share changed are not listed.
SECOND = """
    /ar/mushahadat-story-instagram/ /ar/mutabieen-instagram/ /ar/mutabieen-instagram/australia/
    /ar/mutabieen-instagram/europe/ /ar/mutabieen-instagram/uae/ /ar/mutabieen-instagram/uk/
    /ar/mutabieen-instagram/usa/ /ar/mutabieen-tiktok/mutabieen-haqiqiyin-nashitin/
    /ar/mutabieen-tiktok/ziyadat-mushahadat-tiktok/ /aylik-instagram-begeni/
    /da/instagram-folgere/flere-visninger-pa-reels/ /da/instagram-folgere/hvordan-kober-man-instagram-likes/
    /da/instagram-folgere/kob-1000-instagram-folgere/ /da/tiktok-folgere/hvordan-kober-man-tiktok-likes/
    /da/tiktok-folgere/kob-2000-tiktok-folgere/ /de/instagram-follower/
    /de/instagram-follower/1000-instagram-follower-kaufen/ /de/instagram-follower/australia/
    /de/instagram-follower/europe/ /de/instagram-follower/uae/ /de/instagram-follower/uk/
    /de/instagram-follower/usa/ /de/instagram-follower/wie-kauft-man-instagram-likes/
    /de/instagram-follower/wie-schnell-wachsen/ /de/instagram-follower/wie-viel-zahlt-instagram-fuer-views/
    /de/instagram-kommentare-kaufen/ /de/instagram-likes-kaufen/ /de/instagram-likes-monatlich/
    /de/instagram-reels-likes-kaufen/ /de/instagram-reels-views-kaufen/ /de/instagram-story-views-kaufen/
    /de/tiktok-follower/1000-tiktok-follower-kaufen/ /de/tiktok-follower/echte-aktive-follower/
    /de/tiktok-follower/follower-kaufen-sinnvoll/ /de/tiktok-follower/mehr-tiktok-views-bekommen/
    /de/tiktok-follower/wie-kauft-man-tiktok-likes/ /de/tiktok-likes-kaufen/ /dijital-pazarlama-ajansi/
    /dijital-pazarlama-ajansi/adiyaman/ /dijital-pazarlama-ajansi/ankara/ /dijital-pazarlama-ajansi/antalya/
    /dijital-pazarlama-ajansi/denizli/ /dijital-pazarlama-ajansi/hatay/ /dijital-pazarlama-ajansi/istanbul/
    /dijital-pazarlama-ajansi/izmir/ /dijital-pazarlama-ajansi/kayseri/ /dijital-pazarlama-ajansi/kocaeli/
    /dijital-pazarlama-ajansi/konya/ /dijital-pazarlama-ajansi/sakarya/ /dijital-pazarlama-uzmani/
    /dijital-pazarlama-uzmani/mersin/ /en/guides/digital-marketing-agency-pricing/
    /en/guides/social-media-agency-contract/ /en/guides/social-media-agency-pricing/
    /en/guides/what-does-a-digital-marketing-agency-do/ /en/guides/what-is-a-digital-marketing-specialist/
    /en/guides/what-is-a-social-media-agency/ /en/influencer-agency/
    /en/influencer-agency/do-small-creators-need-an-agency/ /en/influencer-agency/what-does-an-influencer-agency-do/
    /en/instagram-comments-packages/ /en/instagram-followers/ /en/instagram-followers/australia/
    /en/instagram-followers/buy-10k-instagram-followers/ /en/instagram-followers/buy-5000-instagram-followers/
    /en/instagram-followers/europe/ /en/instagram-followers/how-much-does-instagram-pay-for-views/
    /en/instagram-followers/how-to-buy-instagram-likes/ /en/instagram-followers/pricing/
    /en/instagram-followers/real-active-followers/ /en/instagram-followers/should-you-buy-instagram-followers/
    /en/instagram-followers/uae/ /en/instagram-followers/uk/ /en/instagram-followers/usa/
    /en/instagram-likes-packages/gradual-delivery/ /en/instagram-packages/ /en/instagram-promotion/
    /en/monthly-instagram-likes/ /en/tiktok-followers/ /en/tiktok-followers/buy-5000-tiktok-followers/
    /en/tiktok-followers/pricing/ /en/tiktok-followers/real-active-followers/
    /en/tiktok-followers/should-you-buy-tiktok-followers/ /en/tiktok-likes-packages/ /en/tiktok-packages/
    /en/tiktok-promotion/ /en/tiktok-video-likes/ /en/tiktok-video-views/ /en/youtube-packages/
    /en/youtube-views-packages/ /es/likes-para-reels-instagram/ /es/paquetes-likes-instagram/
    /es/paquetes-visualizaciones-instagram/ /es/seguidores-instagram/ /es/seguidores-instagram/australia/
    /es/seguidores-instagram/como-conseguir-mas-visualizaciones-reels/
    /es/seguidores-instagram/comprar-10k-seguidores-instagram/
    /es/seguidores-instagram/comprar-seguidores-es-seguro/ /es/seguidores-instagram/europe/
    /es/seguidores-instagram/seguidores-reales-activos/ /es/seguidores-instagram/uae/ /es/seguidores-instagram/uk/
    /es/seguidores-instagram/usa/ /es/seguidores-tiktok/ /es/seguidores-tiktok/comprar-seguidores-es-seguro/
    /es/seguidores-tiktok/cuanto-paga-tiktok-por-visualizaciones/ /es/visualizaciones-historias-instagram/
    /fr/abonnes-tiktok/acheter-10k-abonnes-tiktok/ /fr/abonnes-tiktok/acheter-des-abonnes-risques/
    /fr/acheter-commentaires-instagram/ /fr/acheter-commentaires-tiktok/ /fr/likes-reels-instagram/
    /fr/likes-videos-tiktok/ /influencer-ajansi/ /instagram-hikaye-izlenme/ /instagram-izlenme-paketleri/
    /instagram-reels-izlenme/ /instagram-takipci/ /instagram-takipci/1000-takipci-satin-al/
    /instagram-takipci/10k-takipci-satin-al/ /instagram-takipci/5000-takipci-satin-al/ /instagram-takipci/australia/
    /instagram-takipci/europe/ /instagram-takipci/fiyat/ /instagram-takipci/instagram-begeni-nasil-satin-alinir/
    /instagram-takipci/instagram-izlenme-basina-para-oduyor-mu/ /instagram-takipci/uae/ /instagram-takipci/uk/
    /instagram-takipci/usa/ /instagram-yorum-paketleri/ /it/comprare-commenti-instagram/
    /it/comprare-commenti-tiktok/ /it/comprare-like-instagram/ /it/follower-instagram/comprare-follower-conviene/
    /it/follower-tiktok/ /it/follower-tiktok/come-avere-piu-visualizzazioni-tiktok/
    /it/follower-tiktok/come-comprare-like-tiktok/ /it/follower-tiktok/comprare-1000-follower-tiktok/
    /it/follower-tiktok/comprare-follower-conviene/ /it/like-instagram-mensili/ /it/like-reel-instagram/
    /it/like-tiktok-mensili/ /it/like-video-tiktok/ /it/visualizzazioni-reel-instagram/
    /it/visualizzazioni-storie-tiktok/ /it/visualizzazioni-video-tiktok/ /nl/instagram-volgers/
    /nl/instagram-volgers/australia/ /nl/instagram-volgers/europe/ /nl/instagram-volgers/uae/
    /nl/instagram-volgers/uk/ /nl/instagram-volgers/usa/ /nl/maandelijkse-tiktok-likes/
    /nl/tiktok-volgers/1000-tiktok-volgers-kopen/ /nl/tiktok-volgers/echte-actieve-volgers/
    /nl/tiktok-volgers/meer-tiktok-views-krijgen/ /no/instagram-folgere/er-det-trygt-a-kjope/
    /no/instagram-story-visninger/ /no/likes-pa-instagram-reels/ /no/tiktok-folgere/hvordan-kjope-tiktok-likes/
    /pl/komentarze-tiktok/ /pl/obserwujacy-instagram/ /pl/obserwujacy-instagram/australia/
    /pl/obserwujacy-instagram/czy-warto-kupowac/ /pl/obserwujacy-instagram/europe/
    /pl/obserwujacy-instagram/jak-zdobyc-wiecej-wyswietlen-rolek/ /pl/obserwujacy-instagram/uae/
    /pl/obserwujacy-instagram/uk/ /pl/obserwujacy-instagram/usa/ /pl/obserwujacy-tiktok/
    /pl/obserwujacy-tiktok/czy-warto-kupowac/ /pl/obserwujacy-tiktok/jak-kupic-polubienia-na-tiktoku/
    /pl/obserwujacy-tiktok/jak-zdobyc-wiecej-wyswietlen-na-tiktoku/ /pl/obserwujacy-tiktok/kup-3000-obserwujacych/
    /pl/wyswietlenia-rolek-instagram/ /rehber/dijital-pazarlama-ajansi-ne-is-yapar/
    /rehber/dijital-pazarlama-uzmani-nedir/ /rehber/sosyal-medya-ajansi-fiyatlari/
    /rehber/sosyal-medya-ajansi-nedir/ /ro/pachete-comentarii-instagram/ /ro/pachete-vizualizari-tiktok/
    /ro/urmaritori-instagram/ /ro/urmaritori-instagram/australia/ /ro/urmaritori-instagram/europe/
    /ro/urmaritori-instagram/uae/ /ro/urmaritori-instagram/uk/ /ro/urmaritori-instagram/usa/ /ro/urmaritori-tiktok/
    /ro/urmaritori-tiktok/preturi/ /ru/kupit-layki-instagram/
    /ru/podpischiki-instagram/limit-kommentariev-instagram/
    /ru/podpischiki-instagram/skolko-platit-instagram-za-prosmotry/ /ru/podpischiki-tiktok/
    /ru/podpischiki-tiktok/kak-nabrat-prosmotry-v-tiktok/ /sektorler/ /sektorler/e-ticaret/
    /sektorler/klinik-ve-saglik/ /sektorler/matematik-ogretmenleri/ /sosyal-medya-ajansi/
    /sosyal-medya-ajansi/ankara/ /sosyal-medya-ajansi/bursa/ /sosyal-medya-ajansi/duzce/ /sosyal-medya-ajansi/izmir/
    /sosyal-medya-ajansi/kocaeli/ /sosyal-medya-ajansi/mersin/ /sosyal-medya-ajansi/samsun/
    /sosyal-medya-ajansi/usak/ /sosyal-medya-yonetimi-ajansi/ /sosyal-medya-yonetimi-ajansi/aksaray/
    /sosyal-medya-yonetimi-ajansi/ankara/ /sosyal-medya-yonetimi-ajansi/antalya/
    /sosyal-medya-yonetimi-ajansi/istanbul/ /sosyal-medya-yonetimi-ajansi/izmir/
    /sosyal-medya-yonetimi-ajansi/kayseri/ /sosyal-medya-yonetimi-ajansi/malatya/
    /sosyal-medya-yonetimi-ajansi/mersin/ /sosyal-medya-yonetimi-ajansi/sakarya/
    /sosyal-medya-yonetimi-ajansi/samsun/ /sv/instagram-likes-varje-manad/ /sv/tiktok-foljare/
    /sv/tiktok-foljare/fler-visningar-pa-tiktok/ /sv/tiktok-likes-varje-manad/ /tiktok-begeni-paketleri/
    /tiktok-takipci/ /tiktok-takipci/fiyat/ /tiktok-takipci/tiktok-izlenme-nasil-artirilir/
    /uk/kupyty-laiky-instagram/ /uk/pidpysnyky-instagram/ /uk/pidpysnyky-instagram/australia/
    /uk/pidpysnyky-instagram/europe/ /uk/pidpysnyky-instagram/uae/ /uk/pidpysnyky-instagram/uk/
    /uk/pidpysnyky-instagram/usa/ /uk/pidpysnyky-instagram/yak-kupyty-laiky-instagram/
    /uk/pidpysnyky-instagram/yak-otrymaty-bilshe-perehliadiv-reels/ /uk/pidpysnyky-tiktok/
""".split()

# 26 December: the headline (H1) of these page pairs names its platform; until then Instagram and TikTok shared one.
HEADLINES = """
    /ar/baqat-instagram/ /ar/baqat-tiktok/ /ar/instagram-fawri-am-tadriji/
    /ar/mutabieen-instagram/hal-sterr-mawthuq/ /ar/mutabieen-tiktok/hal-sterr-mawthuq/
    /ar/taliqat-instagram-mukhassasa/ /ar/taliqat-tiktok-mukhassasa/ /ar/tiktok-fawri-am-tadriji/
    /az/instagram-ani-ve-tedrici/ /az/instagram-izleyici/sterr-etibarlidirmi/ /az/instagram-paketleri/
    /az/tiktok-ani-ve-tedrici/ /az/tiktok-izleyici/sterr-etibarlidirmi/ /az/tiktok-paketleri/
    /az/xususi-instagram-serhleri/ /az/xususi-tiktok-serhleri/ /da/instagram-folgere/er-sterr-serios/
    /da/instagram-med-det-samme-eller-gradvist/ /da/instagram-pakker/ /da/personlige-instagram-kommentarer/
    /da/personlige-tiktok-kommentarer/ /da/tiktok-folgere/er-sterr-serios/ /da/tiktok-med-det-samme-eller-gradvist/
    /da/tiktok-pakker/ /de/individuelle-instagram-kommentare/ /de/individuelle-tiktok-kommentare/
    /de/instagram-follower/ist-sterr-serioes/ /de/instagram-pakete/ /de/instagram-sofort-oder-schrittweise/
    /de/tiktok-follower/ist-sterr-serioes/ /de/tiktok-pakete/ /de/tiktok-sofort-oder-schrittweise/
    /en/custom-instagram-comments/ /en/custom-tiktok-comments/ /en/instagram-followers/is-sterr-legit/
    /en/instagram-instant-vs-gradual/ /en/tiktok-followers/is-sterr-legit/ /en/tiktok-instant-vs-gradual/
    /es/comentarios-personalizados-instagram/ /es/comentarios-personalizados-tiktok/
    /es/instagram-instantaneo-vs-gradual/ /es/paquetes-instagram/ /es/paquetes-tiktok/
    /es/seguidores-instagram/sterr-es-fiable/ /es/seguidores-tiktok/sterr-es-fiable/
    /es/tiktok-instantaneo-vs-gradual/ /fr/abonnes-instagram/sterr-avis-fiable/
    /fr/abonnes-tiktok/sterr-avis-fiable/ /fr/commentaires-instagram-personnalises/
    /fr/commentaires-tiktok-personnalises/ /fr/instagram-instantane-ou-progressif/ /fr/packs-instagram/
    /fr/packs-tiktok/ /fr/tiktok-instantane-ou-progressif/ /instagram-aninda-mi-kademeli-mi/
    /instagram-takipci/sterr-guvenilir-mi/ /it/commenti-personalizzati-instagram/
    /it/commenti-personalizzati-tiktok/ /it/follower-instagram/sterr-e-affidabile/
    /it/follower-tiktok/sterr-e-affidabile/ /it/instagram-istantaneo-o-graduale/ /it/pacchetti-instagram/
    /it/pacchetti-tiktok/ /it/tiktok-istantaneo-o-graduale/ /nl/instagram-direct-of-geleidelijk/
    /nl/instagram-pakketten/ /nl/instagram-reacties-op-maat/ /nl/instagram-volgers/is-sterr-betrouwbaar/
    /nl/tiktok-direct-of-geleidelijk/ /nl/tiktok-pakketten/ /nl/tiktok-reacties-op-maat/
    /nl/tiktok-volgers/is-sterr-betrouwbaar/ /no/instagram-folgere/er-sterr-serios/ /no/instagram-pakker/
    /no/instagram-umiddelbart-eller-gradvis/ /no/tiktok-folgere/er-sterr-serios/ /no/tiktok-pakker/
    /no/tiktok-umiddelbart-eller-gradvis/ /no/tilpassede-instagram-kommentarer/ /no/tilpassede-tiktok-kommentarer/
    /ozel-instagram-yorum/ /ozel-tiktok-yorum/ /pl/instagram-natychmiast-czy-stopniowo/
    /pl/obserwujacy-instagram/czy-sterr-jest-wiarygodny/ /pl/obserwujacy-instagram/ilu-miesiecznie/
    /pl/obserwujacy-instagram/obserwujacy-bez-spadkow/ /pl/obserwujacy-tiktok/czy-sterr-jest-wiarygodny/
    /pl/obserwujacy-tiktok/ilu-miesiecznie/ /pl/obserwujacy-tiktok/obserwujacy-bez-spadkow/ /pl/pakiety-instagram/
    /pl/pakiety-tiktok/ /pl/tiktok-natychmiast-czy-stopniowo/ /pl/wlasne-komentarze-instagram/
    /pl/wlasne-komentarze-tiktok/ /ro/comentarii-personalizate-instagram/ /ro/comentarii-personalizate-tiktok/
    /ro/instagram-instant-vs-treptat/ /ro/pachete-instagram/ /ro/pachete-tiktok/ /ro/tiktok-instant-vs-treptat/
    /ro/urmaritori-instagram/sterr-este-legit/ /ro/urmaritori-tiktok/sterr-este-legit/
    /ru/instagram-mgnovenno-ili-postepenno/ /ru/pakety-instagram/ /ru/pakety-tiktok/
    /ru/podpischiki-instagram/sterr-otzyvy/ /ru/podpischiki-tiktok/sterr-otzyvy/
    /ru/tiktok-mgnovenno-ili-postepenno/ /ru/unikalnye-kommentarii-instagram/ /ru/unikalnye-kommentarii-tiktok/
    /sv/anpassade-instagram-kommentarer/ /sv/anpassade-tiktok-kommentarer/ /sv/instagram-direkt-eller-gradvis/
    /sv/instagram-foljare/ar-sterr-seriost/ /sv/instagram-paket/ /sv/tiktok-direkt-eller-gradvis/
    /sv/tiktok-foljare/ar-sterr-seriost/ /sv/tiktok-paket/ /tiktok-aninda-mi-kademeli-mi/
    /tiktok-takipci/sterr-guvenilir-mi/ /uk/instagram-myttievo-chy-postupovo/ /uk/instagram-pakety/
    /uk/komentari-instagram-na-zamovlennia/ /uk/komentari-tiktok-na-zamovlennia/
    /uk/pidpysnyky-instagram/chy-mozhna-doviriaty-sterr/ /uk/pidpysnyky-instagram/skilky-na-misyats/
    /uk/pidpysnyky-tiktok/chy-mozhna-doviriaty-sterr/ /uk/pidpysnyky-tiktok/skilky-na-misyats/
    /uk/tiktok-myttievo-chy-postupovo/ /uk/tiktok-pakety/
""".split()

# The five city pages whose own searches were written in with the third step.
CITIES = """
    /dijital-pazarlama-ajansi/bursa/ /dijital-pazarlama-ajansi/malatya/ /dijital-pazarlama-uzmani/sakarya/
    /dijital-pazarlama-uzmani/usak/ /sosyal-medya-yonetimi-ajansi/bursa/
""".split()

WRITTEN_ON = {**dict.fromkeys(FIRST, "2026-12-24"), **dict.fromkeys([*SECOND, *CITIES], "2026-12-25"), **dict.fromkeys(HEADLINES, "2026-12-26")}
