"""Deterministic, revisable shopping hypotheses from observed words only."""

import re
import unicodedata

from .classifier import classify_context


def _aliases(groups):
    return {
        tuple(alias.split()): value
        for value, aliases in groups.items()
        for alias in (value, *aliases.split("|"))
        if alias
    }


_LEX = {
    "category": _aliases({
        "t-shirts": "tshirt|t-shirt|t shirt|tshirts|t shirts|tee|tees|tee shirt|tee-shirts|टी-शर्ट|टीशर्ट|टी शर्ट",
        "shirts": "shirt|kameez|button down|button-down|formal shirt|casual shirt|शर्ट|कमीज़|कमीज",
        "jeans": "jean|denim|denims|denim jeans|jean pants|जीन्स|जींस|जीन",
        "trousers": "pants|pant|trouser|formal pants|formal trousers|पैंट|पतलून",
        "track pants": "trackpant|trackpants|track pant|joggers|jogger|sweatpants|track bottoms|ट्रैक पैंट|ट्रैकपैंट",
        "dresses": "dress|dresses|gown|one-piece|one piece|ड्रेस|पोशाक|गाउन",
        "shoes": "shoe|joota|jootey|joote|jute|जूता|जूते",
        "sneakers": "sneaker|casual shoes|casual shoe|trainers|कज़ुअल जूते|स्नीकर|स्नीकर्स",
        "running shoes": "running shoe|running sneakers|running sneaker|runners|jogging shoes|sports shoes|sports shoe|daudne ke joote|daudne ke jute|दौड़ने के जूते|दौड़ने के जूते|रनिंग शूज़|रनिंग शूज",
        "jackets": "jacket|coat|windcheater|जैकेट|कोट",
        "hoodies": "hoodie|hooded sweatshirt|sweatshirt|हुडी|हूडी|स्वेटशर्ट",
        "sweater": "sweaters|jumper|cardigan|स्वेटर",
        "kurtas": "kurta|कुर्ता|कुरता",
        "kurti": "kurtis", "saree": "sari|sarees",
        "bag": "bags|बैग", "backpacks": "backpack|back pack|bag pack|rucksack|school bag|pitthu bag|पीठू बैग|पिट्ठू बैग|पिठ्ठू बैग|बैकपैक",
        "handbag": "handbags|purse|purses|हैंडबैग|पर्स",
        "sandals": "sandal|slides|slide|flip-flops|flip flops|floaters|floater|चप्पल|सैंडल",
        "boots": "boot|ankle boots|बूट",
        "watches": "watch|wrist watch|wristwatch|ghadi|ghadiyan|घड़ी|घड़ियां|कलाई घड़ी",
        "caps": "cap|baseball cap|hat|topi|topiyan|टोपी|कैप",
        "wallets": "wallet|batua|batuye|बटुआ|बटुए|वॉलेट",
        "headphones": "headphone|headset|headsets|earphones|earbuds|हेडफ़ोन|हेडफोन|ईयरफोन|इयरफ़ोन",
        "shorts": "short|short pants|bermuda shorts|बरमूडा|शॉर्ट्स|हाफ पैंट",
        "skirt": "skirts|miniskirt|mini skirt|घाघरा|स्कर्ट",
        "leggings": "legging|tights|टाइट्स|लेगिंग्स",
        "socks": "sock|stockings|मोज़े|मोजे|सॉक्स",
    }),
    "colour": _aliases({
        "black": "kala|kaala|kali|kaali|काला|काली|काले|काला रंग",
        "white": "safed|sufed|safaid|सफेद|सफ़ेद|सफ़ेद", "red": "lal|laal|लाल",
        "blue": "nila|neela|nili|neeli|neele|नीला|नीली|नीले|नीला रंग",
        "green": "hara|harā|hari|हरे|हरा|हरी|हरे|हरा रंग",
        "yellow": "peela|pila|पीला|पीली|पीले|पीला रंग",
        "grey": "gray|slate|slate-like|slate like|slate jaisa|slati|saleti|charcoal|ग्रे|धूसर|स्लेटी|स्लेटि",
        "orange": "narangi|santri|नारंगी|संतरी|ऑरेंज",
        "purple": "baingani|jamuni|बैंगनी|जामुनी|पर्पल",
        "pink": "gulabi|gulaabi|गुलाबी|पिंक",
        "brown": "bhura|bhoora|bhuri|भूरा|भूरी|भूरे|ब्राउन",
        "beige": "बेज|क्रीम बेज|हल्का भूरा",
        "maroon": "maroon|मैरून|मरून",
        "olive": "olive green|olive-green|ऑलिव|जैतूनी",
        "navy": "navy blue|navy-blue|नेवी|नेवी ब्लू",
        "light blue": "light-blue|हल्का नीला",
        "dark blue": "dark-blue",
        "sky blue": "sky-blue|आसमानी|आसमानी नीला",
        "dark green": "dark-green", "light green": "light-green",
        "off white": "off-white|ऑफ व्हाइट|ऑफ-व्हाइट",
        "cream": "क्रीम|मलाई रंग", "teal": "टील|नीलापन हरा",
        "gold": "golden|sunahra|sunehra|सुनहरा|सुनहरी|सोने जैसा|गोल्ड",
        "silver": "rupahla|rupahli|रुपहला|रुपहली|चाँदी|चांदी|सिल्वर",
        "tan": "टैन|हल्का भूरा",
    }),
    "size": _aliases({
        "XS": "xs|extra small|x-small|extra-small|बहुत छोटा|बहुत छोटी|बहुत छोटे",
        "S": "small|chhota|chhoti|chhote|छोटा|छोटी|छोटे",
        "M": "medium|मध्यम",
        "L": "large|bada|badi|bade|बड़ा|बड़ी|बड़े",
        "XL": "extra large|x-large|extra-large|बहुत बड़ा|बहुत बड़ी|बहुत बड़े",
        "XXL": "2xl|double xl|extra extra large|2x large|दो एक्स्ट्रा लार्ज",
    }),
    "brand": _aliases({
        "nike": "नाइकी", "adidas": "एडिडास", "puma": "पूमा", "reebok": "रीबॉक", "zara": "ज़ारा|जारा",
        "h&m": "h and m|एच एंड एम", "levi's": "levis|levi|लेविस|लेवीज़",
        "uniqlo": "यूनिक्लो", "new balance": "न्यू बैलेंस",
        "allen solly": "एलन सॉली|एलन सॉली", "roadster": "रोडस्टर",
        **dict.fromkeys(("audora", "carrafel", "horavo", "kesar loom", "kudova",
                         "ledgerly", "loomsy", "mehrin", "northweft", "pacevo",
                         "packwise", "sonquil", "strydo", "tanaro", "tikkra",
                         "urbanyx", "wavlo", "zentrail"), ""),
    }),
}
# Exact, case-insensitive values from the official kit's catalogue.csv (1,074
# rows). Keep recognition separate from eligibility: e.g. "bag", "off white"
# and "nike" are useful spans for corrections and query text, not hard filters.
_HARD = {
    "category": frozenset((
        "backpacks", "caps", "dresses", "headphones", "hoodies", "jackets",
        "jeans", "kurtas", "running shoes", "sandals", "shirts", "sneakers",
        "t-shirts", "track pants", "wallets", "watches",
    )),
    "colour": frozenset((
        "beige", "black", "blue", "brown", "gold", "green", "grey", "maroon",
        "navy", "olive", "pink", "red", "silver", "tan", "white", "yellow",
    )),
    "brand": frozenset((
        "audora", "carrafel", "horavo", "kesar loom", "kudova", "ledgerly",
        "loomsy", "mehrin", "northweft", "pacevo", "packwise", "sonquil",
        "strydo", "tanaro", "tikkra", "urbanyx", "wavlo", "zentrail",
    )),
}
_SHOE_SIZES = frozenset(("6", "7", "8", "9", "10", "11"))
_WAIST_SIZES = frozenset(("28", "30", "32", "34", "36"))
_LETTER_SIZES = frozenset(("XS", "S", "M", "L", "XL", "XXL"))
_HARD["size"] = _SHOE_SIZES | _WAIST_SIZES | _LETTER_SIZES
_SIZES = {
    **dict.fromkeys(("running shoes", "sneakers", "sandals"), _SHOE_SIZES),
    "jeans": _WAIST_SIZES,
    **dict.fromkeys(("hoodies", "jackets", "kurtas", "shirts", "t-shirts",
                     "track pants"), _LETTER_SIZES),
    "dresses": _LETTER_SIZES - {"XXL"},
}
_SIZE_NUMBER_WORDS = {
    "6": {"six", "chhe", "chhah", "छह", "छः"},
    "7": {"seven", "saat", "सात"},
    "8": {"eight", "aath", "आठ"},
    "9": {"nine", "nau", "नौ"},
    "10": {"ten", "das", "दस"},
    "11": {"eleven", "gyarah", "ग्यारह"},
    "28": {"twenty eight", "twenty-eight", "atthais", "athais", "अट्ठाईस"},
    "30": {"thirty", "tees", "तीस"},
    "32": {"thirty two", "thirty-two", "battis", "बत्तीस"},
    "34": {"thirty four", "thirty-four", "chauntis", "चौंतीस"},
    "36": {"thirty six", "thirty-six", "chhattis", "छत्तीस"},
}
_LEX = {
    key: {tuple(word.casefold() for word in alias): value
          for alias, value in entries.items()}
    for key, entries in _LEX.items()
}
_CUES = {
    "size": {("size",), ("sizing",), ("fit",), ("waist",), ("uk",), ("us",), ("eu",),
             ("number",), ("naap",), ("measure",), ("measurement",),
             ("shoe", "size"), ("clothing", "size"), ("pant", "size"),
             ("inseam",), ("waist", "size"),
             ("माप",), ("नाप",), ("साइज़",), ("साइज",), ("आकार",),
             ("shopping", "in"), ("chest",), ("कमर",)},
    "colour": {("color",), ("colour",), ("rang",), ("रंग",), ("रंग", "का"),
               ("shade",), ("छटा",), ("कलर",), ("रंग", "में")},
    "brand": {("brand",), ("ब्रांड",), ("कंपनी",)},
    "max_price": {
        ("under",), ("below",), ("upto",), ("up", "to"), ("at", "most"),
        ("less", "than"), ("no", "more", "than"), ("not", "more", "than"),
        ("budget",), ("max",), ("within",), ("maximum",),
        ("spending", "ceiling"), ("spending", "limit"),
        ("खर्च", "की", "सीमा"), ("मेरे", "खर्च", "की", "सीमा"),
        ("खर्च", "की", "हद"), ("can", "stretch", "to"), ("stretch", "to"),
        ("price",), ("priced", "under"), ("maximum", "price"),
        ("price", "limit"), ("price", "range"), ("spend", "up", "to"),
        ("afford",), ("affordable",), ("cost", "less", "than"),
        ("budget", "is"), ("बजट",), ("कीमत",), ("दाम",),
        ("खर्च", "सीमा"), ("बजट", "सीमा"), ("अधिकतम", "कीमत"),
        ("से", "कम"), ("तक",), ("के", "अंदर"),
        ("ke", "neeche"), ("ke", "kam"), ("tak",), ("max", "budget"),
        ("don't", "go", "over"), ("do", "not", "go", "over"),
        ("cap", "at"), ("cap", "it", "at"),
    },
}
_REPAIR = {
    ("actually",), ("sorry",), ("no",), ("not",), ("wait",), ("oops",),
    ("correct",), ("correction",), ("wrong",), ("mistake",), ("misspoke",),
    ("change",), ("changed",), ("replace",), ("replacement",), ("switch",),
    ("swap",), ("revise",), ("revision",), ("update",), ("mean",),
    ("meant",), ("hold",),
    ("rather",), ("but",), ("par",),
    ("instead",), ("instead", "of"), ("i", "mean"), ("make", "that"),
    ("or", "rather"), ("i", "meant"), ("change", "that", "to"),
    ("no", "no"), ("no", "wait"), ("no", "change", "that", "to"),
    ("matlab",), ("मतलब",),
    # Hold/correction lead-ins used in the code-mixed repair cases. These must
    # keep the repair context open until a replacement value or explicit
    # cancel/keep-same phrase resolves it.
    ("ruko",), ("रुको",), ("rukiye",), ("रुकिए",), ("ruk",),
    ("galti",), ("गलती",), ("galat",), ("गलत",),
    ("badal",), ("बदल", "दो"), ("बदल", "दीजिए"),
    ("sudhaar",), ("sudhar",), ("सुधार", "है"),
    ("update",), ("dobara",), ("फिरसे",),
    ("ek", "minute"), ("एक", "मिनट"),
    ("mera", "matlab"), ("मेरा", "मतलब"),
    ("on", "second", "thought"), ("let", "me", "revise"),
    ("i've", "changed", "my", "mind"), ("right", "detail"),
    ("सही", "detail"),
    ("oh", "i", "said", "that", "wrong"),
    ("रुकिए", "इसे", "बदल", "दीजिए"), ("गलत", "कह", "दिया"),
    ("अरे", "नहीं", "अब"), ("nahi", "ruko", "change", "karo"),
    ("galat", "bola", "ab"), ("arre", "mera", "matlab", "tha"),
    ("wait", "नहीं", "correction"),
    ("not", "told", "you"), ("have", "not", "told"),
    ("haven't", "told"), ("not", "mentioned"), ("haven't", "mentioned"),
    ("soch", "kar", "faisla", "badla"), ("pehli", "baat", "ko", "update"),
    ("maine", "dobara", "check", "kiya"),
    ("सोचकर", "मैंने", "फैसला", "बदला"),
    ("पहली", "बात", "में", "संशोधन"), ("दोबारा", "देखकर", "पता", "चला"),
    ("वह", "preference", "बदल", "गई"), ("सही", "detail", "update"),
    ("मैंने", "दोबारा", "देखा"),
    ("abhi", "batayi", "nahi"),
    ("abhi", "nahi", "batayi"), ("अभी", "नहीं", "बताई"),
    ("अभी", "बताई", "नहीं"),
    ("rule", "out"), ("not", "my", "choice"), ("not", "requesting"),
    ("don't", "show"), ("do", "not", "show"),
    ("मत", "दिखाइए"), ("इस", "विकल्प", "को", "मत"), ("chhodna",),
    ("leave", "out"), ("skip", "करो"), ("isko", "mat", "lena"),
    ("इसे", "छोड़", "दीजिए"), ("यह", "नहीं"),
    ("ये", "नहीं", "चाहिए"), ("upar", "wala", "cancel"),
    ("ऊपर", "वाला", "cancel"),
    ("sorry", "here's", "the", "revised", "detail"),
    ("nahi",), ("nahin",), ("nai",), ("नहीं",), ("badle", "mein"),
    ("change", "karo"), ("sudhaar", "hai"), ("sudhar", "hai"),
    ("make", "it"), ("kar", "do"), ("kar", "dijiye"), ("badal", "do"),
    ("mat",), ("na",), ("न",), ("ना",), ("मत",),
}
_EXPLICIT_REPLACEMENT = {("make", "that"), ("change", "that", "to"),
                         ("no", "change", "that", "to"), ("make", "it"),
                         ("upar", "wala", "cancel"), ("ऊपर", "वाला", "cancel"),
                         ("change", "karo"), ("kar", "do"), ("kar", "dijiye"),
                         ("badal", "do")}
