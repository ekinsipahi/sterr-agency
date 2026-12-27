"""Checks a language's growth copy against the English source: same keys and shapes,
meta lengths, wording rules, and that every keyword assigned to a page appears on it.
Body sections, FAQ counts and keyword lists are each language's own: English carries
sections and questions for English-only searches that the other languages don't have.
Used by the tests and by `manage.py check_growth_copy <code>` (which only imports the
files of the languages it checks, so a half-written translation elsewhere can't break it)."""
import json
import re
from importlib import import_module

from .constants import CREATOR_PAGES, PLATFORMS, has_language, pages_for

TITLE_MAX, DESCRIPTION_MAX = 68, 165
# Never on the site: search-engine talk, promises we can't make, competitor brands,
# selling accounts or engagement, and made-up reviews.
FORBIDDEN = re.compile(r"\bSEO\b|guarantee|garanti|garan[țt]|gwaranc|гарант|zəmanət|ضمان|bedava|ücretsiz|buzzoid|passthevote|stormlikes|goread|socialwick|superviral|famety|"
                       r"bulkoid|megafamous|useviral|media ?mister|smm panel|\bfree\b|gratis|gratuit|"
                       r"\bpaypal\b|crypto|bitcoin|5[- ]star|★", re.I)

# Prices and delivery windows of the one-time packages the monthly agency package replaced.
STALE = re.compile(r"34[.,]99|59[.,]99|124[.,]99|229[.,]99|\b(?:7|14|24|30|60)[–-](?:14|24|36|60|120)\b")


# Our network shows the profile to its visitors and asks them to follow, like and comment; each one decides
# (owner, 2026-12-23). So no page says that people find the profile by themselves or act unprompted.
UNPROMPTED = {code: re.compile(pattern, re.I) for code, pattern in {
    "en": r"all on their own|(?:discover|discovering|find|finds) your (?:profile|channel)",
    "tr": r"kendi iste(?:ği|kleri)yle|kendiliğinden (?:beğen|izle|takip|yorum)|profilinizi (?:her gün )?(?:keşfe|bulur|bulup)",
    "ar": r"من تلقاء أنفسهم|يكتشف أشخاص|اكتشاف ملفك|يجدون ملفك",
    "az": r"öz istə(?:yi|kləri) ilə|profilinizi (?:kəşf|tap)",
    "da": r"helt af sig selv|(?:opdager|opdage|finder) (?:din|jeres) profil",
    "de": r"ganz von selbst|(?:entdecken|finden) (?:jeden Tag |weiter )?Ihr Profil",
    "es": r"por su cuenta|(?:descubren|descubriendo|encuentran) tu perfil",
    "fr": r"d['’](?:eux|elles)-mêmes|(?:découvrent|découvrir|trouvent) votre profil",
    "it": r"di loro iniziativa|(?:scoprono|scoprire|trovano) il tuo profilo",
    "nl": r"uit zichzelf|(?:ontdekken|vinden) (?:elke dag )?uw profiel|uw profiel ontdekken",
    "no": r"helt av seg selv|(?:oppdager|oppdage|finner) profilen din",
    "pl": r"z własnej (?:woli|inicjatywy)|z ich własnej|(?:odkrywają|znajdują) Twój profil",
    "ro": r"din proprie inițiativă|îți (?:descoperă|descopere|găsesc) profilul",
    "ru": r"по собственному желанию|сами по себе|(?:находят|находить|открывают для себя) ваш профиль",
    "sv": r"av egen vilja|(?:hittar|hitta|upptäcker) din profil",
    "uk": r"з власної (?:волі|ініціативи)|(?:знаходять|знаходити|відкривають для себе) ваш профіль",
}.items()}

# Nothing counts the likes and comments a package brings, so followers are the only number we name (owner, 2026-12-27).
# No ratio ("2–3 likes per new follower", "one in ten writes a comment") and no total ("2,000–12,000 likes", "300 comments
# a month"), in digits or in words. The pages say instead that likes and comments come along, usually in similar numbers.
# Facts pass: 5,000 likes on 900 views, from 40 to 4,000 likes in ten minutes, a platform's limits, the 20 likes one's own
# posts get, searches such as "buy 1000 instagram likes".
_THOUSAND = r"[.,\s]?\d{3}"
_TO = r"\s?(?:[–—-]|\b(?:to|bis|à|a|tot|til|till|do|la|până la|до|إلى|ila|ile|ilə)\b)\s?"
_AND = r"\s(?:and|und|et|y|e|en|og|och|a|și|и|і|й|та)\s|\sو\s?"
_BETWEEN = r"\b(?:between|zwischen|entre|tra|fra|tussen|mellem|mellom|mellan|między|între|между|між|بين)\s"
_REAL = (r"(?:(?:de|d['’]|instagram|tiktok|youtube|new|real|genuine|neue[nrsm]?|echte[nrs]?|nouve\w+|nuov[oi]|nieuwe|ny[aet]?|rigtige|ekte|riktiga|äkta|"
         r"now\w+|prawdziw\w+|нов\w+|жив\w+|реальн\w+|настоящ\w+|справжн\w+|yeni|gerçek|arası(?:nda)?)\s?){0,3}")
