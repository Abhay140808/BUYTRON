"""Curated shopping-request negation and self-repair cue phrases.

These are advisory stop-policy signals, not product filters. They are phrase
patterns rather than a claim that every listed word is an unambiguous cue.
At a prefix that matches only the beginning of a phrase, callers can use the
lower-strength onset signal to buy time for the next word.
"""

import re


# Phrase sets were expanded from BUYTRON's observed shopping vocabulary and
# public descriptions of Hindi negation and conversational repair. They are
# curated coverage candidates, not frequency-ranked or human-validated data.
EN_NEGATION = tuple(line for line in """
don't include the black colour
leave out the navy shade
keep red off the list
remove the green option
exclude shirts from my choices
do not show me any backpacks
I am not looking for a watch
I do not want a pair of sandals
skip products from that brand
avoid anything in beige
without a hood on the jacket
no leather-looking wallets
not above my stated budget
never go beyond that price
don't exceed my price limit
keep the cost below the cap
the brand must not be Nike
I won't consider that colour
that size is out of the question
cross XXL off the size list
don't return the first category
leave that product type out
I can rule out the silver one
the grey version is not acceptable
no more yellow items please
do not pick a dress for me
not the slim-fit style
skip the extra-large size
I don't need a branded item
avoid the bright shades entirely
exclude this model from results
keep this one out of the shortlist
that price range does not work
I cannot spend over this amount
don't show options costing more
not interested in a handbag
leave the printed pattern out
remove the cropped style
I would rather not see boots
do not use that colour filter
don't treat that word as a brand
the previous size is no longer wanted
take this colour off my request
omit products without sleeves
I am ruling out that material
there should be zero red options
none of those brands will do
that category is not what I want
do not keep the earlier preference
please filter that option away
""".splitlines() if line.strip())

EN_REPAIR = tuple(line for line in """
I need to correct the colour
let me replace the size
change the brand to Northweft
switch the category to hoodies
I gave the wrong colour earlier
I said navy by mistake
that size should have been medium
make it the smaller size instead
use olive in place of grey
replace the old budget with this one
I meant the other product type
my intended brand was Roadster
I have changed my size choice
the colour I want is actually maroon
revise the maximum price upward
please amend the category I named
I need to update that filter
my earlier shade was a slip
I misspoke about the shoe size
take my latest size as correct
the new colour overrides the first
switch back to the original brand
on reflection choose the other shade
I want the opposite size now
correct that to a t-shirt
substitute a backpack for the handbag
make the budget figure lower
increase the price ceiling to this
I should have asked for jeans
I meant sneakers, not sandals
sorry, the brand name was wrong
let me fix what I just said
I want to revise my product choice
replace that filter with a colour
change my request to a lighter shade
that should read size extra large
I gave you the wrong price limit
please undo my last colour choice
use the revised brand preference
I want to amend the earlier detail
I need the alternate category now
switch my request from black to white
the first colour was not my final choice
I have corrected the size specification
take the updated budget as final
I changed my mind about the material
let me restate the product type
that was a typo; use navy
please replace the previous preference
I am taking back that first detail
""".splitlines() if line.strip())