_NEGATIVE = {"no", "not", "nahi", "nahin", "nai", "नहीं", "mat", "na", "न", "ना", "मत"}
_NEGATION_CUES = {("rule", "out"), ("not", "my", "choice"),
                  ("not", "requesting"), ("don't", "show"),
                  ("do", "not", "show"), ("मत", "दिखाइए"),
                  ("इस", "विकल्प", "को", "मत"), ("chhodna",),
                  ("leave", "out"), ("skip", "करो"),
                  ("isko", "mat", "lena"), ("इसे", "छोड़", "दीजिए"),
                  ("यह", "नहीं"), ("ये", "नहीं", "चाहिए")}
_ALTERNATIVE = {"or", "ya", "yaa", "या"}
_AND = {"and", "aur", "और", "/", "&"}
_CURRENCY = {"₹", "inr", "rs", "rs.", "rupee", "rupees", "rupee.",
             "rupees.", "re", "rupaya", "rupaye", "rupaiye", "रुपया",
             "रुपये", "रुपए", "रुपियों", "रु", "₹."}
_POST_PRICE = {
    ("tak",), ("upto",), ("तक",), ("से", "कम"), ("se", "kam"),
    ("se", "neeche"), ("ke", "andar"), ("ke", "neeche"),
    ("se", "upar"), ("se", "zyada"), ("से", "ज्यादा"),
    ("से", "ज़्यादा"), ("से", "ऊपर"), ("से", "नीचे"),
    ("से", "अधिक"), ("से", "कम"), ("से", "कमतर"),
    ("maximum",), ("max",), ("under",), ("below",),
}
_FILLER = {"please", "show", "me", "find", "want", "need", "a", "an", "the",
           "i", "for", "in", "of", "is", "are", "was", "were", "to", "my",
           "should", "be", "will", "would", "must", "mein", "me", "में", "है",
           "हैं", "हो", "हूँ", "इससे", "ऊपर", "only", "mera", "meri", "my",
           "मेरा", "मेरी", "मेरे",
           "chahiye", "chaiye", "mujhe", "ka", "ki", "with",
           "ke", "wala", "wali", "wale", "वाले", "है", "हैं", "एक", "hai",
           "ek", "one", "चाहिए", "मुझे", "का", "की", "के"}