_TIME = (r"(?!\s(?:minut|sekund|second|segund|secund|stunde|hour|heure|hora|ore\b|uur|uger|time|timme|tag|dag|day|jour|día|giorn|dni|zile|week|woche|"
         r"минут|секунд|час|дн|недел|хвилин|годин|тижн|dakika|saniye|saat|gün|dəqiqə|saniyə|دقائق|ثوان|ساعات|أيام))")
_SENTENCE_END = re.compile(r'[.!?؟]\s|"')
# A sentence about what a platform allows.
_LIMIT = re.compile(r"\blimi[te]|límit|blo[ck]|blocc|bloqu|sperr|grenz|grens|grænse|gräns|sınır|engel|лимит|огранич|блок|ліміт|обмеж|الحد|حظر|məhdud", re.I)


def _ranges(lows, highs, join):
    return "(?:" + "|".join(rf"{low}(?:{join}){high}" for low, high in zip(lows, highs)) + ")"


# "2,000–12,000", "de 2 000 à 12 000", "between 100 and 400"; the ends of a range are at most one digit apart.
_SPAN = ((r"\d{3}", r"\d" + _THOUSAND, r"\d\d" + _THOUSAND), (r"\d[.,\s]?\d{2,3}", r"\d{1,2}" + _THOUSAND, r"\d{2,3}" + _THOUSAND))
_RANGE = rf"(?:(?<![\d.,]){_ranges(*_SPAN, _TO)}|{_BETWEEN}{_ranges(*_SPAN, _AND)})(?![.,]?\d)"
_NUMBER = rf"(?<![\d.,])\d{{1,3}}(?:{_THOUSAND})*(?![.,]?\d)"
# The likes the three packages used to name: no range of followers has these figures.
_OLD_LIKES = rf"(?<![\d.,]){_ranges([f'{n}{_THOUSAND}' for n in (2, 4, 8)], [f'{n}{_THOUSAND}' for n in (12, 24, 48)], _TO + '|' + _AND)}(?![.,]?\d)"


# The same ideas in other words: "of ten people one writes", "10% of the new followers comment", "twice as many likes as followers",
# "three likes per follower".
_PERCENT = r"(?:%|percent|prozent|pour cent|por ciento|per cento|procent\w*|prosent|процент\w*|відсотк\w*|faiz\w*|بالمئة|بالمائة|في المئة)"
_MORE_WORDS = {code: dict(zip(("ten_only", "people", "times", "few"), words)) for code, words in {
    "en": (r"10|ten", r"people|persons", r"twice|double|(?:\d|two|three|four|five) times", r"two|three|four|five"),
    "tr": (r"10|on", r"kişi\w*|insan\w*", r"(?:\d|iki|üç|dört|beş) kat\w*", r"iki|üç|dört|beş"),
    "az": (r"10|on", r"nəfər\w*|insan\w*", r"(?:\d|iki|üç|dörd|beş) (?:dəfə|qat)\w*", r"iki|üç|dörd|beş"),
    "de": (r"10|zehn", r"Personen|Menschen|Leuten?", r"doppelt|(?:\d|zwei|drei|vier|fünf)-?\s?mal", r"zwei|drei|vier|fünf"),
    "fr": (r"10|dix", r"personnes", r"double|(?:\d|deux|trois|quatre|cinq) fois", r"deux|trois|quatre|cinq"),
    "es": (r"10|diez", r"personas", r"doble|(?:\d|dos|tres|cuatro|cinco) veces", r"dos|tres|cuatro|cinco"),
    "it": (r"10|dieci", r"persone", r"doppio|(?:\d|due|tre|quattro|cinque) volte", r"due|tre|quattro|cinque"),
    "nl": (r"10|tien", r"mensen|personen", r"dubbel|(?:\d|twee|drie|vier|vijf) keer", r"twee|drie|vier|vijf"),
    "da": (r"10|ti", r"personer|mennesker", r"dobbelt|(?:\d|to|tre|fire|fem) gange", r"to|tre|fire|fem"),
    "no": (r"10|ti", r"personer|mennesker", r"dobbelt|(?:\d|to|tre|fire|fem) ganger", r"to|tre|fire|fem"),
    "sv": (r"10|tio", r"personer|människor", r"dubbelt|(?:\d|två|tre|fyra|fem) gånger", r"två|tre|fyra|fem"),
    "pl": (r"10|dziesięci\w+", r"osób|osoby|osobami", r"dwukrotnie|(?:\d|dwa|trzy|cztery|pięć) razy", r"dw(?:a|ie)|trzy|cztery|pięć"),
    "ro": (r"10|zece", r"persoane|oameni", r"dublu|de (?:\d|două|trei|patru|cinci) ori", r"două|trei|patru|cinci"),
    "ru": (r"10|десят[ьи]", r"человек|люд\w+", r"вдвое|втрое|в (?:\d|два|три|четыре|пять) раза?", r"два|три|четыре|пять"),
    "uk": (r"10|десят[ьи]", r"людей|людини|осіб", r"[ву]двічі|[ву]тричі|[ву] (?:\d|два|три|чотири|п['’]ять) раз\w*", r"два|три|чотири|п['’]ять"),
    "ar": (r"10|عشرة|عشر", r"أشخاص|شخص", r"ضعفا?|ضعفي|(?:\d|ثلاثة|أربعة|خمسة) أضعاف", r"إعجابان|إعجابين|ثلاثة|أربعة|خمسة"),
}.items()}


