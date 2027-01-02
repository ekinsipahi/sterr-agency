"""The day the text of a page last changed, for the pages that got new text after 23 December 2026. The sitemaps
read it before their own rules (`_lastmod` in apps/core/views.py). Add a page only when a sentence on it really changed that
day: a date that moves without a new text teaches Google to ignore it."""

# First step. Only pages that never left Google are listed: the others came back that day and carry google.REOPENED_ON anyway.
FIRST = """
    /en/instagram-followers/instagram-growth-agency/ /rehber/dijital-pazarlama-ajansi-fiyatlari/
""".split()

# Second and third step. The 81 city pages of an agency service where only a sentence they all share changed are not listed.
SECOND = """
    /ar/mushahadat-story-instagram/ /ar/mutabieen-instagram/australia/ /ar/mutabieen-instagram/europe/
    /ar/mutabieen-instagram/uae/ /ar/mutabieen-instagram/uk/ /ar/mutabieen-instagram/usa/
    /ar/mutabieen-tiktok/ziyadat-mushahadat-tiktok/ /da/instagram-folgere/flere-visninger-pa-reels/
    /da/instagram-folgere/hvordan-kober-man-instagram-likes/ /da/tiktok-folgere/hvordan-kober-man-tiktok-likes/
    /de/instagram-follower/australia/ /de/instagram-follower/europe/ /de/instagram-follower/uae/
    /de/instagram-follower/uk/ /de/instagram-follower/usa/ /de/instagram-follower/wie-kauft-man-instagram-likes/
    /de/instagram-follower/wie-viel-zahlt-instagram-fuer-views/ /de/instagram-reels-views-kaufen/
    /de/instagram-story-views-kaufen/ /de/tiktok-follower/follower-kaufen-sinnvoll/
    /de/tiktok-follower/mehr-tiktok-views-bekommen/ /de/tiktok-follower/wie-kauft-man-tiktok-likes/
    /dijital-pazarlama-ajansi/ /dijital-pazarlama-ajansi/adiyaman/ /dijital-pazarlama-ajansi/ankara/
    /dijital-pazarlama-ajansi/antalya/ /dijital-pazarlama-ajansi/denizli/ /dijital-pazarlama-ajansi/hatay/
    /dijital-pazarlama-ajansi/istanbul/ /dijital-pazarlama-ajansi/izmir/ /dijital-pazarlama-ajansi/kayseri/
    /dijital-pazarlama-ajansi/kocaeli/ /dijital-pazarlama-ajansi/konya/ /dijital-pazarlama-ajansi/sakarya/
    /dijital-pazarlama-uzmani/ /dijital-pazarlama-uzmani/mersin/ /en/guides/digital-marketing-agency-pricing/
    /en/guides/social-media-agency-contract/ /en/guides/social-media-agency-pricing/
    /en/guides/what-does-a-digital-marketing-agency-do/ /en/guides/what-is-a-digital-marketing-specialist/
    /en/guides/what-is-a-social-media-agency/ /en/influencer-agency/
    /en/influencer-agency/what-does-an-influencer-agency-do/ /en/instagram-followers/australia/
    /en/instagram-followers/europe/ /en/instagram-followers/how-much-does-instagram-pay-for-views/
    /en/instagram-followers/pricing/ /en/instagram-followers/should-you-buy-instagram-followers/
    /en/instagram-followers/uae/ /en/instagram-followers/uk/ /en/instagram-followers/usa/
    /en/tiktok-followers/pricing/ /en/tiktok-followers/should-you-buy-tiktok-followers/ /en/tiktok-video-views/
    /en/youtube-views-packages/ /es/paquetes-visualizaciones-instagram/ /es/seguidores-instagram/australia/
    /es/seguidores-instagram/como-conseguir-mas-visualizaciones-reels/ /es/seguidores-instagram/europe/
    /es/seguidores-instagram/uae/ /es/seguidores-instagram/uk/ /es/seguidores-instagram/usa/
    /es/seguidores-tiktok/cuanto-paga-tiktok-por-visualizaciones/ /es/visualizaciones-historias-instagram/
    /fr/abonnes-tiktok/acheter-des-abonnes-risques/ /influencer-ajansi/ /instagram-hikaye-izlenme/
    /instagram-izlenme-paketleri/ /instagram-takipci/australia/ /instagram-takipci/europe/
    /instagram-takipci/instagram-izlenme-basina-para-oduyor-mu/ /instagram-takipci/uae/ /instagram-takipci/uk/
    /instagram-takipci/usa/ /it/follower-tiktok/come-avere-piu-visualizzazioni-tiktok/
    /it/follower-tiktok/come-comprare-like-tiktok/ /it/visualizzazioni-reel-instagram/
    /it/visualizzazioni-storie-tiktok/ /it/visualizzazioni-video-tiktok/ /nl/instagram-volgers/australia/
    /nl/instagram-volgers/europe/ /nl/instagram-volgers/uae/ /nl/instagram-volgers/uk/ /nl/instagram-volgers/usa/
    /nl/tiktok-volgers/meer-tiktok-views-krijgen/ /no/instagram-folgere/er-det-trygt-a-kjope/
    /no/instagram-story-visninger/ /no/tiktok-folgere/hvordan-kjope-tiktok-likes/
    /pl/obserwujacy-instagram/australia/ /pl/obserwujacy-instagram/czy-warto-kupowac/
    /pl/obserwujacy-instagram/europe/ /pl/obserwujacy-instagram/jak-zdobyc-wiecej-wyswietlen-rolek/
    /pl/obserwujacy-instagram/uae/ /pl/obserwujacy-instagram/usa/ /pl/obserwujacy-tiktok/czy-warto-kupowac/
    /pl/obserwujacy-tiktok/jak-kupic-polubienia-na-tiktoku/
    /pl/obserwujacy-tiktok/jak-zdobyc-wiecej-wyswietlen-na-tiktoku/ /pl/wyswietlenia-rolek-instagram/
    /rehber/dijital-pazarlama-ajansi-ne-is-yapar/ /rehber/dijital-pazarlama-uzmani-nedir/
    /rehber/sosyal-medya-ajansi-fiyatlari/ /rehber/sosyal-medya-ajansi-nedir/ /ro/pachete-vizualizari-tiktok/
    /ro/urmaritori-instagram/australia/ /ro/urmaritori-instagram/europe/ /ro/urmaritori-instagram/uae/
    /ro/urmaritori-instagram/uk/ /ro/urmaritori-instagram/usa/
    /ru/podpischiki-instagram/limit-kommentariev-instagram/
    /ru/podpischiki-instagram/skolko-platit-instagram-za-prosmotry/
    /ru/podpischiki-tiktok/kak-nabrat-prosmotry-v-tiktok/ /sektorler/ /sektorler/e-ticaret/
    /sektorler/klinik-ve-saglik/ /sektorler/matematik-ogretmenleri/ /sosyal-medya-ajansi/
    /sosyal-medya-ajansi/ankara/ /sosyal-medya-ajansi/bursa/ /sosyal-medya-ajansi/duzce/ /sosyal-medya-ajansi/izmir/
    /sosyal-medya-ajansi/kocaeli/ /sosyal-medya-ajansi/mersin/ /sosyal-medya-ajansi/samsun/
    /sosyal-medya-ajansi/usak/ /sosyal-medya-yonetimi-ajansi/ /sosyal-medya-yonetimi-ajansi/aksaray/
    /sosyal-medya-yonetimi-ajansi/ankara/ /sosyal-medya-yonetimi-ajansi/antalya/
    /sosyal-medya-yonetimi-ajansi/istanbul/ /sosyal-medya-yonetimi-ajansi/izmir/
    /sosyal-medya-yonetimi-ajansi/kayseri/ /sosyal-medya-yonetimi-ajansi/malatya/
    /sosyal-medya-yonetimi-ajansi/mersin/ /sosyal-medya-yonetimi-ajansi/sakarya/
    /sosyal-medya-yonetimi-ajansi/samsun/ /sv/tiktok-foljare/fler-visningar-pa-tiktok/
    /tiktok-takipci/tiktok-izlenme-nasil-artirilir/ /uk/pidpysnyky-instagram/australia/
    /uk/pidpysnyky-instagram/europe/ /uk/pidpysnyky-instagram/uae/ /uk/pidpysnyky-instagram/uk/
    /uk/pidpysnyky-instagram/usa/ /uk/pidpysnyky-instagram/yak-kupyty-laiky-instagram/
    /uk/pidpysnyky-instagram/yak-otrymaty-bilshe-perehliadiv-reels/
""".split()