_TOKEN = re.compile(
    r"h&m|\d+(?:,\d{2,3})*(?:\.\d+)?k?(?![^\W\d_])|"
    r"[\w\u0900-\u097f]+(?:[-'][\w\u0900-\u097f]+)*|[₹/&$€£+\-]",
)
_AMOUNT = re.compile(r"\d+(?:,\d{2,3})*(?:\.\d+)?k?")
_UNITS = dict(zip(
    "one two three four five six seven eight nine ten eleven twelve thirteen fourteen "
    "fifteen sixteen seventeen eighteen nineteen".split(), range(1, 20),
))
_UNITS.update({"zero": 0})
_TENS = dict(zip("twenty thirty forty fifty sixty seventy eighty ninety".split(),
                 range(20, 100, 10)))
_TENS.update({"thirty": 30})
_HINDI = {
    "ek": 1, "एक": 1, "do": 2, "दो": 2, "dhai": 2.5, "ढाई": 2.5,
    "teen": 3, "तीन": 3, "char": 4, "chaar": 4, "चार": 4,
    "paanch": 5, "panch": 5, "पांच": 5, "पाँच": 5,
    "chhe": 6, "chhah": 6, "छह": 6, "छः": 6,
    "saat": 7, "सात": 7, "aath": 8, "आठ": 8, "nau": 9, "नौ": 9,
    "das": 10, "दस": 10, "gyarah": 11, "ग्यारह": 11,
    "barah": 12, "baarah": 12, "बारह": 12,
    "terah": 13, "तेरह": 13, "chaudah": 14, "चौदह": 14,
    "pandrah": 15, "पंद्रह": 15, "solah": 16, "सोलह": 16,
    "satrah": 17, "सत्रह": 17, "atharah": 18, "अठारह": 18,
    "unnis": 19, "उन्नीस": 19, "bees": 20, "बीस": 20,
    "ikkees": 21, "इक्कीस": 21, "bais": 22, "बाईस": 22,
    "teis": 23, "तेईस": 23, "chaubees": 24, "चौबीस": 24,
    "pachis": 25, "पच्चीस": 25, "chhabbees": 26, "छब्बीस": 26,
    "sattais": 27, "सत्ताईस": 27, "atthais": 28, "athais": 28,
    "अट्ठाईस": 28, "untees": 29, "उनतीस": 29,
    "tees": 30, "तीस": 30, "ikattis": 31, "इकतीस": 31,
    "battis": 32, "बत्तीस": 32, "taintees": 33, "तैंतीस": 33,
    "chauntis": 34, "चौंतीस": 34, "पैंतीस": 35, "paintis": 35,
    "chhattis": 36, "छत्तीस": 36, "सैंतीस": 37,
    "अड़तीस": 38, "adtees": 38, "उनतालीस": 39, "untalis": 39,
    "chalis": 40, "चालीस": 40, "इकतालीस": 41, "बयालीस": 42,
    "तैंतालीस": 43, "चवालीस": 44, "पैंतालीस": 45, "छियालीस": 46,
    "सैंतालीस": 47, "अड़तालीस": 48, "उनचास": 49, "पचास": 50,
    "साठ": 60, "सत्तर": 70, "अस्सी": 80, "नब्बे": 90,
    "ninyanve": 99, "निन्यानवे": 99,
}
_SCALE = {"hundred": 100, "hundreds": 100, "sau": 100, "सौ": 100,
          "thousand": 1000, "thousands": 1000, "hazaar": 1000,
          "hazar": 1000, "हजार": 1000, "हज़ार": 1000,
          "lakh": 100000, "lac": 100000, "lakhs": 100000, "लाख": 100000,
    "hundred thousand": 100000, "crore": 10000000, "crores": 10000000,
          "करोड़": 10000000, "करोड": 10000000}