def _counted(like, comment, fan, new, per, two_three, one, ten, month, writes, ten_only, people, times, few, tenth="", more=""):
    noun = rf"(?:{like}|{comment})"
    new_fan = rf"(?:(?:{new})\s(?:{fan})|(?:{fan})\s(?:{new}))"
    ten = rf"(?:{ten})\b{_TIME}"
    rest = r'[^.!?؟"]{0,60}?'
    near = r'[^.!?؟"]{0,25}?'
    percent = rf"(?:\d{{1,3}}\s?{_PERCENT}|yüzde\s\d{{1,3}})"
    return re.compile("|".join(pattern for pattern in (
        r"\{(?:likes|comments)\}",
        _OLD_LIKES,
        rf"{_RANGE}\s{_REAL}{noun}",
        rf"{noun}\)?\s?[:(]\s?(?:[^\W\d]+\s){{0,3}}{_RANGE}(?!\s{_REAL}(?:{fan}))",
        rf"{_NUMBER}\s{_REAL}{noun}\s(?:{month})",
        rf"(?:Starter|Rising Influencer|Pro Influencer)\b{rest}{_NUMBER}\s{_REAL}{noun}",
        rf"(?:{two_three})\s{_REAL}(?:{like})",
        rf"(?:\b\d\b|\b(?:{one}|{few})\b|{two_three})\s{_REAL}{noun}\s(?:[^\W\d]+\s){{0,2}}(?:{per})\s{_REAL}(?:{fan})",
        rf"(?:\b\d\s?[–—-]\s?\d\b|{two_three})\s(?:{per})\s{_REAL}(?:{fan})",
        rf"(?:{comment})\s(?:{ten})",
        rf"\b(?:{one})\s(?:{ten}\s{new_fan}|{new_fan}\s{ten})",
        rf"\b(?:{one})\s(?:(?:{fan})\s)?{ten}{rest}(?:{writes})",
        rf"(?<![\d.,])(?:{ten_only})\s(?:{new_fan}|{_REAL}(?:{fan}|{people})){rest}(?:\b(?:{one})\b{near}(?:{writes})|(?:{writes})\w*\s(?:{one})\b)",
        rf"{percent}{near}{new_fan}{rest}(?:{writes})|{new_fan}{near}{percent}{near}(?:{writes})",
        rf"\b(?:{times})\b{near}{noun}{near}(?:{fan})|(?:{fan}){near}\b(?:{times})\s{_REAL}{noun}",
        rf"{noun}[^.!?؟,;:\"]{{0,20}}?\b(?:{times})\b{near}(?:{fan})",
        tenth and rf"\b(?:{tenth})\s(?:{new_fan}|{rest}(?:{writes}))",
        more) if pattern), re.I)