HI_NEGATION = tuple(line for line in """
काले रंग वाला विकल्प मत दिखाइए
नेवी रंग को सूची से हटा दीजिए
लाल शेड शामिल मत कीजिए
हरे रंग के उत्पाद न रखें
शर्ट को खोज में शामिल न करें
मुझे बैकपैक बिल्कुल नहीं चाहिए
मैं घड़ी नहीं ढूँढ रहा हूँ
सैंडल वाले विकल्प मत दिखाना
उस ब्रांड के उत्पाद छोड़ दीजिए
बेज रंग से बचना है
जैकेट में हुड नहीं होना चाहिए
बटुआ चमड़े जैसा न दिखे
मेरी तय कीमत से ऊपर न जाएँ
उस बजट की सीमा पार मत करें
कीमत इससे अधिक नहीं होनी चाहिए
कुल खर्च सीमा के अंदर रखें
नाइकी ब्रांड नहीं चाहिए
वह रंग मुझे मंजूर नहीं है
वह साइज़ मेरी पसंद में नहीं है
डबल एक्सएल को सूची से काट दें
पहली बताई श्रेणी मत चुनें
उस तरह का उत्पाद हटा दें
चाँदी वाला विकल्प रहने दीजिए
स्लेटी रंग स्वीकार नहीं है
पीले रंग की चीजें मत दिखाएँ
मेरे लिए ड्रेस न चुनें
पतली फिटिंग नहीं चाहिए
एक्स्ट्रा लार्ज साइज़ छोड़ दें
ब्रांड वाला सामान जरूरी नहीं है
चमकीले रंग बिल्कुल न दिखाएँ
इस मॉडल को नतीजों से हटाएँ
इसे छोटी सूची में मत रखें
वह कीमत मेरे लिए ठीक नहीं है
मैं इतनी अधिक रकम नहीं दे सकता
महंगे विकल्प मत दिखाइए
हैंडबैग में मेरी रुचि नहीं है
छपा हुआ डिज़ाइन नहीं चाहिए
छोटी लंबाई वाली फिटिंग हटा दें
जूते के बूट न दिखाएँ
वह रंग फ़िल्टर मत लगाइए
उस शब्द को ब्रांड मत समझिए
पुराना साइज़ अब नहीं चाहिए
मेरी माँग से वह रंग निकालें
बिना बाँह वाले उत्पाद न दिखाएँ
उस कपड़े से बने विकल्प नहीं चाहिए
लाल रंग का एक भी विकल्प न हो
उनमें से कोई ब्रांड ठीक नहीं
यह श्रेणी मेरी माँग नहीं है
पहली वाली पसंद अब मत रखें
उस विकल्प को छाँटकर हटा दें
""".splitlines() if line.strip())

HI_REPAIR = tuple(line for line in """
मुझे रंग की बात सुधारनी है
साइज़ को बदल दीजिए
ब्रांड की जगह नॉर्थवीफ़ रखें
श्रेणी को हुडी कर दीजिए
मैंने पहले रंग गलत बताया था
नेवी मैंने गलती से कहा
मेरा मतलब मध्यम साइज़ था
उसकी जगह छोटा साइज़ कर दें
स्लेटी की जगह ऑलिव लगाएँ
पुराना बजट हटाकर यह रखें
मेरा आशय दूसरी श्रेणी से था
मुझे रोडस्टर ब्रांड चाहिए था
मैंने साइज़ की पसंद बदल दी है
जो रंग चाहिए वह मरून है
अधिकतम कीमत को थोड़ा बढ़ाएँ
मेरी बताई श्रेणी ठीक कर दें
उस फ़िल्टर को अपडेट करना है
पहले वाला शेड गलती से बोला
जूते का साइज़ मैंने गलत बताया
अब मेरा नया साइज़ सही मानें
नया रंग पहली पसंद की जगह लेगा
पहले वाला ब्रांड फिर से रखें
सोचकर दूसरा शेड चुनना है
अब उल्टा साइज़ चाहिए
उसे टी-शर्ट लिखें
हैंडबैग की जगह बैकपैक रखें
बजट की रकम कम कर दें
कीमत की सीमा यहाँ तक बढ़ाएँ
मुझे जीन्स कहना था
सैंडल नहीं, स्नीकर्स चाहिए
माफ़ कीजिए, ब्रांड का नाम गलत था
एक पल, मेरी पिछली बात बदलनी है
अभी कही बात ठीक करूँगा
उत्पाद की पसंद बदलनी है
उस फ़िल्टर की जगह रंग लगाएँ
अब हल्का शेड चाहिए
साइज़ एक्स्ट्रा लार्ज लिखना था
कीमत की सीमा गलत बता दी
पिछली रंग वाली पसंद वापस लें
बदली हुई ब्रांड पसंद रखें
पहले वाली जानकारी सुधारनी है
अब दूसरी श्रेणी चाहिए
काले की जगह सफेद चुनें
पहला रंग अंतिम पसंद नहीं था
साइज़ की जानकारी ठीक कर दी है
नया बजट ही अंतिम मानें
कपड़े को लेकर राय बदल गई
उत्पाद का प्रकार फिर बताता हूँ
वह टाइपिंग गलती थी, नेवी रखें
पुरानी पसंद को नई से बदलें
""".splitlines() if line.strip())

