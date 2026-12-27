"""Followers are the only number of a package (owner, 2026-12-27): likes and comments come along with them, usually in
similar numbers, and nothing counts them. validate.counted finds the sentences that give them a number, as a ratio or a
total. REFUSED holds the kinds of sentence the pages had before, ALLOWED what they still say."""
from unittest import mock

from django.test import SimpleTestCase

from .content import PLATFORMS, UI, ui_for
from .plan import for_page
from .promo import PROMO
from .validate import COUNTED, check, check_promo, counted

# "In similar numbers", as the package cards of each language put it.
SIMILAR = {
    "en": "similar numbers", "tr": "benzer sayılarda", "de": "ähnlicher zahl", "fr": "nombre comparable", "es": "cantidades parecidas",
    "it": "numero simile", "nl": "vergelijkbare aantallen", "da": "samme antal", "no": "samme antall", "sv": "samma antal",
    "pl": "podobnej liczbie", "ro": "număr asemănător", "ru": "похожем количестве", "uk": "подібній кількості", "ar": "بأعداد مقاربة",
    "az": "oxşar sayda",
}

REFUSED = {
    "en": ["Each package brings {likes} likes.", "2–3 likes for every new follower", "two or three likes from each new subscriber",
           "Each of them leaves two or three likes.", "Likes: 2-3 per new follower", "about one comment for every 10 new followers",
           "one comment per ten new subscribers", "One in ten new followers writes something.", "Roughly one in 10 leaves a comment.",
           "Every tenth new follower comments.", "typically 2,000–12,000 likes", "between 2,000 and 12,000 likes",
           "from 8,000 to 48,000 with Pro Influencer", "100–400 comments a month", "400 to 1,600 comments", "Likes: typically 3,000–9,000 a month",
           "10,000–15,000 likes from the same people", "about 5,000 likes a month", "300 comments per package",
           "Starter Creator brings around 5,000 likes.", "one like for every new follower", "One new subscriber in 10 comments."],
    "tr": ["her yeni takipçi için 2–3 beğeni", "yeni takipçi başına 2–3", "Her biri genellikle iki üç beğeni bırakır.",
           "her 10 yeni takipçiden bir yorum", "Yaklaşık onda biri bir şey yazar.", "on yeni takipçiye bir yorum düşer",
           "2.000 ile 12.000 beğeni eder", "100–400 yorum", "ayda 5.000 beğeni", "Yaklaşık her 10 kişiden biri yorum yapar.",
           "Beğeni: genellikle 2.000–12.000", "Starter Creator ile 5.000 beğeni", "iki ya da üç beğeni", "100 ile 400 arası yorum gelir"],
    "de": ["2–3 Likes pro neuem Follower", "zwei bis drei Likes", "etwa ein Kommentar pro 10 neuen Followern",
           "etwa einer von 10 schreibt einen Kommentar", "Jeder zehnte neue Follower kommentiert.", "2.000 bis 12.000 Likes",
           "zwischen 100 und 400 Kommentaren", "5.000 Likes im Monat", "2–3 pro neuem Follower", "einen pro 10 neuen Followern"],
    "fr": ["2 à 3 likes par nouvel abonné", "deux ou trois likes", "un commentaire pour 10 nouveaux abonnés",
           "environ un sur dix écrit un commentaire", "2 000 à 12 000 likes", "entre 100 et 400 commentaires", "5 000 likes par mois",
           "En général, un nouvel abonné sur 10 commente."],
    "es": ["2–3 likes por cada seguidor nuevo", "dos o tres likes", "un comentario por cada 10 seguidores nuevos",
           "uno de cada 10 escribe un comentario", "de 2.000 a 12.000 likes", "entre 100 y 400 comentarios", "5.000 likes al mes",
           "2–3 me gusta por cada seguidor nuevo"],
    "it": ["2–3 like per ogni nuovo follower", "due o tre like", "un commento ogni 10 nuovi follower", "circa uno su 10 scrive un commento",
           "da 2.000 a 12.000 like", "tra 100 e 400 commenti", "5.000 like al mese", "Di solito commenta un nuovo follower su 10."],
    "nl": ["2–3 likes per nieuwe volger", "twee of drie likes", "ongeveer één reactie per 10 nieuwe volgers",
           "ongeveer één op de 10 schrijft een reactie", "2.000 tot 12.000 likes", "tussen 100 en 400 reacties", "5.000 likes per maand"],
    "da": ["2–3 likes pr. ny følger", "to eller tre likes", "cirka én kommentar pr. 10 nye følgere", "cirka hver tiende kommenterer",
           "2.000 til 12.000 likes", "mellem 100 og 400 kommentarer", "5.000 likes om måneden"],
    "no": ["2–3 likes per ny følger", "to eller tre likes", "omtrent én kommentar per 10 nye følgere", "omtrent én av 10 kommenterer",
           "2000–12 000 likes", "mellom 100 og 400 kommentarer", "5000 likes i måneden"],
    "sv": ["2–3 likes per ny följare", "två eller tre likes", "ungefär en kommentar per 10 nya följare", "ungefär var tionde skriver en kommentar",
           "2 000–12 000 likes", "mellan 100 och 400 kommentarer", "5 000 likes i månaden"],
    "pl": ["2–3 polubienia na każdego nowego obserwującego", "dwa lub trzy polubienia", "mniej więcej jeden komentarz na 10 nowych obserwujących",
           "mniej więcej co dziesiąty pisze komentarz", "2000–12 000 polubień", "od 100 do 400 komentarzy", "5000 polubień miesięcznie",
           "dwa-trzy lajki"],
    "ro": ["2–3 like-uri de la fiecare urmăritor nou", "două sau trei like-uri", "cam un comentariu la fiecare 10 urmăritori noi",
           "cam unul din 10 scrie un comentariu", "2.000–12.000 de like-uri", "între 100 și 400 de comentarii", "5.000 de like-uri pe lună"],
    "ru": ["2–3 лайка на каждого нового подписчика", "два-три лайка", "примерно один комментарий на каждые 10 новых подписчиков",
           "примерно каждый десятый пишет комментарий", "2000–12 000 лайков", "от 100 до 400 комментариев", "5000 лайков в месяц",
           "Обычно комментирует каждый десятый новый подписчик."],
    "uk": ["2–3 лайки на кожного нового підписника", "два чи три лайки", "приблизно один коментар на кожні 10 нових підписників",
           "приблизно кожен десятий пише коментар", "2000–12 000 лайків", "від 100 до 400 коментарів", "5000 лайків на місяць",
           "Зазвичай коментує один із 10 нових підписників."],
    "ar": ["2–3 إعجابات لكل متابع جديد", "إعجابين أو ثلاثة", "نحو تعليق واحد لكل 10 متابعين جدد", "يعلّق نحو واحد من كل 10",
           "من 2000 إلى 12000 إعجاب", "بين 100 و400 تعليق", "5000 إعجاب شهريًا"],
    "az": ["hər yeni izləyiciyə 2–3 bəyənmə", "yeni izləyici başına 2–3", "iki-üç bəyənmə", "təxminən hər 10 yeni izləyicidən bir şərh",
           "təxminən hər 10 nəfərdən biri şərh yazır", "2.000–12.000 bəyənmə", "ayda 100–400 şərh", "ayda 5.000 bəyənmə"],
}
# The same ideas in words no page has had so far: a share of the new followers, "of ten one writes", a multiple of the followers.
REWORDED = {
    "en": ["About 10% of the new followers leave a comment.", "For every ten people who follow, one writes something.",
           "You get roughly twice as many likes as followers.", "That is three likes per follower."],
    "tr": ["Yeni takipçilerin yüzde 10'u yorum yazar.", "Takip eden her on kişiden biri yorum yazar.", "Takipçi sayısının iki katı beğeni alırsınız.",
           "Bir ayda 3.000 ile 9.000 arasında beğeni gelir."],
    "de": ["Etwa 10 % der neuen Follower schreiben einen Kommentar.", "Von zehn Followern schreibt einer einen Kommentar.",
           "Sie bekommen etwa doppelt so viele Likes wie Follower.", "Jeder Follower lässt zwei, drei Likes da."],
    "fr": ["Environ 10 % des nouveaux abonnés écrivent un commentaire.", "Sur dix abonnés, un écrit un commentaire.",
           "Vous recevez environ deux fois plus de likes que d'abonnés."],
    "es": ["Alrededor del 10 % de los seguidores nuevos escribe un comentario.", "De diez seguidores, uno escribe un comentario.",
           "Recibes más o menos el doble de likes que de seguidores."],
    "it": ["Circa il 10% dei nuovi follower scrive un commento.", "Su dieci follower uno scrive un commento.", "Ricevi circa il doppio dei like rispetto ai follower."],
    "nl": ["Ongeveer 10% van de nieuwe volgers schrijft een reactie.", "Van tien volgers schrijft er één een reactie.",
           "U krijgt ongeveer twee keer zoveel likes als volgers."],
    "da": ["Cirka 10 % af de nye følgere skriver en kommentar.", "Ud af ti følgere skriver én en kommentar.", "Du får cirka dobbelt så mange likes som følgere."],
    "no": ["Omtrent 10 % av de nye følgerne skriver en kommentar.", "Av ti følgere skriver én en kommentar.", "Du får omtrent dobbelt så mange likes som følgere."],
    "sv": ["Ungefär 10 % av de nya följarna skriver en kommentar.", "Av tio följare skriver en en kommentar.", "Du får ungefär dubbelt så många likes som följare."],
    "pl": ["Około 10% nowych obserwujących pisze komentarz.", "Na dziesięciu obserwujących jeden pisze komentarz.",
           "Dostajesz mniej więcej dwa razy więcej polubień niż obserwujących."],
    "ro": ["Cam 10% dintre urmăritorii noi scriu un comentariu.", "Din zece urmăritori, unul scrie un comentariu.",
           "Primești cam de două ori mai multe like-uri decât urmăritori."],
    "ru": ["Около 10% новых подписчиков пишут комментарий.", "Из десяти подписчиков один оставляет комментарий.", "Лайков будет примерно вдвое больше, чем подписчиков.",
           "Вы получите в два раза больше лайков, чем подписчиков."],
    "uk": ["Близько 10% нових підписників пишуть коментар.", "Із десяти підписників один залишає коментар.", "Ви отримаєте вдвічі більше лайків, ніж підписників."],
    "ar": ["نحو 10% من المتابعين الجدد يكتبون تعليقًا.", "من كل عشرة متابعين يكتب واحد تعليقًا.", "تحصل على ضعف عدد الإعجابات مقارنةً بالمتابعين."],
    "az": ["Yeni izləyicilərin 10 faizi şərh yazır.", "Hər on izləyicidən biri şərh yazır.", "İzləyici sayının iki qatı bəyənmə alırsınız."],
}
ALLOWED = {
    "en": ["Rising Influencer typically brings about twice as many followers, and likes and comments come with them.", "It's normal when a few percent of the followers like a post.",
           "Likes and comments come along with the followers, usually in similar numbers.", "Likes in similar numbers, from the same people",
           "Ten thousand likes on a post from an account with 800 followers is a red flag.",
           "A video with 5,000 likes and 900 views is the easiest fake to spot.",
           "A post that jumps from 40 to 4,000 likes in ten minutes doesn't look popular; it looks bought.", "buy 1000 instagram likes",
           "1000 instagram likes and 50 comments", "A comment can be up to 2,200 characters long.",
           "Accounts that write 180 to 200 comments a day get action blocked.", "The limit is about 60 comments an hour.",
           "One in ten accounts is a bot.", "Typically 1,000–4,000 new followers a month, with likes and comments in similar numbers.",
           "An account with 1,000 followers often gets 20 to 50 likes on a good post.", "Two thousand likes on nine hundred views can't be true.",
           "We don't sell packs of 100, 250 and 500 likes.", "Reply to the first two or three comments.",
           "roughly 2 to 8 cents per follower, with the likes and comments included",
           "Starter Creator: $79.99 a month, typically 1,000–4,000 real followers with likes and comments included.",
           "Is there a price per 1,000 likes?", "One comment in ten minutes is normal."],
    "tr": ["Çoğu hesapta takipçilerin yüzde birkaçının beğenmesi normaldir.", "Haftada iki üç kez paylaşın.", "İlk on yoruma siz cevap verin.",
           "Takipçilerle birlikte, genelde benzer sayılarda beğeni ve yorum da gelir.", "Takipçilerle birlikte benzer sayılarda beğeni",
           "On dakikada 40'tan 4.000 beğeniye fırlayan bir gönderi popüler görünmez.", "5.000 beğenisi ve 900 izlenmesi olan bir video",
           "1000 instagram beğeni satın al", "genellikle ayda 1.000–4.000 gerçek takipçi, beğeni ve yorumlarıyla",
           "Yorum en fazla 2.200 karakter olabilir.", "On dakikada bir yorum yazın.", "Her 10 hesaptan biri bottur."],
    "de": ["Posten Sie zwei- bis dreimal pro Woche.", "Antworten Sie selbst auf die ersten zehn Kommentare.",
           "Mit den Followern kommen auch Likes und Kommentare, meist in ähnlicher Zahl.",
           "Ein Beitrag, der in zehn Minuten von 40 auf 4.000 Likes springt, wirkt gekauft.",
           "10.000 Likes auf einem Beitrag eines Kontos mit 800 Followern", "1000 Instagram Likes kaufen",
           "typischerweise 1.000–4.000 neue Follower im Monat mit Likes und Kommentaren", "Eines von zehn Konten ist ein Bot."],
    "fr": ["Publiez deux ou trois fois par semaine.", "Répondez vous-même aux dix premiers commentaires.",
           "Avec les abonnés viennent aussi des likes et des commentaires, en général en nombre comparable.",
           "Une publication qui passe de 40 à 4 000 likes en dix minutes n'a pas l'air populaire.", "acheter 1000 likes instagram",
           "en général 1 000 à 4 000 nouveaux abonnés par mois, avec des likes et des commentaires"],
    "es": ["Publica dos o tres veces por semana.", "Responde tú a los diez primeros comentarios.",
           "Junto con los seguidores llegan también likes y comentarios, por lo general en cantidades parecidas.",
           "Una publicación que salta de 40 a 4.000 likes en diez minutos no parece popular.", "comprar 1000 likes instagram",
           "normalmente 1.000–4.000 seguidores nuevos al mes, con likes y comentarios"],
    "it": ["Pubblica due o tre volte a settimana.", "Rispondi tu ai primi dieci commenti.",
           "Insieme ai follower arrivano anche like e commenti, di solito in numero simile.",
           "Un post che passa da 40 a 4.000 like in dieci minuti non sembra popolare.", "comprare 1000 like instagram",
           "di solito 1.000–4.000 nuovi follower al mese, con like e commenti"],
    "nl": ["Post twee of drie keer per week.", "Beantwoord de eerste tien reacties zelf.",
           "Met de volgers komen ook likes en reacties, meestal in vergelijkbare aantallen.",
           "Een post die in tien minuten van 40 naar 4.000 likes springt", "1000 instagram likes kopen",
           "meestal 1.000–4.000 nieuwe volgers per maand met likes en reacties"],
    "da": ["Slå op to-tre gange om ugen.", "Svar selv på de første ti kommentarer.",
           "Sammen med følgerne kommer der også likes og kommentarer, som regel i nogenlunde samme antal.",
           "Et opslag, der springer fra 40 til 4.000 likes på ti minutter", "køb 1000 instagram likes"],
    "no": ["Legg ut to-tre ganger i uken.", "Svar selv på de ti første kommentarene.",
           "Sammen med følgerne kommer det også likes og kommentarer, vanligvis i omtrent samme antall.",
           "Et innlegg som hopper fra 40 til 4000 likes på ti minutter", "kjøp 1000 likes instagram"],
    "sv": ["Lägg ut två-tre gånger i veckan.", "Svara själv på de första tio kommentarerna.",
           "Med följarna kommer också likes och kommentarer, oftast i ungefär samma antal.",
           "Ett inlägg som hoppar från 40 till 4 000 likes på tio minuter", "köp 1000 likes instagram"],
    "pl": ["Publikuj dwa-trzy razy w tygodniu.", "Na pierwsze dziesięć komentarzy odpowiedz osobiście.",
           "Razem z obserwującymi przychodzą też polubienia i komentarze, zwykle w podobnej liczbie.",
           "Post, który w dziesięć minut skacze z 40 do 4000 polubień", "kup 1000 polubień na instagramie"],
    "ro": ["Postează de două-trei ori pe săptămână.", "Răspunde personal la primele zece comentarii.",
           "Odată cu urmăritorii vin și like-uri și comentarii, de obicei în număr asemănător.",
           "O postare care sare de la 40 la 4.000 de like-uri în zece minute", "cumpără 1000 like-uri instagram"],
    "ru": ["Публикуйте два-три раза в неделю.", "На первые десять комментариев отвечайте сами.",
           "Вместе с подписчиками приходят лайки и комментарии, обычно примерно в том же количестве.",
           "Пост, который за десять минут подскочил с 40 до 4000 лайков", "купить 1000 лайков инстаграм"],
    "uk": ["Публікуйте два-три рази на тиждень.", "На перші десять коментарів відповідайте самі.",
           "Разом із підписниками приходять лайки й коментарі, зазвичай приблизно в такій самій кількості.",
           "Пост, який за десять хвилин стрибає з 40 до 4000 лайків", "купити 1000 лайків інстаграм"],
    "ar": ["انشر مرتين أو ثلاث مرات في الأسبوع.", "أجب عن أول عشرة تعليقات بنفسك.",
           "مع المتابعين تأتي أيضًا الإعجابات والتعليقات، وعادةً بأعداد مماثلة.",
           "المنشور الذي يقفز من 40 إلى 4000 إعجاب في عشر دقائق لا يبدو رائجًا", "شراء 1000 إعجاب انستقرام",
           "عادةً من 1000 إلى 4000 متابع جديد مع الإعجابات والتعليقات"],
    "az": ["Həftədə iki-üç dəfə paylaşın.", "İlk on şərhə özünüz cavab verin.",
           "İzləyicilərlə birlikdə, adətən oxşar sayda bəyənmə və şərh də gəlir.",
           "On dəqiqəyə 40-dan 4.000 bəyənməyə sıçrayan paylaşım populyar görünmür", "1000 instagram bəyənmə almaq"],
}