COUNTED = {code: _counted(**words, **_MORE_WORDS[code]) for code, words in {
    "en": dict(like=r"likes?\b", comment=r"comments?\b", fan=r"followers?\b|subscribers?\b", new="new", per=r"(?:per|for|from|to)(?: about| roughly)?(?: every| each)?",
               two_three=r"\b(?:2|two)\s?(?:[–—,-]|to|or)\s?(?:3|three)\b", one=r"one|a|1", ten=r"(?:per|in|out of|(?:for|of|from|in)(?: about| roughly)? every) (?:10|ten)",
               month=r"(?:a|per|each|every) (?:month|week|package)\b", writes=r"writes?\b|comments?\b|leaves?\b|likes?\b", tenth="every tenth"),
    "tr": dict(like=r"beğeni\w*", comment=r"yorum\w*", fan=r"takipçi\w*|abone\w*", new="yeni", per="başına",
               two_three=r"\b(?:2|iki)(?:\s?[–—,-]\s?|\s(?:ila|ile|veya|ya da)\s|\s)(?:3|üç)\b", one=r"bir|biri|1", ten=r"her (?:10|on)",
               month=r"her ay\b", writes=r"yorum|yaz|beğen",
               more=r"(?:takipçi|abone|kişi)\w* (?:(?:başına|için) )?(?:(?:yaklaşık|ortalama|genellikle) )?(?:\d\s?[–—-]\s?\d\b|(?:2|iki) (?:3|üç)\b)|"
                    r"\b(?:10|on) yeni (?:takipçi|abone|kişi)\w* (?:\w+ )?(?:bir|1)\w*|\b(?:10|on) (?:takipçi|abone|kişi)\w* (?:\w+ ){0,2}(?:bir|biri|1)\b[^.!?\"]{0,40}?(?:yorum|yaz|beğen)|"
                    r"\bonda bir\w*[^.!?\"]{0,40}?(?:yorum|yaz|beğen)|\bayda (?:\w+ )?\d[\d.]* (?:beğeni|yorum)"),
    "az": dict(like=r"bəyənmə\w*|bəyəni\w*|layk\w*", comment=r"şərh\w*", fan=r"izləyici\w*|abunəçi\w*", new="yeni", per="başına",
               two_three=r"\b(?:2|iki)(?:\s?[–—,-]\s?|\s(?:və ya|yaxud)\s|\s)(?:3|üç)\b", one=r"bir|biri|1", ten=r"hər (?:10|on)",
               month=r"hər ay\b", writes=r"şərh|yaz|bəyən",
               more=r"(?:izləyici|abunəçi|nəfər)\w* (?:(?:başına|üçün) )?(?:(?:təxminən|adətən) )?(?:\d\s?[–—-]\s?\d\b|(?:2|iki) (?:3|üç)\b)|"
                    r"\b(?:10|on) yeni (?:izləyici|abunəçi|nəfər)\w* (?:\w+ )?(?:bir|1)\w*|\b(?:10|on) (?:izləyici|abunəçi|nəfər)\w* (?:\w+ ){0,2}(?:bir|biri|1)\b[^.!?\"]{0,40}?(?:şərh|yaz|bəyən)|"
                    r"\bonda bir\w*[^.!?\"]{0,40}?(?:şərh|yaz|bəyən)|\bayda (?:\w+ )?\d[\d.]* (?:bəyənmə|şərh)"),
    "de": dict(like=r"likes?\b", comment=r"kommentare?n?\b", fan=r"followern?\b|abonnent\w*", new=r"neue[nrsm]?", per=r"(?:pro|je|von|für)(?: jede[mnrs]?)?",
               two_three=r"\b(?:2|zwei)\s?(?:[–—,-]|bis|oder)\s?(?:3|drei)\b", one=r"ein|eine[nrm]?|1", ten=r"(?:pro|von|auf|je|unter) (?:je )?(?:10|zehn)",
               month=r"(?:im|pro|jeden) (?:Monat|Woche|Paket)\b", writes=r"kommentier|schreib|hinterl|lik(?:t|en)\b", tenth=r"jede[rsnm]? zehnte\w*"),
    "fr": dict(like=r"likes?\b|j['’]aime\b", comment=r"commentaires?\b", fan=r"abonnée?s?\b", new=r"nouve\w+", per=r"(?:par|pour|de|à)(?: chaque)?",
               two_three=r"\b(?:2|deux)\s?(?:[–—,-]|à|ou)\s?(?:3|trois)\b", one=r"une?|1", ten=r"(?:pour|sur|par|tous les) (?:10|dix)",
               month=r"(?:par|chaque) (?:mois|semaine|pack)\b", writes=r"comment|écri|laiss|like"),
    "es": dict(like=r"likes?\b|me gusta\b", comment=r"comentarios?\b", fan=r"seguidor(?:es|as?)?\b", new=r"nuev\w+", per=r"(?:por|de)(?: cada)?",
               two_three=r"\b(?:2|dos)\s?(?:[–—,-]|a|o)\s?(?:3|tres)\b", one=r"una?|uno|1", ten=r"(?:por|de|en) (?:cada )?(?:10|diez)",
               month=r"(?:al|por|cada) (?:mes|semana|paquete)\b", writes=r"coment|escrib|deja|like"),
    "it": dict(like=r"likes?\b|mi piace\b", comment=r"comment[oi]\b", fan=r"followers?\b|iscritt[oi]\b", new=r"nuov[oi]", per=r"(?:per|da|ogni)(?: ogni)?",
               two_three=r"\b(?:2|due)\s?(?:[–—,-]|a|o)\s?(?:3|tre)\b", one=r"una?|uno|1", ten=r"(?:ogni|su|per)(?: ogni)? (?:10|dieci)",
               month=r"(?:al|a|per|ogni) (?:mese|settimana|pacchetto)\b", writes=r"comment|scriv|lasci|like"),
    "nl": dict(like=r"likes?\b|vind-ik-leuks?\b", comment=r"reacties?\b|opmerking(?:en)?\b", fan=r"volgers?\b|abonnees?\b", new="nieuwe", per=r"(?:per|voor|van)(?: elke)?",
               two_three=r"\b(?:2|twee)\s?(?:[–—,-]|tot|of|à)\s?(?:3|drie)\b", one=r"één|een|1", ten=r"(?:per|op|van|voor)(?: de| elke)? (?:10|tien)",
               month=r"(?:per|elke) (?:maand|week|pakket)\b", writes=r"reage|reactie|schrij|laat|like"),
    "da": dict(like=r"likes?\b", comment=r"kommentar(?:er)?\b", fan=r"følger(?:e|ne)?\b", new=r"nye?", per=r"(?:pr\.|per|for|fra)(?: hver)?",
               two_three=r"\b(?:2|to)\s?(?:[–—,-]|til|eller)\s?(?:3|tre)\b", one=r"en|én|et|1", ten=r"(?:pr\.|per|af|ud af|for hver) (?:10|ti)",
               month=r"(?:om|pr\.|hver) (?:måneden|måned|ugen|uge|pakke)\b", writes=r"kommenter|skriv|like", tenth="hver tiende"),
    "no": dict(like=r"likes?\b", comment=r"kommentar(?:er)?\b", fan=r"følger(?:e|ne)?\b", new=r"nye?", per=r"(?:per|pr\.|for|fra)(?: hver)?",
               two_three=r"\b(?:2|to)\s?(?:[–—,-]|til|eller)\s?(?:3|tre)\b", one=r"en|én|ett?|1", ten=r"(?:per|pr\.|av|for hver) (?:10|ti)",
               month=r"(?:i|per|hver) (?:måneden|måned|uken|uke|pakke)\b", writes=r"kommenter|skriv|like", tenth="hver tiende"),
    "sv": dict(like=r"likes?\b|gillamarkering\w*", comment=r"kommentar(?:er)?\b", fan=r"följar(?:e|na)\b", new=r"ny[at]?", per=r"(?:per|för|från)(?: varje)?",
               two_three=r"\b(?:2|två)\s?(?:[–—,-]|till|eller)\s?(?:3|tre)\b", one=r"en|ett|1", ten=r"(?:per|av|på|för var) (?:10|tio)",
               month=r"(?:i|per|varje) (?:månaden|månad|veckan|vecka|paket)\b", writes=r"kommenter|skriv|like|gilla", tenth="var tionde"),
    "pl": dict(like=r"polubie[nń]\w*|lajk\w*", comment=r"komentarz\w*", fan=r"obserwując\w*", new=r"now\w+", per=r"(?:na|od|za)(?: każd\w+)?",
               two_three=r"\b(?:2\s?(?:[–—,-]|do|lub)\s?3|dw(?:a|ie|óch)(?:\s?[–—,-]\s?|\s(?:lub|albo|do|czy)\s|\s)trz(?:y|ech))\b", one=r"jeden|jedna|jedno|1",
               ten=r"(?:na|z|ze)(?: każd\w+)? (?:10|dziesięciu|dziesięć)", month=r"(?:miesięcznie|tygodniowo|na miesiąc|w miesiącu|w pakiecie)\b", writes=r"koment|pisz|zostaw|lajk|polub", tenth=r"co dziesiąt\w+"),
    "ro": dict(like=r"like-uri(?:le)?\b|like\b|aprecieri\b", comment=r"comentari(?:i|u|ul|ile)\b", fan=r"urmăritor(?:i|ul|ii|ilor)?\b", new=r"no[iu]", per=r"(?:de|la|pentru|per)(?: la)?(?: fiecare)?",
               two_three=r"\b(?:2\s?(?:[–—,-]|sau|până la)\s?3|dou[ăa](?:\s?[–—,-]\s?|\s(?:sau|până la)\s|\s)trei)\b", one=r"un|unul|una|1", ten=r"(?:la|din|per)(?: fiecare)? (?:10|zece)",
               month=r"(?:pe|în fiecare) (?:lună|săptămână|pachet)\b", writes=r"coment|scri|las[ăe]|like"),
    "ru": dict(like=r"лайк\w*", comment=r"комментари\w*", fan=r"подписчик\w*", new=r"нов\w+", per=r"(?:на|от|за)(?: кажд\w+)?",
               two_three=r"\b(?:2\s?(?:[–—,-]|или|до)\s?3|(?:два|две|двух)(?:\s?[–—,-]\s?|\s(?:или|до)\s|\s)(?:три|трёх|трех))\b", one=r"один|одна|одного|1", ten=r"(?:на|из|от)(?: кажд\w+)? (?:10|десять|десяти)",
               month=r"(?:в месяц|в неделю|ежемесячно|в пакете)\b", writes=r"коммент|пиш|оставл|лайк", tenth=r"кажд\w+ десят\w+"),
    "uk": dict(like=r"лайк\w*|вподобайк\w*", comment=r"коментар\w*", fan=r"підписник\w*", new=r"нов\w+", per=r"(?:на|від|за)(?: кожн\w+)?",
               two_three=r"\b(?:2\s?(?:[–—,-]|або|чи|до)\s?3|(?:два|дві|двох)(?:\s?[–—,-]\s?|\s(?:або|чи|й|і|до)\s|\s)(?:три|трьох))\b", one=r"один|одна|одного|1", ten=r"(?:на|із|з|від)(?: кожн\w+)? (?:10|десять|десяти)",
               month=r"(?:на місяць|на тиждень|щомісяця|у пакеті)\b", writes=r"комент|пиш|залиш|лайк", tenth=r"кож\w+ десят\w+"),
    "ar": dict(like=r"إعجاب\w*", comment=r"تعليق\w*", fan=r"متابع\w*", new=r"(?:ال)?جد\w+", per=r"لكل|من كل|عن كل",
               two_three=r"(?:\b2\s?(?:[–—,-]|إلى|أو)\s?3\b|(?:إعجابين|إعجابان|اثنين|اثنان) (?:أو|إلى) ثلاث\w*)", one=r"واحد|واحدة|1", ten=r"(?:واحد )?(?:لكل|من كل|من بين كل|من) (?:10|عشرة|عشر)",
               month=r"شهريًا|في الشهر|أسبوعيًا|في الباقة", writes=r"علّق|علق|كتب|تعليق|إعجاب",
               more=r"\bيعلّ?ق (?:\w+ )?واحد من (?:كل )?(?:10|عشرة)|(?:إعجابين|إعجابان) (?:أو|إلى) ثلاث\w*"),
}.items()}