HINGLISH_NEGATION = tuple(line for line in """
black colour ko list mein mat rakho
navy shade ko search se hatao
red option include nahi karna
green products mat dikhana
shirts meri search mein nahi chahiye
mujhe backpack bilkul nahi lena
watch ke options nahi dikhane
sandals ko results mein skip karo
us brand ke items mat lana
beige colour avoid karna hai
jacket par hood nahi hona chahiye
wallet leather jaisa nahi chahiye
meri budget limit cross mat karna
price is amount se upar nahi jaana
cost cap ke bahar bilkul nahi
spending limit ke andar rakhna
Nike brand nahi lena mujhe
woh shade acceptable nahi hai
ye size meri choice nahi hai
XXL ko options se hata do
pehli category mat select karo
woh product type nahi chahiye
silver wala option rehne do
grey colour mere liye nahi hai
yellow items show mat karo
dress mere liye mat choose karo
slim fit nahi lena hai
extra large size skip kar do
branded product zaroori nahi
bright shades avoid hi karna
is model ko results se exclude karo
isko shortlist mein mat rakho
woh price range suit nahi karti
itna paisa spend nahi kar sakta
costly items mat dikhana
handbag mein interest nahi hai
printed pattern nahi chahiye
cropped fitting ko hata do
boots ke options nahi dikhane
woh colour filter apply mat karo
is word ko brand mat samajhna
pehla size ab nahi chahiye
meri request se shade remove karo
sleeveless items mat lana
us fabric ka product nahi chahiye
red option ek bhi mat dena
in brands mein se koi nahi
ye category meri requirement nahi
old preference ab mat rakhna
us choice ko filter out karo
""".splitlines() if line.strip())

HINGLISH_REPAIR = tuple(line for line in """
colour wali baat correct karni hai
size ko replace kar do
brand Northweft kar dena
category hoodies set karo
maine pehle colour galat bola
navy maine mistake se kaha
mera matlab medium size tha
small size kar do uski jagah
grey ke badle olive rakhna
old budget hata ke yeh daalo
meri intention dusri category thi
Roadster brand chahiye tha mujhe
maine size choice change ki hai
jo colour mujhe chahiye maroon hai
maximum price thoda badha do
category detail ko fix karna
woh filter update karna padega
pehla shade galti se bol diya
shoe size maine wrong bataya
ab new size ko sahi samjho
new colour first choice ko replace karega
old brand ko wapas set karo
soch ke dusra shade choose kiya
ab opposite size chahiye
usko t-shirt likho
handbag ki jagah backpack do
budget amount ko kam karna
price limit yahan tak badhao
mujhe jeans kehna tha
sandals nahi, sneakers chahiye
sorry brand name wrong tha
ek minute, rang badal do
galti se bola colour silver
ruko dusra wala colour gold
mera matlab tha colour kala
abhi jo bola usko correct karun
product preference change karni hai
us filter ki jagah colour lagao
ab lighter shade lena hai
size extra large likhna tha
price cap maine galat bataya
last colour choice undo kar do
updated brand preference rakhna
pehle wali detail amend karni hai
ab alternate category chahiye
black nahi white select karo
first colour final choice nahi thi
size specification fix kar di hai
new budget ko final samjho
fabric ke baare mein mind badal gaya
product type dobara batata hoon
woh typo tha, navy rakhna
old preference ko new se replace karo
""".splitlines() if line.strip())

# Clear a pending correction without requiring a new slot value. Each cue is a
# complete statement that cancels the repair, confirms the existing choice, or
# asks BUYTRON to continue with the unchanged filters.
EN_CUE_RELEASE = tuple(line for line in """
never mind, keep my original choice
forget that correction and leave it unchanged
cancel that change and keep the previous selection
do not change anything after all
actually the first choice is right
my earlier choice still stands
keep it exactly as it was before
leave the current filters alone
no update is needed, continue with this choice
that was just a pause, carry on
ignore that interruption and keep the same item
ignore my last cue, I am not changing the product
withdraw my request to change the product
there is no correction, keep the black one
I was only hesitating, keep the current choice
I do not want to alter that selection
stay with the current size
retain the existing colour
leave the brand as already chosen
the same category is still right
keep the earlier product constraints
do not apply a revision after all
no need to replace the current option
continue with the chosen shade
the existing filter is correct
keep Northweft selected as before
keep this exact product choice
I take back the request to change it
leave everything as already selected
go ahead with the unchanged request
""".splitlines() if line.strip())