# 26 December: the headline (H1) of these page pairs names its platform; until then Instagram and TikTok shared one.
HEADLINES = """
    /ar/instagram-fawri-am-tadriji/ /ar/mutabieen-instagram/hal-sterr-mawthuq/
    /ar/mutabieen-tiktok/hal-sterr-mawthuq/ /ar/tiktok-fawri-am-tadriji/ /az/instagram-ani-ve-tedrici/
    /az/instagram-izleyici/sterr-etibarlidirmi/ /az/tiktok-ani-ve-tedrici/ /az/tiktok-izleyici/sterr-etibarlidirmi/
    /da/instagram-folgere/er-sterr-serios/ /da/instagram-med-det-samme-eller-gradvist/
    /da/tiktok-folgere/er-sterr-serios/ /da/tiktok-med-det-samme-eller-gradvist/
    /de/instagram-follower/ist-sterr-serioes/ /de/instagram-sofort-oder-schrittweise/
    /de/tiktok-follower/ist-sterr-serioes/ /de/tiktok-sofort-oder-schrittweise/
    /en/instagram-followers/is-sterr-legit/ /en/instagram-instant-vs-gradual/ /en/tiktok-followers/is-sterr-legit/
    /en/tiktok-instant-vs-gradual/ /es/instagram-instantaneo-vs-gradual/ /es/seguidores-instagram/sterr-es-fiable/
    /es/seguidores-tiktok/sterr-es-fiable/ /es/tiktok-instantaneo-vs-gradual/
    /fr/abonnes-instagram/sterr-avis-fiable/ /fr/abonnes-tiktok/sterr-avis-fiable/
    /fr/instagram-instantane-ou-progressif/ /fr/tiktok-instantane-ou-progressif/ /instagram-aninda-mi-kademeli-mi/
    /instagram-takipci/sterr-guvenilir-mi/ /it/follower-instagram/sterr-e-affidabile/
    /it/follower-tiktok/sterr-e-affidabile/ /it/instagram-istantaneo-o-graduale/ /it/tiktok-istantaneo-o-graduale/
    /nl/instagram-direct-of-geleidelijk/ /nl/instagram-volgers/is-sterr-betrouwbaar/
    /nl/tiktok-direct-of-geleidelijk/ /nl/tiktok-volgers/is-sterr-betrouwbaar/
    /no/instagram-folgere/er-sterr-serios/ /no/instagram-umiddelbart-eller-gradvis/
    /no/tiktok-folgere/er-sterr-serios/ /no/tiktok-umiddelbart-eller-gradvis/
    /pl/instagram-natychmiast-czy-stopniowo/ /pl/obserwujacy-instagram/czy-sterr-jest-wiarygodny/
    /pl/obserwujacy-instagram/obserwujacy-bez-spadkow/ /pl/obserwujacy-tiktok/czy-sterr-jest-wiarygodny/
    /pl/obserwujacy-tiktok/obserwujacy-bez-spadkow/ /pl/tiktok-natychmiast-czy-stopniowo/
    /ro/instagram-instant-vs-treptat/ /ro/tiktok-instant-vs-treptat/ /ro/urmaritori-instagram/sterr-este-legit/
    /ro/urmaritori-tiktok/sterr-este-legit/ /ru/instagram-mgnovenno-ili-postepenno/
    /ru/podpischiki-instagram/sterr-otzyvy/ /ru/podpischiki-tiktok/sterr-otzyvy/
    /ru/tiktok-mgnovenno-ili-postepenno/ /sv/instagram-direkt-eller-gradvis/ /sv/instagram-foljare/ar-sterr-seriost/
    /sv/tiktok-direkt-eller-gradvis/ /sv/tiktok-foljare/ar-sterr-seriost/ /tiktok-aninda-mi-kademeli-mi/
    /tiktok-takipci/sterr-guvenilir-mi/ /uk/instagram-myttievo-chy-postupovo/
    /uk/pidpysnyky-instagram/chy-mozhna-doviriaty-sterr/ /uk/pidpysnyky-tiktok/chy-mozhna-doviriaty-sterr/
    /uk/tiktok-myttievo-chy-postupovo/
""".split()