def counted(code, text):
    """The sentences of a text that put a number on likes or comments we bring."""
    text, found = re.sub(r"<[^>]+>", "", text), []
    for m in COUNTED[code].finditer(text):
        before = _SENTENCE_END.split(text[max(0, m.start() - 300):m.start()])[-1]
        after = _SENTENCE_END.split(text[m.end():m.end() + 300])[0]
        sentence = (before + m.group(0) + after).strip(" \\")
        if not _LIMIT.search(sentence) and sentence not in found:
            found.append(sentence)
    return found


# A page of one platform must not talk about the others (each has its own section).
OTHER_PLATFORMS = {"instagram": ("tiktok",), "tiktok": ("instagram",), "youtube": ("instagram", "tiktok")}


def sections(code):
    """The platforms that have pages in this language, plus the creators hub."""
    return tuple(p for p in PLATFORMS if has_language(p, code)) + ("creators",)


def load(code):
    """(UI, {platform: its UI overrides}, {section: DATA}) of a language."""
    module = import_module(f"apps.growth.i18n.{code}")
    extras = {p: getattr(module, p.upper()) for p in PLATFORMS if getattr(module, p.upper(), None)}
    pages = {p: import_module(f"apps.growth.pages.{p}.{code}").DATA for p in sections(code)}
    return module.UI, extras, pages