HI_CUE_RELEASE = tuple(line for line in """
रहने दीजिए, मेरी पहली पसंद ही रखें
उस सुधार को छोड़ें, पहले जैसा रहने दें
बदलाव रद्द करें, पिछली पसंद रखें
अब कुछ भी बदलने की ज़रूरत नहीं
पहली पसंद ही सही है
मेरी पहले वाली पसंद कायम रखें
इसे बिल्कुल पहले जैसा रखें
मौजूदा फ़िल्टर वैसे ही रहने दें
कोई बदलाव नहीं चाहिए, इसी पसंद के साथ आगे बढ़ें
वह बस एक विराम था, जारी रखें
उस रुकावट को छोड़कर यही उत्पाद रखें
मेरे पिछले संकेत को अनदेखा करें, उत्पाद नहीं बदलना
उत्पाद बदलने की बात वापस लेता हूँ
कोई सुधार नहीं करना, काला वाला ही रखें
मैं बस सोच रहा था, यही पसंद रखें
मैं उस चयन को बदलना नहीं चाहता
मौजूदा साइज़ ही रहने दें
पहले वाला रंग बनाए रखें
पहले चुना ब्रांड ही रहने दें
यही श्रेणी अभी भी सही है
पहले वाली उत्पाद की शर्तें रखें
अब संशोधन लागू मत करें
मौजूदा विकल्प बदलने की ज़रूरत नहीं
चुना हुआ शेड ही रखें
पहला फ़िल्टर सही है
नॉर्थवीफ़ को पहले की तरह रखें
इसी उत्पाद को चुना रहने दें
बदलने की बात वापस लेता हूँ
जो चुना है वही सब रहने दें
बिना बदलाव वाली माँग पर आगे बढ़ें
""".splitlines() if line.strip())

HINGLISH_CUE_RELEASE = tuple(line for line in """
rehne do, meri original choice hi rakho
woh correction cancel karo aur pehle jaisa chhodo
change cancel karke previous selection rakho
ab kuch bhi change mat karna
first choice hi sahi hai
meri pehle wali choice abhi bhi theek hai
isko bilkul same as before rakho
current filters ko waise hi rehne do
koi update nahi chahiye, isi choice se continue karo
woh bas pause tha, aage chalo
us interruption ko ignore karke same item rakho
mera last cue ignore karo, product change nahi karna
product change karne ki request wapas leta hoon
koi correction nahi, black wala hi rakho
main bas soch raha tha, current choice rakho
main us selection ko alter nahi karna chahta
current size ko hi rehne do
existing colour ko retain karo
brand ko pehle jaisa hi rehne do
same category abhi bhi correct hai
earlier product constraints hi rakho
revision apply mat karo ab
current option replace karne ki zaroorat nahi
chosen shade ke saath continue karo
existing filter correct hai
Northweft ko pehle jaisa selected rakho
isi exact product choice ko rakho
change karne wali baat wapas leta hoon
jo select kiya hai sab waise hi rehne do
unchanged request ke saath proceed karo
""".splitlines() if line.strip())


GROUPS = {
    "en": {"negation": EN_NEGATION, "repair": EN_REPAIR},
    "hi": {"negation": HI_NEGATION, "repair": HI_REPAIR},
    "hinglish": {"negation": HINGLISH_NEGATION, "repair": HINGLISH_REPAIR},
}
CUE_RELEASE_GROUPS = {
    "en": EN_CUE_RELEASE,
    "hi": HI_CUE_RELEASE,
    "hinglish": HINGLISH_CUE_RELEASE,
}

# Repair heads count as partial-phrase onsets. "I" is included at the user's
# request as a deliberately weak English signal: alone it does not establish
# a correction. Onset signals never act as hard parser filters.
REPAIR_ONSET_TOKENS = frozenset((
    "i", "actually", "sorry", "oops", "correction", "revise", "instead",
    "change", "galti", "गलती", "ruko", "रुको", "arre", "अरे",
    "badal", "बदल", "matlab", "मतलब", "sudhaar", "सुधार", "ek",
    "एक", "mera", "wait", "hold", "rather", "update", "misspoke",
))
NEGATION_ONSET_TOKENS = frozenset((
    "don't", "dont", "not", "never", "avoid", "exclude", "skip",
    "without", "omit", "none", "cannot", "won't", "wont", "leave",
    "मत", "नहीं", "न", "ना", "बिना", "नहीं", "mat", "nahi", "nahin",
    "na", "bina", "bilkul",
))


def normalize(text):
    """Normalize punctuation and case while preserving Hindi characters."""
    return re.findall(r"[\w]+(?:['’][\w]+)?", str(text).casefold(), re.UNICODE)