_SIZE_SUFFIX = {"size", "waist", "uk", "us", "eu", "number", "naap",
                "माप", "नाप", "साइज़", "साइज", "आकार", "inch", "inches",
                "इंच", "सेमी", "cm"}


def _size_number(value):
    """Return a canonical catalogue size for a spoken or numeric value."""
    if value in _HARD["size"]:
        return value
    if isinstance(value, (int, float)) and float(value).is_integer():
        canonical = str(int(value))
        if canonical in _HARD["size"]:
            return canonical
    if isinstance(value, (int, float)) and float(value).is_integer():
        canonical = str(int(value))
        if canonical in _SIZE_NUMBER_WORDS:
            return canonical
    return None


def _match(tokens, i, phrases):
    """Return the longest complete phrase beginning at i."""
    return max(
        (p for p in phrases if tokens[i:i + len(p)] == p),
        key=len, default=(),
    )


def _spoken(tokens, i):
    """Read a bounded run of cardinal words, with hundred/thousand scales."""
    start = i
    total = subtotal = current = 0
    previous = None
    while i < len(tokens):
        word = tokens[i]
        if (word in {"one", "ek"} and i + 1 < len(tokens)
                and tokens[i + 1] in {"more", "additional", "aur"}):
            break
        if "-" in word:
            left, right = word.split("-", 1)
            if current or left not in _TENS or not 0 < _UNITS.get(right, 0) < 10:
                break
            current = _TENS[left] + _UNITS[right]
        elif word in _SCALE and (current or subtotal):
            scale = _SCALE[word]
            if scale >= 1000 and (not total or scale >= 100000):
                base = subtotal + current
                total += base * scale
                subtotal = 0
            elif scale >= 1000 and total and scale < 100000:
                total += (subtotal + current) * scale
                subtotal = 0
            elif scale == 100 and not subtotal:
                subtotal = current * scale
            else:
                break
            current = 0
        elif (word == "and" and (total or subtotal) and not current
              and i + 1 < len(tokens) and tokens[i + 1] in (_UNITS.keys() | _TENS.keys())):
            pass
        else:
            number = _UNITS.get(word, _TENS.get(word, _HINDI.get(word)))
            if number is None or (current and not (previous in _TENS and number < 10)):
                break
            current += number
        previous = word
        i += 1
    return (total + subtotal + current, i) if i > start else (None, start)