def shape(value, skip=("body", "faqs", "keywords", "geo", "subs")):
    if isinstance(value, dict):
        return {k: shape(v, skip) for k, v in value.items() if k not in skip}
    if isinstance(value, (list, tuple)):
        return [shape(v, skip) for v in value]
    return type(value).__name__


def fold(text):
    """Lowercase for keyword matching; Turkish "İ" lowercases to "i" + a combining dot, drop the dot."""
    return text.lower().replace("i\u0307", "i")


def page_text(page):
    return fold(json.dumps({k: v for k, v in page.items() if k != "minutes"}, ensure_ascii=False))


def check(code):
    """List of problems (empty when the language is complete and clean)."""
    problems = []
    ref_ui, _, ref_pages = load("en")
    try:
        ui, extras, pages = load(code)
    except Exception as exc:  # noqa: BLE001 - report import/syntax errors as a problem
        return [f"{code}: cannot import: {exc!r}"]

    if set(ui) != set(ref_ui):
        problems.append(f"{code} UI keys: missing {sorted(set(ref_ui) - set(ui))}, extra {sorted(set(ui) - set(ref_ui))}")
    for key, value in ref_ui.items():
        if key in ui and shape(ui[key]) != shape(value):
            problems.append(f"{code} UI[{key!r}] shape differs from English")
        pairs = [(value, ui.get(key))] if isinstance(value, str) else (
            list(zip(value, ui[key])) if isinstance(value, (list, tuple)) and key in ui else [])
        for ref_text, text in pairs:
            for ph in re.findall(r"\{[a-z_]+\}", ref_text) if isinstance(ref_text, str) else []:
                if text is not None and ph not in text:
                    problems.append(f"{code} UI[{key!r}] lost placeholder {ph}")
    # A platform's own wording replaces general strings: same shape and placeholders as what it replaces.
    for platform, extra in extras.items():
        if not has_language(platform, code):
            problems.append(f"{code}: {platform.upper()} wording for a platform this language has no pages for")
        for key, value in extra.items():
            if key in ref_ui and shape(value) != shape(ref_ui[key]):
                problems.append(f"{code} {platform.upper()}[{key!r}] shape differs from UI[{key!r}]")
            for ph in re.findall(r"\{[a-z_]+\}", ref_ui[key]) if isinstance(ref_ui.get(key), str) else []:
                if ph != "{platform}" and ph not in value:
                    problems.append(f"{code} {platform.upper()}[{key!r}] lost placeholder {ph}")
    everything = json.dumps([ui, extras, pages], ensure_ascii=False)
    for stale in STALE.findall(everything):
        problems.append(f"{code}: left over from the one-time packages: {stale!r}")
    for claim in sorted({m.group(0) for m in UNPROMPTED[code].finditer(everything)}):
        problems.append(f"{code}: says people act unprompted ({claim!r}); we show the profile and ask, they decide")
    for sentence in counted(code, everything):
        problems.append(f"{code}: puts a number on likes or comments, only followers have one: {sentence[:200]!r}")
    if FORBIDDEN.search(json.dumps([ui, extras], ensure_ascii=False)):
        problems.append(f"{code} UI: forbidden word {FORBIDDEN.search(json.dumps([ui, extras], ensure_ascii=False)).group(0)!r}")

    for platform in sections(code):
        data, ref = pages[platform], ref_pages[platform]
        page_keys = CREATOR_PAGES if platform == "creators" else pages_for(platform)
        where = f"{code}/{platform}"
        if shape(data) != shape(ref):
            problems.append(f"{where}: page structure differs from English (keys, tuple sizes, list lengths)")
        if set(data.get("subs", {})) != set(page_keys) - {"main"}:
            problems.append(f"{where}: subs must cover {sorted(set(page_keys) - {'main'})}")
        slugs = list(data.get("subs", {}).values())
        if len(set(slugs)) != len(slugs) or not re.fullmatch(r"[a-z0-9-]+", data.get("base", "")) or any(
                not re.fullmatch(r"[a-z0-9-]+|(/[a-z0-9-]+)+/", s) for s in slugs):
            problems.append(f"{where}: slugs must be unique, lowercase ASCII and hyphens (or /a-path/ for pages of their own)")
        titles = set()
        for page in page_keys:
            p = data.get(page)
            if not p:
                continue
            for field in ("body", "faqs"):
                if field in ref[page] and not p.get(field):
                    problems.append(f"{where}/{page}: empty {field}")
            if any(not (isinstance(qa, (list, tuple)) and len(qa) == 2 and all(isinstance(x, str) and x.strip() for x in qa))
                   for qa in p.get("faqs", [])):
                problems.append(f"{where}/{page}: every FAQ must be a (question, answer) pair")
            if len(p["title"]) > TITLE_MAX:
                problems.append(f"{where}/{page}: title {len(p['title'])} > {TITLE_MAX}: {p['title']}")
            if len(p["description"]) > DESCRIPTION_MAX:
                problems.append(f"{where}/{page}: description {len(p['description'])} > {DESCRIPTION_MAX}")
            titles.add(p["title"])
            text = page_text(p)
            if "{platform}" in text:
                problems.append(f"{where}/{page}: '{{platform}}' placeholder in page copy (write the name out)")
            m = FORBIDDEN.search(text)
            if m:
                problems.append(f"{where}/{page}: forbidden word {m.group(0)!r}")
            for other in OTHER_PLATFORMS.get(platform, ()):
                if other in text:
                    problems.append(f"{where}/{page}: mentions {other}")
            for kw in data.get("keywords", {}).get(page, []):
                if fold(kw) not in text:
                    problems.append(f"{where}/{page}: keyword not used: {kw!r}")
        for key, g in data.get("geo", {}).items():
            if len(g["title"]) > TITLE_MAX or len(g["description"]) > DESCRIPTION_MAX:
                problems.append(f"{where}/geo:{key}: title or description too long")
            if FORBIDDEN.search(page_text(g)):
                problems.append(f"{where}/geo:{key}: forbidden word {FORBIDDEN.search(page_text(g)).group(0)!r}")
        if len(titles) != len(page_keys):
            problems.append(f"{where}: page titles must be unique")
        if set(data.get("keywords", {})) != set(page_keys):
            problems.append(f"{where}: keywords must list every page")
    return problems