def validate_groups():
    """Return a validation summary; reject accidental duplicate entries."""
    result = {}
    for language, kinds in GROUPS.items():
        all_phrases = []
        counts = {}
        for kind, phrases in kinds.items():
            normalized = [tuple(normalize(phrase)) for phrase in phrases]
            if any(not phrase for phrase in normalized):
                raise ValueError(f"Empty cue in {language}/{kind}")
            if len(set(normalized)) != len(normalized):
                raise ValueError(f"Repeated literal cue in {language}/{kind}")
            counts[kind] = len(phrases)
            all_phrases.extend(normalized)
        if len(set(all_phrases)) != len(all_phrases):
            raise ValueError(f"Cue duplicated across types in {language}")
        result[language] = counts
        releases = [tuple(normalize(phrase)) for phrase in CUE_RELEASE_GROUPS[language]]
        if len(set(releases)) != len(releases):
            raise ValueError(f"Repeated literal cue in {language}/release")
        if set(releases) & set(all_phrases):
            raise ValueError(f"Cue repeated across activation/release in {language}")
        result[language]["release"] = len(releases)
    return result


_LATCH_REPAIR_TOKENS = frozenset((
    "actually", "sorry", "oops", "correction", "correct", "revise", "revision",
    "instead", "change", "changed", "wrong", "mistake", "misspoke", "meant",
    "mean", "wait", "hold", "ruko", "rukiye", "galti", "galat", "arre",
    "badal", "badle", "sudhaar", "sudhar", "matlab", "darasal", "रुको",
    "रुकिए", "गलती", "गलत", "अरे", "बदल", "सुधार", "मतलब", "दरअसल",
))
_LATCH_NEGATION_TOKENS = frozenset((
    "no", "not", "never", "neither", "without", "exclude", "avoid", "omit",
    "nahi", "nahin", "nai", "mat", "na", "नहीं", "न", "ना", "मत", "बिना",
))


def _suffix_matches(words, phrases, *, window=16):
    tokens = [token for word in words[-window:] for token in normalize(word)]
    for phrase in phrases:
        parts = normalize(phrase)
        if parts and len(parts) <= len(tokens) and tuple(tokens[-len(parts):]) == tuple(parts):
            return True
    return False


def cue_latch_signal(words, *, parser_pending=False):
    """Return an explicit repair/negation signal to latch, or None.

    Generic pronouns and hesitation words are excluded as one-token hard cues;
    they remain available to the learned model as weak risk features.
    """
    if parser_pending:
        return "repair"
    tokens = [token for word in words[-16:] for token in normalize(word)]
    if not tokens:
        return None
    last = tokens[-1]
    if last in _LATCH_REPAIR_TOKENS:
        return "repair"
    if last in _LATCH_NEGATION_TOKENS:
        return "negation"
    if _suffix_matches(words, (*EN_REPAIR, *HI_REPAIR, *HINGLISH_REPAIR)):
        return "repair"
    if _suffix_matches(words, (*EN_NEGATION, *HI_NEGATION, *HINGLISH_NEGATION)):
        return "negation"
    return None


def cue_release_signal(words):
    """Whether the latest complete phrase explicitly dismisses a cue."""
    return _suffix_matches(words, (*EN_CUE_RELEASE, *HI_CUE_RELEASE,
                                   *HINGLISH_CUE_RELEASE))


def cue_status(words, kind, window=8):
    """Return (recent_completion, current_completion, onset) for recent phrases.

    An onset means observed words end midway through a phrase. It is a weak
    risk hint only; it must never negate a product or force a parser slot.
    """
    language_groups = (EN_NEGATION, HI_NEGATION, HINGLISH_NEGATION) if kind == "negation" else (
        EN_REPAIR, HI_REPAIR, HINGLISH_REPAIR)
    groups = tuple(phrase for language_group in language_groups
                   for phrase in language_group)
    tokens = [token for word in words[-window:] for token in normalize(word)]
    completed_recent = False
    completed_current = False
    onset = False
    for phrase in groups:
        parts = normalize(phrase)
        if not parts:
            continue
        width = len(parts)
        if width <= len(tokens):
            for start in range(len(tokens) - width + 1):
                if tuple(tokens[start:start + width]) == tuple(parts):
                    completed_recent = True
                    completed_current |= start + width == len(tokens)
        # Only a partial phrase at the newest prefix can predict what comes next.
        onset_tokens = REPAIR_ONSET_TOKENS if kind == "repair" else NEGATION_ONSET_TOKENS
        onset_sizes = range(1, min(width - 1, len(tokens)) + 1)
        if (parts[0] in onset_tokens and any(
                tuple(tokens[-size:]) == tuple(parts[:size]) for size in onset_sizes)):
            onset = True
    return completed_recent, completed_current, onset