# The five city pages whose own searches were written in with the third step.
CITIES = """
    /dijital-pazarlama-ajansi/bursa/ /dijital-pazarlama-ajansi/malatya/ /dijital-pazarlama-uzmani/sakarya/
    /dijital-pazarlama-uzmani/usak/ /sosyal-medya-yonetimi-ajansi/bursa/
""".split()

# 27 December: no page puts a number on likes or comments any more; they come along with the followers, usually in similar
# numbers (Terms 2a too). Found by comparing every page with the version before; where only the shared package cards
# changed, the page is not listed.
LIKES_COMMENTS = """
    /ar/baqat-instagram/ /ar/baqat-tiktok/ /ar/iejabat-fidyohat-tiktok/ /ar/iejabat-instagram-shahriya/
    /ar/iejabat-instagram/ /ar/iejabat-instagram/taslim-tadriji/ /ar/iejabat-reels-instagram/
    /ar/iejabat-tiktok-shahriya/ /ar/iejabat-tiktok/ /ar/iejabat-tiktok/taslim-tadriji/ /ar/iilanat-instagram/
    /ar/iilanat-tiktok/ /ar/mushahadat-fidyohat-tiktok/ /ar/mushahadat-reels-instagram/ /ar/mutabieen-instagram/
    /ar/mutabieen-instagram/asaar/ /ar/mutabieen-instagram/hal-shiraa-mutabieen-aman/
    /ar/mutabieen-instagram/kam-mutabie-shahriyan/ /ar/mutabieen-instagram/kayf-tashtari-iejabat-instagram/
    /ar/mutabieen-instagram/mutabieen-haqiqiyin-nashitin/ /ar/mutabieen-instagram/shiraa-1000-mutabie/
    /ar/mutabieen-instagram/shiraa-10k-mutabie/ /ar/mutabieen-instagram/shiraa-2000-mutabie/
    /ar/mutabieen-instagram/shiraa-3000-mutabie/ /ar/mutabieen-instagram/shiraa-5000-mutabie/ /ar/mutabieen-tiktok/
    /ar/mutabieen-tiktok/asaar/ /ar/mutabieen-tiktok/hal-shiraa-mutabieen-aman/
    /ar/mutabieen-tiktok/kam-mutabie-shahriyan/ /ar/mutabieen-tiktok/mutabieen-haqiqiyin-nashitin/
    /ar/mutabieen-tiktok/shiraa-1000-mutabie/ /ar/mutabieen-tiktok/shiraa-10k-mutabie/
    /ar/mutabieen-tiktok/shiraa-2000-mutabie/ /ar/mutabieen-tiktok/shiraa-3000-mutabie/
    /ar/mutabieen-tiktok/shiraa-5000-mutabie/ /ar/taliqat-instagram-mukhassasa/ /ar/taliqat-instagram/
    /ar/taliqat-tiktok-mukhassasa/ /ar/taliqat-tiktok/ /aylik-instagram-begeni/ /aylik-tiktok-begeni/
    /az/ayliq-instagram-beyenme/ /az/ayliq-tiktok-beyenme/ /az/instagram-beyenme-paketleri/
    /az/instagram-beyenme-paketleri/tedrici-catdirilma/ /az/instagram-izleyici/
    /az/instagram-izleyici/1000-izleyici-al/ /az/instagram-izleyici/10k-izleyici-al/
    /az/instagram-izleyici/2000-izleyici-al/ /az/instagram-izleyici/3000-izleyici-al/
    /az/instagram-izleyici/5000-izleyici-al/ /az/instagram-izleyici/almaq-tehlukesizdirmi/
    /az/instagram-izleyici/ayda-nece-izleyici/ /az/instagram-izleyici/instagram-beyenme-nece-alinir/
    /az/instagram-izleyici/qiymetler/ /az/instagram-izleyici/real-aktiv-izleyici/ /az/instagram-paketleri/
    /az/instagram-reels-baxis/ /az/instagram-reels-beyenme/ /az/instagram-serh-paketleri/
    /az/tiktok-beyenme-paketleri/ /az/tiktok-beyenme-paketleri/tedrici-catdirilma/ /az/tiktok-izleyici/
    /az/tiktok-izleyici/1000-izleyici-al/ /az/tiktok-izleyici/10k-izleyici-al/ /az/tiktok-izleyici/2000-izleyici-al/
    /az/tiktok-izleyici/3000-izleyici-al/ /az/tiktok-izleyici/5000-izleyici-al/
    /az/tiktok-izleyici/almaq-tehlukesizdirmi/ /az/tiktok-izleyici/ayda-nece-izleyici/
    /az/tiktok-izleyici/qiymetler/ /az/tiktok-izleyici/real-aktiv-izleyici/ /az/tiktok-paketleri/
    /az/tiktok-serh-paketleri/ /az/tiktok-video-baxis/ /az/tiktok-video-beyenme/ /az/xususi-instagram-serhleri/
    /az/xususi-tiktok-serhleri/ /da/instagram-folgere/ /da/instagram-folgere/aegte-aktive-folgere/
    /da/instagram-folgere/hvor-hurtigt-vokse/ /da/instagram-folgere/kob-1000-instagram-folgere/
    /da/instagram-folgere/kob-10k-instagram-folgere/ /da/instagram-folgere/kob-2000-instagram-folgere/
    /da/instagram-folgere/kob-3000-instagram-folgere/ /da/instagram-folgere/kob-5000-instagram-folgere/
    /da/instagram-folgere/priser/ /da/instagram-kommentarer-pakker/ /da/instagram-likes-pakker/
    /da/instagram-likes-pakker/gradvis-levering/ /da/instagram-pakker/ /da/likes-pa-instagram-reels/
    /da/likes-pa-tiktok-videoer/ /da/manedlige-instagram-likes/ /da/manedlige-tiktok-likes/
    /da/personlige-instagram-kommentarer/ /da/personlige-tiktok-kommentarer/ /da/tiktok-folgere/
    /da/tiktok-folgere/aegte-aktive-folgere/ /da/tiktok-folgere/hvor-hurtigt-vokse/
    /da/tiktok-folgere/kob-1000-tiktok-folgere/ /da/tiktok-folgere/kob-10k-tiktok-folgere/
    /da/tiktok-folgere/kob-2000-tiktok-folgere/ /da/tiktok-folgere/kob-3000-tiktok-folgere/
    /da/tiktok-folgere/kob-5000-tiktok-folgere/ /da/tiktok-folgere/priser/ /da/tiktok-kommentarer-pakker/
    /da/tiktok-likes-pakker/ /da/tiktok-likes-pakker/gradvis-levering/ /da/tiktok-pakker/
    /de/individuelle-instagram-kommentare/ /de/individuelle-tiktok-kommentare/ /de/instagram-follower/
    /de/instagram-follower/1000-instagram-follower-kaufen/ /de/instagram-follower/10k-instagram-follower-kaufen/
    /de/instagram-follower/2000-instagram-follower-kaufen/ /de/instagram-follower/3000-instagram-follower-kaufen/
    /de/instagram-follower/5000-instagram-follower-kaufen/ /de/instagram-follower/echte-aktive-follower/
    /de/instagram-follower/preise/ /de/instagram-follower/wie-schnell-wachsen/ /de/instagram-kommentare-kaufen/
    /de/instagram-likes-kaufen/ /de/instagram-likes-kaufen/schrittweise-lieferung/ /de/instagram-likes-monatlich/
    /de/instagram-pakete/ /de/instagram-reels-likes-kaufen/ /de/instagram-werbung/ /de/tiktok-follower/
    /de/tiktok-follower/1000-tiktok-follower-kaufen/ /de/tiktok-follower/10k-tiktok-follower-kaufen/
    /de/tiktok-follower/2000-tiktok-follower-kaufen/ /de/tiktok-follower/3000-tiktok-follower-kaufen/
    /de/tiktok-follower/5000-tiktok-follower-kaufen/ /de/tiktok-follower/echte-aktive-follower/
    /de/tiktok-follower/preise/ /de/tiktok-follower/wie-schnell-wachsen/ /de/tiktok-kommentare-kaufen/
    /de/tiktok-likes-kaufen/ /de/tiktok-likes-kaufen/schrittweise-lieferung/ /de/tiktok-likes-monatlich/
    /de/tiktok-pakete/ /de/tiktok-video-likes-kaufen/ /de/tiktok-werbung/ /en/custom-instagram-comments/
    /en/custom-tiktok-comments/ /en/influencer-agency/do-small-creators-need-an-agency/
    /en/instagram-comments-packages/ /en/instagram-followers/ /en/instagram-followers/buy-1000-instagram-followers/
    /en/instagram-followers/buy-10k-instagram-followers/ /en/instagram-followers/buy-2000-instagram-followers/
    /en/instagram-followers/buy-3000-instagram-followers/ /en/instagram-followers/buy-5000-instagram-followers/
    /en/instagram-followers/how-fast-can-you-grow/ /en/instagram-followers/how-to-buy-instagram-likes/
    /en/instagram-followers/real-active-followers/ /en/instagram-likes-packages/
    /en/instagram-likes-packages/gradual-delivery/ /en/instagram-packages/ /en/instagram-promotion/
    /en/instagram-reels-likes/ /en/monthly-instagram-likes/ /en/monthly-tiktok-likes/ /en/tiktok-comments-packages/
    /en/tiktok-followers/ /en/tiktok-followers/buy-1000-tiktok-followers/
    /en/tiktok-followers/buy-10k-tiktok-followers/ /en/tiktok-followers/buy-2000-tiktok-followers/
    /en/tiktok-followers/buy-3000-tiktok-followers/ /en/tiktok-followers/buy-5000-tiktok-followers/
    /en/tiktok-followers/how-fast-can-you-grow/ /en/tiktok-followers/real-active-followers/
    /en/tiktok-likes-packages/ /en/tiktok-likes-packages/gradual-delivery/ /en/tiktok-packages/
    /en/tiktok-promotion/ /en/tiktok-video-likes/ /en/youtube-comments-packages/ /en/youtube-likes-packages/
    /en/youtube-packages/ /en/youtube-shorts-views/ /en/youtube-subscribers/
    /en/youtube-subscribers/buy-1000-youtube-subscribers/ /en/youtube-subscribers/buy-10k-youtube-subscribers/
    /en/youtube-subscribers/pricing/ /en/youtube-subscribers/real-active-subscribers/
    /es/comentarios-personalizados-instagram/ /es/comentarios-personalizados-tiktok/ /es/likes-instagram-mensuales/
    /es/likes-para-reels-instagram/ /es/likes-para-videos-tiktok/ /es/likes-tiktok-mensuales/
    /es/paquetes-comentarios-instagram/ /es/paquetes-comentarios-tiktok/ /es/paquetes-instagram/
    /es/paquetes-likes-instagram/ /es/paquetes-likes-instagram/entrega-gradual/ /es/paquetes-likes-tiktok/
    /es/paquetes-likes-tiktok/entrega-gradual/ /es/paquetes-tiktok/ /es/publicidad-instagram/ /es/publicidad-tiktok/
    /es/seguidores-instagram/ /es/seguidores-instagram/comprar-1000-seguidores-instagram/
    /es/seguidores-instagram/comprar-10k-seguidores-instagram/
    /es/seguidores-instagram/comprar-2000-seguidores-instagram/
    /es/seguidores-instagram/comprar-3000-seguidores-instagram/
    /es/seguidores-instagram/comprar-5000-seguidores-instagram/
    /es/seguidores-instagram/comprar-seguidores-es-seguro/ /es/seguidores-instagram/cuantos-al-mes/
    /es/seguidores-instagram/precios/ /es/seguidores-instagram/seguidores-reales-activos/ /es/seguidores-tiktok/
    /es/seguidores-tiktok/comprar-1000-seguidores-tiktok/ /es/seguidores-tiktok/comprar-10k-seguidores-tiktok/
    /es/seguidores-tiktok/comprar-2000-seguidores-tiktok/ /es/seguidores-tiktok/comprar-3000-seguidores-tiktok/
    /es/seguidores-tiktok/comprar-5000-seguidores-tiktok/ /es/seguidores-tiktok/comprar-seguidores-es-seguro/
    /es/seguidores-tiktok/cuantos-al-mes/ /es/seguidores-tiktok/precios/
    /es/seguidores-tiktok/seguidores-reales-activos/ /fr/abonnes-instagram/
    /fr/abonnes-instagram/acheter-1000-abonnes-instagram/ /fr/abonnes-instagram/acheter-10k-abonnes-instagram/
    /fr/abonnes-instagram/acheter-2000-abonnes-instagram/ /fr/abonnes-instagram/acheter-3000-abonnes-instagram/
    /fr/abonnes-instagram/acheter-5000-abonnes-instagram/ /fr/abonnes-instagram/combien-par-mois/
    /fr/abonnes-instagram/tarifs/ /fr/abonnes-instagram/vrais-abonnes-actifs/ /fr/abonnes-tiktok/
    /fr/abonnes-tiktok/acheter-1000-abonnes-tiktok/ /fr/abonnes-tiktok/acheter-10k-abonnes-tiktok/
    /fr/abonnes-tiktok/acheter-2000-abonnes-tiktok/ /fr/abonnes-tiktok/acheter-3000-abonnes-tiktok/
    /fr/abonnes-tiktok/acheter-5000-abonnes-tiktok/ /fr/abonnes-tiktok/combien-par-mois/ /fr/abonnes-tiktok/tarifs/
    /fr/abonnes-tiktok/vrais-abonnes-actifs/ /fr/acheter-commentaires-instagram/ /fr/acheter-commentaires-tiktok/
    /fr/acheter-likes-instagram/ /fr/acheter-likes-instagram/livraison-progressive/ /fr/acheter-likes-tiktok/
    /fr/acheter-likes-tiktok/livraison-progressive/ /fr/commentaires-instagram-personnalises/
    /fr/commentaires-tiktok-personnalises/ /fr/likes-instagram-mensuels/ /fr/likes-reels-instagram/
    /fr/likes-tiktok-mensuels/ /fr/likes-videos-tiktok/ /fr/packs-instagram/ /fr/packs-tiktok/
    /fr/publicite-instagram/ /fr/publicite-tiktok/ /influencer-ajansi/kucuk-influencer-ajansa-ihtiyac/
    /instagram-begeni-paketleri/ /instagram-begeni-paketleri/kademeli-teslimat/ /instagram-paketleri/
    /instagram-reels-begeni/ /instagram-reels-izlenme/ /instagram-reklam/ /instagram-takipci/
    /instagram-takipci/1000-takipci-satin-al/ /instagram-takipci/10k-takipci-satin-al/
    /instagram-takipci/2000-takipci-satin-al/ /instagram-takipci/3000-takipci-satin-al/
    /instagram-takipci/5000-takipci-satin-al/ /instagram-takipci/ayda-kac-takipci/ /instagram-takipci/fiyat/
    /instagram-takipci/gercek-aktif-takipci/ /instagram-takipci/instagram-begeni-nasil-satin-alinir/
    /instagram-yorum-paketleri/ /it/commenti-personalizzati-instagram/ /it/commenti-personalizzati-tiktok/
    /it/comprare-commenti-instagram/ /it/comprare-commenti-tiktok/ /it/comprare-like-instagram/
    /it/comprare-like-instagram/consegna-graduale/ /it/comprare-like-tiktok/
    /it/comprare-like-tiktok/consegna-graduale/ /it/follower-instagram/
    /it/follower-instagram/comprare-1000-follower-instagram/ /it/follower-instagram/comprare-10k-follower-instagram/
    /it/follower-instagram/comprare-2000-follower-instagram/
    /it/follower-instagram/comprare-3000-follower-instagram/
    /it/follower-instagram/comprare-5000-follower-instagram/ /it/follower-instagram/comprare-follower-conviene/
    /it/follower-instagram/follower-reali-attivi/ /it/follower-instagram/prezzi/
    /it/follower-instagram/quanti-al-mese/ /it/follower-tiktok/ /it/follower-tiktok/comprare-1000-follower-tiktok/
    /it/follower-tiktok/comprare-10k-follower-tiktok/ /it/follower-tiktok/comprare-2000-follower-tiktok/
    /it/follower-tiktok/comprare-3000-follower-tiktok/ /it/follower-tiktok/comprare-5000-follower-tiktok/
    /it/follower-tiktok/comprare-follower-conviene/ /it/follower-tiktok/follower-reali-attivi/
    /it/follower-tiktok/prezzi/ /it/follower-tiktok/quanti-al-mese/ /it/like-instagram-mensili/
    /it/like-reel-instagram/ /it/like-tiktok-mensili/ /it/like-video-tiktok/ /it/pacchetti-instagram/
    /it/pacchetti-tiktok/ /it/pubblicita-tiktok/ /it/sponsorizzare-instagram/ /kullanim-kosullari/
    /nl/instagram-adverteren/ /nl/instagram-likes-kopen/ /nl/instagram-likes-kopen/geleidelijke-levering/
    /nl/instagram-pakketten/ /nl/instagram-reacties-kopen/ /nl/instagram-reacties-op-maat/
    /nl/instagram-reels-likes-kopen/ /nl/instagram-volgers/ /nl/instagram-volgers/1000-instagram-volgers-kopen/
    /nl/instagram-volgers/10k-instagram-volgers-kopen/ /nl/instagram-volgers/2000-instagram-volgers-kopen/
    /nl/instagram-volgers/3000-instagram-volgers-kopen/ /nl/instagram-volgers/5000-instagram-volgers-kopen/
    /nl/instagram-volgers/echte-actieve-volgers/ /nl/instagram-volgers/hoe-snel-groeien/
    /nl/instagram-volgers/prijzen/ /nl/maandelijkse-instagram-likes/ /nl/maandelijkse-tiktok-likes/
    /nl/tiktok-adverteren/ /nl/tiktok-likes-kopen/ /nl/tiktok-likes-kopen/geleidelijke-levering/
    /nl/tiktok-pakketten/ /nl/tiktok-reacties-kopen/ /nl/tiktok-reacties-op-maat/ /nl/tiktok-video-likes-kopen/
    /nl/tiktok-volgers/ /nl/tiktok-volgers/1000-tiktok-volgers-kopen/ /nl/tiktok-volgers/10k-tiktok-volgers-kopen/
    /nl/tiktok-volgers/2000-tiktok-volgers-kopen/ /nl/tiktok-volgers/3000-tiktok-volgers-kopen/
    /nl/tiktok-volgers/5000-tiktok-volgers-kopen/ /nl/tiktok-volgers/echte-actieve-volgers/
    /nl/tiktok-volgers/hoe-snel-groeien/ /nl/tiktok-volgers/prijzen/ /no/instagram-folgere/
    /no/instagram-folgere/ekte-aktive-folgere/ /no/instagram-folgere/hvor-raskt-vokse/
    /no/instagram-folgere/kjop-1000-instagram-folgere/ /no/instagram-folgere/kjop-10k-instagram-folgere/
    /no/instagram-folgere/kjop-2000-instagram-folgere/ /no/instagram-folgere/kjop-3000-instagram-folgere/
    /no/instagram-folgere/kjop-5000-instagram-folgere/ /no/instagram-folgere/priser/ /no/instagram-pakker/
    /no/kjop-instagram-kommentarer/ /no/kjop-instagram-likes/ /no/kjop-instagram-likes/gradvis-levering/
    /no/kjop-tiktok-kommentarer/ /no/kjop-tiktok-likes/ /no/kjop-tiktok-likes/gradvis-levering/
    /no/likes-pa-instagram-reels/ /no/likes-pa-tiktok-videoer/ /no/manedlige-instagram-likes/
    /no/manedlige-tiktok-likes/ /no/tiktok-folgere/ /no/tiktok-folgere/ekte-aktive-folgere/
    /no/tiktok-folgere/hvor-raskt-vokse/ /no/tiktok-folgere/kjop-1000-tiktok-folgere/
    /no/tiktok-folgere/kjop-10k-tiktok-folgere/ /no/tiktok-folgere/kjop-2000-tiktok-folgere/
    /no/tiktok-folgere/kjop-3000-tiktok-folgere/ /no/tiktok-folgere/kjop-5000-tiktok-folgere/
    /no/tiktok-folgere/priser/ /no/tiktok-pakker/ /no/tilpassede-instagram-kommentarer/
    /no/tilpassede-tiktok-kommentarer/ /ozel-instagram-yorum/ /ozel-tiktok-yorum/ /pl/komentarze-instagram/
    /pl/komentarze-tiktok/ /pl/miesieczne-polubienia-instagram/ /pl/miesieczne-polubienia-tiktok/
    /pl/obserwujacy-instagram/ /pl/obserwujacy-instagram/cennik/ /pl/obserwujacy-instagram/ilu-miesiecznie/
    /pl/obserwujacy-instagram/kup-1000-obserwujacych/ /pl/obserwujacy-instagram/kup-10k-obserwujacych/
    /pl/obserwujacy-instagram/kup-2000-obserwujacych/ /pl/obserwujacy-instagram/kup-3000-obserwujacych/
    /pl/obserwujacy-instagram/kup-5000-obserwujacych/ /pl/obserwujacy-instagram/prawdziwi-aktywni-obserwujacy/
    /pl/obserwujacy-instagram/uk/ /pl/obserwujacy-tiktok/ /pl/obserwujacy-tiktok/cennik/
    /pl/obserwujacy-tiktok/ilu-miesiecznie/ /pl/obserwujacy-tiktok/kup-1000-obserwujacych/
    /pl/obserwujacy-tiktok/kup-10k-obserwujacych/ /pl/obserwujacy-tiktok/kup-2000-obserwujacych/
    /pl/obserwujacy-tiktok/kup-3000-obserwujacych/ /pl/obserwujacy-tiktok/kup-5000-obserwujacych/
    /pl/obserwujacy-tiktok/prawdziwi-aktywni-obserwujacy/ /pl/pakiety-instagram/ /pl/pakiety-tiktok/
    /pl/polubienia-filmy-tiktok/ /pl/polubienia-instagram/ /pl/polubienia-instagram/stopniowa-dostawa/
    /pl/polubienia-rolki-instagram/ /pl/polubienia-tiktok/ /pl/polubienia-tiktok/stopniowa-dostawa/
    /pl/reklama-na-instagramie/ /pl/reklama-na-tiktoku/ /pl/wlasne-komentarze-instagram/
    /pl/wlasne-komentarze-tiktok/ /ro/comentarii-personalizate-instagram/ /ro/comentarii-personalizate-tiktok/
    /ro/like-uri-instagram-lunare/ /ro/like-uri-reels-instagram/ /ro/like-uri-tiktok-lunare/
    /ro/like-uri-videoclipuri-tiktok/ /ro/pachete-comentarii-instagram/ /ro/pachete-comentarii-tiktok/
    /ro/pachete-instagram/ /ro/pachete-like-uri-instagram/ /ro/pachete-like-uri-instagram/livrare-treptata/
    /ro/pachete-like-uri-tiktok/ /ro/pachete-like-uri-tiktok/livrare-treptata/ /ro/pachete-tiktok/
    /ro/promovare-instagram/ /ro/promovare-tiktok/ /ro/urmaritori-instagram/ /ro/urmaritori-instagram/cati-pe-luna/
    /ro/urmaritori-instagram/cumpara-1000-urmaritori-instagram/
    /ro/urmaritori-instagram/cumpara-10k-urmaritori-instagram/
    /ro/urmaritori-instagram/cumpara-2000-urmaritori-instagram/
    /ro/urmaritori-instagram/cumpara-3000-urmaritori-instagram/
    /ro/urmaritori-instagram/cumpara-5000-urmaritori-instagram/ /ro/urmaritori-instagram/preturi/
    /ro/urmaritori-instagram/urmaritori-reali-activi/ /ro/urmaritori-tiktok/ /ro/urmaritori-tiktok/cati-pe-luna/
    /ro/urmaritori-tiktok/cumpara-1000-urmaritori-tiktok/ /ro/urmaritori-tiktok/cumpara-10k-urmaritori-tiktok/
    /ro/urmaritori-tiktok/cumpara-2000-urmaritori-tiktok/ /ro/urmaritori-tiktok/cumpara-3000-urmaritori-tiktok/
    /ro/urmaritori-tiktok/cumpara-5000-urmaritori-tiktok/ /ro/urmaritori-tiktok/preturi/
    /ro/urmaritori-tiktok/urmaritori-reali-activi/ /ru/kupit-kommentarii-instagram/ /ru/kupit-kommentarii-tiktok/
    /ru/kupit-layki-instagram/ /ru/kupit-layki-instagram/postepennaya-dostavka/ /ru/kupit-layki-tiktok/
    /ru/kupit-layki-tiktok/postepennaya-dostavka/ /ru/layki-instagram-ezhemesyachno/ /ru/layki-na-reels-instagram/
    /ru/layki-na-video-tiktok/ /ru/layki-tiktok-ezhemesyachno/ /ru/pakety-instagram/ /ru/pakety-tiktok/
    /ru/podpischiki-instagram/ /ru/podpischiki-instagram/ceny/ /ru/podpischiki-instagram/kupit-1000-podpischikov/
    /ru/podpischiki-instagram/kupit-10k-podpischikov/ /ru/podpischiki-instagram/kupit-2000-podpischikov/
    /ru/podpischiki-instagram/kupit-3000-podpischikov/ /ru/podpischiki-instagram/kupit-5000-podpischikov/
    /ru/podpischiki-instagram/skolko-v-mesyac/ /ru/podpischiki-instagram/zhivye-aktivnye-podpischiki/
    /ru/podpischiki-tiktok/ /ru/podpischiki-tiktok/ceny/ /ru/podpischiki-tiktok/kupit-1000-podpischikov/
    /ru/podpischiki-tiktok/kupit-10k-podpischikov/ /ru/podpischiki-tiktok/kupit-2000-podpischikov/
    /ru/podpischiki-tiktok/kupit-3000-podpischikov/ /ru/podpischiki-tiktok/kupit-5000-podpischikov/
    /ru/podpischiki-tiktok/skolko-v-mesyac/ /ru/podpischiki-tiktok/zhivye-aktivnye-podpischiki/
    /ru/reklama-v-instagram/ /ru/reklama-v-tiktok/ /ru/unikalnye-kommentarii-instagram/
    /ru/unikalnye-kommentarii-tiktok/ /sv/annonsera-pa-instagram/ /sv/annonsera-pa-tiktok/
    /sv/anpassade-instagram-kommentarer/ /sv/anpassade-tiktok-kommentarer/ /sv/instagram-foljare/
    /sv/instagram-foljare/akta-aktiva-foljare/ /sv/instagram-foljare/hur-snabbt-vaxa/
    /sv/instagram-foljare/kopa-1000-instagram-foljare/ /sv/instagram-foljare/kopa-10k-instagram-foljare/
    /sv/instagram-foljare/kopa-2000-instagram-foljare/ /sv/instagram-foljare/kopa-3000-instagram-foljare/
    /sv/instagram-foljare/kopa-5000-instagram-foljare/ /sv/instagram-foljare/priser/ /sv/instagram-likes-pa-reels/
    /sv/instagram-likes-varje-manad/ /sv/instagram-paket/ /sv/kopa-instagram-kommentarer/ /sv/kopa-instagram-likes/
    /sv/kopa-instagram-likes/gradvis-leverans/ /sv/kopa-tiktok-kommentarer/ /sv/kopa-tiktok-likes/
    /sv/kopa-tiktok-likes/gradvis-leverans/ /sv/tiktok-foljare/ /sv/tiktok-foljare/akta-aktiva-foljare/
    /sv/tiktok-foljare/hur-snabbt-vaxa/ /sv/tiktok-foljare/kopa-1000-tiktok-foljare/
    /sv/tiktok-foljare/kopa-10k-tiktok-foljare/ /sv/tiktok-foljare/kopa-2000-tiktok-foljare/
    /sv/tiktok-foljare/kopa-3000-tiktok-foljare/ /sv/tiktok-foljare/kopa-5000-tiktok-foljare/
    /sv/tiktok-foljare/priser/ /sv/tiktok-likes-pa-videor/ /sv/tiktok-likes-varje-manad/ /sv/tiktok-paket/
    /tiktok-begeni-paketleri/ /tiktok-begeni-paketleri/kademeli-teslimat/ /tiktok-paketleri/ /tiktok-reklam/
    /tiktok-takipci/ /tiktok-takipci/1000-takipci-satin-al/ /tiktok-takipci/10k-takipci-satin-al/
    /tiktok-takipci/2000-takipci-satin-al/ /tiktok-takipci/3000-takipci-satin-al/
    /tiktok-takipci/5000-takipci-satin-al/ /tiktok-takipci/ayda-kac-takipci/ /tiktok-takipci/fiyat/
    /tiktok-takipci/gercek-aktif-takipci/ /tiktok-takipci/satin-almak-guvenli-mi/ /tiktok-video-begeni/
    /tiktok-video-izlenme/ /tiktok-yorum-paketleri/ /uk/instagram-pakety/ /uk/komentari-instagram-na-zamovlennia/
    /uk/komentari-tiktok-na-zamovlennia/ /uk/kupyty-komentari-instagram/ /uk/kupyty-komentari-tiktok/
    /uk/kupyty-laiky-instagram/ /uk/kupyty-laiky-instagram/postupova-dostavka/ /uk/kupyty-laiky-tiktok/
    /uk/kupyty-laiky-tiktok/postupova-dostavka/ /uk/laiky-instagram-shchomisiatsia/ /uk/laiky-na-reels-instagram/
    /uk/laiky-na-video-tiktok/ /uk/laiky-tiktok-shchomisiatsia/ /uk/pidpysnyky-instagram/
    /uk/pidpysnyky-instagram/kupyty-1000-pidpysnykiv/ /uk/pidpysnyky-instagram/kupyty-10k-pidpysnykiv/
    /uk/pidpysnyky-instagram/kupyty-2000-pidpysnykiv/ /uk/pidpysnyky-instagram/kupyty-3000-pidpysnykiv/
    /uk/pidpysnyky-instagram/kupyty-5000-pidpysnykiv/ /uk/pidpysnyky-instagram/skilky-na-misyats/
    /uk/pidpysnyky-instagram/tsiny/ /uk/pidpysnyky-instagram/zhyvi-aktyvni-pidpysnyky/ /uk/pidpysnyky-tiktok/
    /uk/pidpysnyky-tiktok/kupyty-1000-pidpysnykiv/ /uk/pidpysnyky-tiktok/kupyty-10k-pidpysnykiv/
    /uk/pidpysnyky-tiktok/kupyty-2000-pidpysnykiv/ /uk/pidpysnyky-tiktok/kupyty-3000-pidpysnykiv/
    /uk/pidpysnyky-tiktok/kupyty-5000-pidpysnykiv/ /uk/pidpysnyky-tiktok/skilky-na-misyats/
    /uk/pidpysnyky-tiktok/tsiny/ /uk/pidpysnyky-tiktok/zhyvi-aktyvni-pidpysnyky/ /uk/reklama-v-instagram/
    /uk/reklama-v-tiktok/ /uk/tiktok-pakety/
""".split()

# 2 January 2027: what people type when they look for a low price, for real followers and for comments, each on the page about it.
CHEAP_AND_REAL = """
    /en/instagram-comments-packages/ /en/instagram-followers/pricing/ /en/instagram-followers/real-active-followers/
    /en/tiktok-comments-packages/ /en/tiktok-followers/pricing/ /instagram-takipci/ /instagram-takipci/fiyat/
    /instagram-takipci/gercek-aktif-takipci/
""".split()

WRITTEN_ON = {**dict.fromkeys(FIRST, "2026-12-24"), **dict.fromkeys([*SECOND, *CITIES], "2026-12-25"), **dict.fromkeys(HEADLINES, "2026-12-26"),
              **dict.fromkeys(LIKES_COMMENTS, "2026-12-27"), **dict.fromkeys(CHEAP_AND_REAL, "2027-01-02")}