# Promotion pages (apps/growth/promo.py): our network is "our own network", never its site or brand.
PROMO_FORBIDDEN = re.compile(r"linksterr|link ?shortener|kostenlos|darmowy|darmowa|gratuito|gratuita|gratuit|bezpłatn", re.I)


def check_promo(code):
    """Problems of a language's promotion pages (empty when complete and clean)."""
    problems = []
    try:
        from . import promo  # it loads every language's promotion pages

        data = import_module(f"apps.growth.pages.promo.{code}").DATA
        ref = import_module("apps.growth.pages.promo.en").DATA
    except Exception as exc:  # noqa: BLE001 - report import/syntax errors as a problem
        return [f"{code}: cannot import promo: {exc!r}"]
    numbers = promo.network(code)
    ui, ref_ui = data.get("ui", {}), ref["ui"]
    if set(ui) != set(promo.UI_KEYS):
        problems.append(f"{code} promo ui keys: missing {sorted(set(promo.UI_KEYS) - set(ui))}, extra {sorted(set(ui) - set(promo.UI_KEYS))}")
    for key, value in ref_ui.items():
        if key in ui and shape(ui[key]) != shape(value):
            problems.append(f"{code} promo ui[{key!r}] shape differs from English")
        for ph in re.findall(r"\{[a-z_]+\}", json.dumps(value)):
            if key in ui and ph not in json.dumps(ui[key], ensure_ascii=False):
                problems.append(f"{code} promo ui[{key!r}] lost placeholder {ph}")
    ui_text = json.dumps(ui, ensure_ascii=False)
    for sentence in counted(code, json.dumps(data, ensure_ascii=False)):
        problems.append(f"{code} promo: puts a number on likes or comments, only followers have one: {sentence[:200]!r}")
    for rule in (FORBIDDEN, PROMO_FORBIDDEN, UNPROMPTED[code]):
        if rule.search(ui_text):
            problems.append(f"{code} promo ui: forbidden word {rule.search(ui_text).group(0)!r}")
    for platform in ("instagram", "tiktok"):
        if platform in ui_text.lower():
            problems.append(f"{code} promo ui: names {platform} (the ui is shared by both platforms)")
    slugs = []
    for platform in promo.PROMO_PLATFORMS:
        p = data.get(platform)
        where = f"{code}/promo/{platform}"
        if p is None:
            continue
        if set(p) != set(promo.PAGE_KEYS):
            problems.append(f"{where}: keys must be {sorted(promo.PAGE_KEYS)}")
            continue
        if shape(p, skip=("body", "faqs", "keywords", "compare_rows")) != shape(ref[platform], skip=("body", "faqs", "keywords", "compare_rows")):
            problems.append(f"{where}: page structure differs from English")
        if not re.fullmatch(r"[a-z0-9-]+", p["slug"]):
            problems.append(f"{where}: slug must be lowercase ASCII and hyphens")
        slugs.append(p["slug"])
        if any(len(row) != 3 for row in p["compare_rows"]) or len(p["compare_rows"]) < 4:
            problems.append(f"{where}: compare_rows must be 4+ (label, ads, ours) rows")
        if len(p["faqs"]) < 4 or any(len(qa) != 2 for qa in p["faqs"]):
            problems.append(f"{where}: 4+ FAQs, each a (question, answer) pair")
        filled = promo.fill(p, numbers)
        if len(filled["title"]) > TITLE_MAX:
            problems.append(f"{where}: title {len(filled['title'])} > {TITLE_MAX}: {filled['title']}")
        if len(filled["description"]) > DESCRIPTION_MAX:
            problems.append(f"{where}: description {len(filled['description'])} > {DESCRIPTION_MAX}")
        text = page_text(filled)
        for rule in (FORBIDDEN, STALE, PROMO_FORBIDDEN, UNPROMPTED[code]):
            if rule.search(text):
                problems.append(f"{where}: forbidden word {rule.search(text).group(0)!r}")
        if re.search(r"\{[a-z_]+\}", text):
            problems.append(f"{where}: unfilled placeholder {re.search(r'{[a-z_]+}', text).group(0)}")
        for other in OTHER_PLATFORMS[platform]:
            if other in text:
                problems.append(f"{where}: mentions {other}")
        for kw in p["keywords"]:
            if fold(kw) not in page_text({k: v for k, v in filled.items() if k != "keywords"}):
                problems.append(f"{where}: keyword not used: {kw!r}")
    if len(set(slugs)) != len(slugs):
        problems.append(f"{code} promo: slugs must be unique")
    return problems