def _amount(tokens, i):
    start = i
    if i < len(tokens) and tokens[i] in _CURRENCY:
        i += 1
    if i == len(tokens):
        return None, start
    if tokens[i] in {"saade", "saadhe", "saadhey", "sadhe", "साढ़े"}:
        if (i + 2 < len(tokens) and tokens[i + 1] in _HINDI
                and tokens[i + 2] in {"sau", "hazaar", "hazar"}):
            return int((_HINDI[tokens[i + 1]] + 0.5) * _SCALE[tokens[i + 2]]), i + 3
        return None, start
    if not _AMOUNT.fullmatch(tokens[i]):
        value, end = _spoken(tokens, i)
        if isinstance(value, float) and value.is_integer():
            value = int(value)
        return (value, end) if value else (None, start)
    raw = tokens[i].replace(",", "")
    scale = 1000 if raw.endswith("k") else 1
    if i + 1 < len(tokens) and tokens[i + 1] in {"k", "thousand", "hazaar", "hazar"}:
        scale = 1000
        i += 1
    value = float(raw.rstrip("k")) * scale
    if not 0 < value < float("inf"):
        return None, start
    return (int(value) if value.is_integer() else value), i + 1


def parse(words, *, final=False):
    """Return the current intent; confidence is heuristic, not a probability.

    Pending marks an observed but unfinished phrase, even at end of input.
    Ambiguous slots are omitted instead of turning alternatives into hard
    filters. Query text is rebuilt so superseded evidence cannot survive.
    """
    text = unicodedata.normalize("NFKC", " ".join(words)).casefold()
    tokens = tuple(_TOKEN.findall(text.replace("’", "'").replace("।", " ")))
    slots, conflicts, free = {}, set(), {}
    alternative_values = {}
    i = 0
    last = cue = repair = None
    last_end = cue_end = repair_end = -1
    free_anchor = slot_anchor = None
    explicit = False
    negative = contrast = alternative = False
    pending = False

    def put(key, value, end):
        nonlocal last, last_end, cue, repair, negative, contrast, alternative
        old = slots.get(key)
        if negative and contrast and old is not None and old != value:
            if cue == key:
                # A repeated explicit slot cue grounds the value as a
                # replacement: "blue, instead of colour black".
                slots[key] = value
                conflicts.discard(key)
                repair = None
                negative = False
            else:
                # An ungrounded contrast such as "blue, not red" preserves blue.
                repair = None
                negative = False
        elif negative and not (old is not None and old != value and not contrast):
            if old == value:
                slots.pop(key)
            # Keep a repair open: a rejected value is not a replacement.
            conflicts.add(key)
            negative = False
            repair = key
        elif alternative or (old is not None and old != value and repair is None):
            if old is not None:
                alternative_values.setdefault(key, [old])
                if value not in alternative_values[key]:
                    alternative_values[key].append(value)
            slots.pop(key, None)
            conflicts.add(key)
        else:
            if key not in conflicts or repair is not None:
                slots[key] = value
                conflicts.discard(key)
                if explicit and i in (repair_end, cue_end):
                    free.pop(free_anchor, None)
            repair = None
            negative = False
        last, contrast, alternative = key, False, False
        last_end = end
        if cue == key:
            cue = None

    while i < len(tokens):
        token = tokens[i]
        if token in {"us", "eu"}:
            size, end = _amount(tokens, i + 1)
            if size is not None:
                put("size", f"{token} {size}", end)
                i = end
                continue
        cue_key, phrase = max(
            ((key, _match(tokens, i, phrases)) for key, phrases in _CUES.items()),
            key=lambda pair: len(pair[1]),
        )
        if phrase:
            if (cue_key == "max_price" and phrase in {("max",), ("maximum",)}
                    and last == "max_price"):
                # A max suffix after an already parsed amount describes that
                # amount; it must not steal a preceding size such as "size 8, max 2k".
                i += len(phrase)
                continue
            repeated_value_before_cue = (
                cue_key == "colour" and last == "colour" and last_end == i)
            size_value_before_cue = (
                cue_key == "size" and last == "size" and i
                and (tokens[i - 1].isdigit() or tokens[i - 1] in _UNITS
                     or (tokens[i - 1],) in _LEX["size"]))
            if not (repeated_value_before_cue or size_value_before_cue):
                cue = cue_key
                cue_end = i + len(phrase)
            i += len(phrase)
            continue
        phrase = _match(tokens, i, _REPAIR)
        if token == "wait" and len(phrase) <= 1 and _match(tokens, i + 1, _REPAIR):
            phrase = ("wait",)
        if phrase:
            following_repair = bool(_match(tokens, i + 1, _REPAIR))
            post_price_negation = (
                phrase in {("nahi",), ("नहीं",)} and last == "max_price"
                and not following_repair and (
                    last_end == i or tokens[max(0, i - 2):i] in {
                        ("से", "ऊपर"), ("इससे", "ऊपर"), ("se", "upar"),
                        ("se", "zyada"), ("से", "ज़्यादा"), ("से", "ज्यादा")
                    }))
            if post_price_negation:
                i += len(phrase)
                continue
            if not repair or i != repair_end:
                # Anchor an explicit repair to the immediately preceding
                # evidence, not an unrelated slot mentioned earlier.
                free_anchor = i - 1 if i - 1 in free else None
                slot_anchor = last if last_end == i else None
                explicit = False
            explicit |= phrase in _EXPLICIT_REPLACEMENT
            repair_end = i + len(phrase)
            repair = cue or last or "*"
            alternative = False
            negative = (len(phrase) == 1 and phrase[0] in _NEGATIVE
                        or phrase in _NEGATION_CUES
                        or phrase == ("instead", "of"))
            contrast = phrase in {("not",), ("instead", "of")}
            i += len(phrase)
            continue
        # Lakh/crore expressions need compositional parsing: 3 lakh 50 thousand
        # is 350,000, not 300,050. Consume that structure before the generic
        # cardinal reader reaches the trailing scale word as free query text.
        if token in _UNITS or token in _HINDI or token.isdigit():
            base, base_end = _amount(tokens, i)
            if (base is not None and base_end < len(tokens)
                    and tokens[base_end] in {"lakh", "lac", "lakhs", "लाख",
                                             "crore", "crores", "करोड़", "करोड"}):
                scale = _SCALE[tokens[base_end]]
                value = base * scale
                end = base_end + 1
                remainder, remainder_end = _amount(tokens, end)
                if (remainder is not None and remainder_end < len(tokens)
                        and tokens[remainder_end] in _SCALE
                        and _SCALE[tokens[remainder_end]] <= 1000):
                    value += remainder * _SCALE[tokens[remainder_end]]
                    end = remainder_end + 1
                put("max_price", value, end)
                i = end
                continue
        if token in _ALTERNATIVE:
            alternative = True
            if last:
                conflicts.add(last)
                if last in slots:
                    alternative_values.setdefault(last, [slots[last]])
            i += 1
            continue
        if token in {"-", "$", "€", "£"}:
            amount, end = _amount(tokens, i + 1)
            if amount is not None:
                pending = True
                i = end
                continue

        amount, end = _amount(tokens, i)
        # In repair phrases like "actually ek aur requirement", ek/one is a
        # determiner, not a replacement price or size.
        if (amount is not None and token in {"ek", "one"} and end < len(tokens)
                and tokens[end] in {"aur", "more", "additional"}):
            amount = None
        if amount is not None:
            currency_end = end + (end < len(tokens) and tokens[end] in _CURRENCY)
            post = _match(tokens, currency_end, _POST_PRICE)
            size_suffix = end < len(tokens) and tokens[end] in _SIZE_SUFFIX
            size_post = (end + 1 < len(tokens) and tokens[end] == "se"
                         and tokens[end + 1] in _SIZE_SUFFIX)
            size_hint = cue == "size" or repair == "size" or size_suffix or size_post
            if (cue == "max_price" or (post and not size_hint) or token in _CURRENCY or
                    (currency_end > end and not size_hint)):
                put("max_price", amount, currency_end + len(post))
                i = currency_end + len(post)
                continue
            single_size_token = (end == i + 1 and
                                 (token.isdigit() or token in _UNITS or token in _HINDI))
            spoken_size_phrase = cue == "size" or repair == "size"
            if size_hint and (single_size_token or spoken_size_phrase):
                system = tokens[end] if size_suffix else None
                value = f"{system} {amount}" if system in {"us", "eu"} else str(amount)
                if system not in {"us", "eu"}:
                    value = _size_number(amount) or value
                suffix_length = 1 if size_suffix else 2 if size_post else 0
                put("size", value, end + suffix_length)
                i = end + suffix_length
                continue
            if repair == "max_price":
                put("max_price", amount, end)
                i = end
                continue

            # Plain catalogue size numbers are useful without an explicit cue.
            canonical_size = _size_number(amount)
            if canonical_size and end == i + 1 and token.isdigit():
                put("size", canonical_size, end)
                i = end
                continue

        key, phrase = max(
            ((key, _match(tokens, i, entries)) for key, entries in _LEX.items()),
            key=lambda pair: len(pair[1]),
        )
        if phrase:
            value = _LEX[key][phrase]
            end = i + len(phrase)
            if key == "colour":
                colours = [value]
                while end < len(tokens) and tokens[end] in _AND:
                    second = _match(tokens, end + 1, _LEX[key])
                    if not second:
                        pending |= end + 1 == len(tokens)
                        break
                    colours.append(_LEX[key][second])
                    end += 1 + len(second)
                value = " and ".join(dict.fromkeys(colours))
            put(key, value, end)
            i = end
            continue
        if token not in _FILLER and token not in _AND:
            tail = tokens[i:]
            incomplete = any(
                len(tail) < len(p) and p[:len(tail)] == tail
                for entries in (*_LEX.values(), *_CUES.values(), _POST_PRICE, _REPAIR)
                for p in entries
            )
            if incomplete or token in _CURRENCY or _AMOUNT.fullmatch(token):
                pending = True
            elif (token[0].isalpha() and not negative and not contrast and not alternative
                  and cue == "colour" and i == cue_end):
                # A named slot grounds the span, not the value. A new word
                # stays lexical unless it is in the exact catalogue vocabulary.
                put("colour", token, i + 1)
            elif (repair and explicit and i == repair_end and not cue
                  and not negative and not contrast and not alternative
                  and token[0].isalpha()):
                if slot_anchor in _LEX:
                    put(slot_anchor, token, i + 1)
                elif free_anchor is not None:
                    free.pop(free_anchor, None)
                    free[i] = token
                    repair = None
            elif not cue and not repair and not alternative:
                free[i] = token
        i += 1

    correction_pending = bool(repair)
    pending |= bool(cue or repair or alternative)
    ambiguous = bool(conflicts or alternative)
    if alternative:
        slots.pop(last, None)
    active = {key: value for key, value in slots.items() if key not in conflicts}
    filters = {key: value for key, value in active.items()
               if value in _HARD.get(key, ())}
    if ("size" in filters and "category" in filters
            and filters["size"] not in _SIZES.get(filters["category"], ())):
        del filters["size"]
    if "max_price" in slots and "max_price" not in conflicts:
        filters["max_price"] = slots["max_price"]
    terms = [str(active[key]) for key in ("brand", "colour", "category", "size")
             if key in active]
    query = " ".join(dict.fromkeys([*terms, *free.values()])).casefold()
    confidence = (0.0 if not query and not filters else
                  0.25 if pending or ambiguous else
                  0.85 if "category" in filters else 0.5)
    contextual = classify_context(tokens)
    ambiguous = ambiguous or contextual["ambiguous"]
    if ambiguous:
        confidence = min(confidence, 0.25)
    soft_preferences = {}
    preference_start = next((j for j, token in enumerate(tokens)
                             if token in {"preferably", "prefer", "preferiría"}), None)
    if preference_start is not None:
        for key, entries in _LEX.items():
            if key not in {"brand", "colour"}:
                continue
            for phrase, value in entries.items():
                if phrase and tokens[preference_start + 1:preference_start + 1 + len(phrase)] == phrase:
                    soft_preferences[key] = value
                    if filters.get(key) == value:
                        filters.pop(key, None)
                    break
    # End of input adds no lexical evidence and cannot close an open phrase.
    return dict(query=query, filters=filters, confidence=confidence,
                pending=pending, correction_pending=correction_pending,
                ambiguous=ambiguous,
                alternatives={key: values for key, values in alternative_values.items()
                              if key in conflicts},
                soft_preferences=soft_preferences)