class OnlyFollowersHaveANumberTests(SimpleTestCase):
    def test_a_number_of_likes_or_comments_is_refused(self):
        for cases in (REFUSED, REWORDED):
            self.assertEqual(set(cases), set(UI))
            for code, sentences in cases.items():
                for sentence in sentences:
                    with self.subTest(code=code, sentence=sentence):
                        self.assertTrue(counted(code, sentence))

    def test_facts_searches_and_similar_numbers_pass(self):
        self.assertEqual(set(ALLOWED), set(COUNTED))
        for code, sentences in ALLOWED.items():
            for sentence in sentences:
                with self.subTest(code=code, sentence=sentence):
                    self.assertEqual(counted(code, sentence), [])

    def test_every_package_card_says_similar_numbers_and_names_none(self):
        for code in UI:
            for platform in PLATFORMS:
                for card in for_page(code, ui_for(code, platform)):
                    with self.subTest(code=code, platform=platform, plan=card["key"]):
                        said = [line for line in card["items"] if SIMILAR[code] in line.lower()]
                        self.assertEqual(len(said), 2, card["items"])   # one line for the likes, one for the comments
                        self.assertNotRegex(" ".join(said), r"\d")

    def test_both_copy_checks_use_the_rule(self):
        def refused(problems):
            return [p for p in problems if "only followers have one" in p]

        self.assertEqual(refused(check("en") + check_promo("en")), [])
        with mock.patch.dict(UI["en"], estimate_note="A month typically brings 2,000–12,000 likes."):
            self.assertEqual(len(refused(check("en"))), 1)
        with mock.patch.dict(PROMO["en"]["instagram"], lede="A month brings 2–3 likes for every new follower."):
            self.assertEqual(len(refused(check_promo("en"))), 1)
