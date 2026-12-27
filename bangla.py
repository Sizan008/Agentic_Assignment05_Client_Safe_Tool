"""Bangla and Banglish questions for a keyword (BM25) search.

The notices are mostly English or Bangla, and BM25 only matches the same word.
So before searching, a question is rewritten: a known Bangla or Banglish word
becomes the English and Bangla words the notices use, and question words such as
"কবে" or "kobe" are dropped. Unknown words are kept as they are.

To teach it a word, add one line to GLOSSARY: (ways people say it, search words).
"""
from difflib import get_close_matches

from retrieval.text import tok_stem

GLOSSARY = [
    # exams and teaching
    ("পরীক্ষা porikkha porikha pariksha poriksha", "examination exam পরীক্ষা"),
    ("মিডটার্ম midtarm midtrm", "midterm"),
    ("ফাইনাল চূড়ান্ত chudanto churanto fainal", "final চূড়ান্ত"),
    ("রুটিন সময়সূচি somoysuchi shomoysuchi", "routine schedule সময়সূচি"),
    ("ক্লাস klas", "class ক্লাস"),
    ("টেস্ট", "test"),
    ("বাতিল batil", "cancelled বাতিল"),
    ("পিছিয়ে পিছানো সরানো পরিবর্তন pichiye pichano sorano poriborton", "moved revised postponed"),
    ("মেকআপ", "makeup"),
    ("ফলাফল রেজাল্ট folafol falafol rejalt", "results result published ফলাফল"),
    ("গ্রেড নম্বর nombor", "grade grades"),
    ("সেমিস্টার semistar", "semester সেমিস্টার"),
    ("সাপ্লিমেন্টারি", "supplementary"),
    ("কোর্স kors", "course কোর্স"),
    ("ল্যাব", "lab laboratory ল্যাব"),
    ("রুম কক্ষ kokkho", "room"),
    # exam office and staff
    ("ডিউটি duti", "duty"),
    ("পরিদর্শক পরিদর্শন poridorshok poridorshon ইনভিজিলেশন invijileshon", "invigilation invigilator"),
    ("রোস্টার তালিকা talika", "roster list"),
    ("প্রশ্নপত্র প্রশ্ন proshnopotro proshno prosno", "question papers প্রশ্ন"),
    ("পত্র potro", "paper"),
    ("জমা joma jama", "submit submission জমা"),
    ("শিক্ষক shikkhok sikkhok স্যার", "teachers faculty শিক্ষক"),
    ("শিক্ষার্থী ছাত্র shikkharthi chatro chhatro", "students শিক্ষার্থী"),
    ("কমিটি", "committee কমিটি"),
    ("মিটিং সভা sobha shobha", "meeting"),
    ("গোপনীয় goponio goponiyo", "confidential"),
    # office business
    ("ফি", "fee fees ফি"),
    ("টাকা taka", "taka টাকা"),
    ("বৃত্তি britti brritti স্কলারশিপ skolarship", "scholarship stipend merit বৃত্তি"),
    ("উপবৃত্তি upobritti স্টাইপেন্ড", "stipend"),
    ("ভর্তি vorti bhorti", "admission ভর্তি"),
    ("নিবন্ধন রেজিস্ট্রেশন nibondhon rejistreshon", "registration register নিবন্ধন"),
    ("ফরম forom", "form ফরম"),
    ("আবেদন abedon", "application apply আবেদন"),
    ("তারিখ tarikh tarik", "date তারিখ"),
    ("ডেডলাইন", "deadline last date"),
    ("ছুটি chuti chhuti", "holiday vacation closed ছুটি"),
    ("বন্ধ bondho bondo", "closed বন্ধ"),
    ("শীতকালীন shitkalin শীত", "winter শীতকালীন"),
    ("বিজয় bijoy", "victory বিজয়"),
    ("দিবস dibos dibosh", "day দিবস"),
    ("লাইব্রেরি laibreri গ্রন্থাগার", "library books"),
    ("বই boi", "books"),
    ("হল আবাসিক abasik", "hall residential হল আবাসিক"),
    ("সিট", "seat সিট"),
    ("বরাদ্দ boraddo", "allocation বরাদ্দ"),
    ("বাস", "bus বাস"),
    ("পরিচয়পত্র porichoypotro porichoy আইডি", "ID identity card পরিচয়পত্র"),
    ("হারানো harano hariye", "lost হারানো"),
    ("ইন্টার্নশিপ", "internship industry attachment placement"),
    ("থিসিস", "thesis"),
    ("প্রজেক্ট", "project"),
    ("রিপোর্ট", "report"),
    ("সেমিনার", "seminar"),
    ("ওয়ার্কশপ কর্মশালা kormoshala", "workshop"),
    ("ওয়াইফাই waifai", "Wi-Fi network"),
    ("আচরণবিধি acharonbidhi", "rules আচরণবিধি"),
    ("ক্লাব klab", "club ক্লাব"),
    ("প্রতিযোগিতা protijogita protiyogita", "contest competition প্রতিযোগিতা"),
    # equipment loans
    ("ফেরত ferot ferat ferut", "return ফেরত"),
    ("ধার dhar", "loan borrowed ধার"),
    ("থার্মাল tharmal", "thermal থার্মাল"),
    ("ক্যামেরা kamera camara", "camera ক্যামেরা"),
    ("অসিলোস্কোপ osiloskop", "oscilloscope"),
    ("রাস্পবেরি", "raspberry"), ("পাই", "pi"),
    ("ড্রয়িং", "drawing"), ("ট্যাবলেট tablet", "tablet"),
    ("লজিক", "logic"), ("অ্যানালাইজার", "analyser"),
    ("ভিআর", "VR"), ("হেডসেট", "headset"),
    ("থ্রিডি", "3D"), ("প্রিন্টার", "printer"), ("স্পুল", "spool"),
    ("সোল্ডারিং", "soldering"), ("স্টেশন", "station"),
    ("নেটওয়ার্ক", "network"), ("সুইচ", "switch"),
    ("আরডুইনো", "arduino"), ("গ্রাফিক্স", "graphics"), ("কার্ড", "card"),
    ("প্রজেক্টর", "projector"), ("ওয়েবক্যাম", "webcam"), ("রাউটার", "router"),
    ("মাল্টিমিটার", "multimeter"), ("পাওয়ার", "power"), ("ব্যাংক", "bank"),
    ("মাইক্রোফোন", "microphone"), ("রিডার", "reader"), ("বারকোড", "barcode"),
    ("স্ক্যানার", "scanner"), ("ট্রাইপড", "tripod"), ("স্মার্ট", "smart"),
    ("বোর্ড", "board"), ("পেন", "pen"), ("ইউএসবি", "USB"), ("হাব", "hub"),
    ("ড্রোন", "drone"), ("সেন্সর", "sensor"), ("প্যাক", "pack"),
    ("ল্যাপটপ", "laptop"), ("চার্জার", "charger"), ("কিবোর্ড", "keyboard"),
    ("মনিটর", "monitor"), ("স্ট্যান্ড", "stand"), ("এনএফসি", "NFC"),
    ("জিপিইউ", "GPU"), ("সার্ভার", "server"), ("লগইন", "login"),
    ("রোবট", "robot"), ("আর্ম", "arm"), ("এফপিজিএ", "FPGA"),
    ("সিগন্যাল", "signal"), ("জেনারেটর", "generator"), ("কিট", "kit"),
    # course codes and months as spoken
    ("সিএসই", "CSE"), ("এমএসএসই", "MSSE"), ("বিএসএসই", "BSSE বিএসএসই"),
    ("জানুয়ারি", "january জানুয়ারি"), ("ডিসেম্বর", "december ডিসেম্বর"),
    ("নভেম্বর", "november নভেম্বর"),
    ("১ম প্রথম prothom", "1st ১ম"), ("২য় দ্বিতীয় ditiyo", "2nd ২য়"),
    ("৩য় তৃতীয় tritiyo", "3rd ৩য়"), ("৪র্থ চতুর্থ choturtho", "4th"),
    ("৫ম পঞ্চম ponchom", "5th ৫ম"), ("৭ম সপ্তম soptom shoptom", "7th"),
    ("৮ম অষ্টম oshtom", "8th"),
]

# Question words and grammar that match almost every notice.
STOPWORDS = (
    "কবে কখন কোথায় কত কী কি কে কার কোন কোনটা আছে হবে হয় হলো দিতে দেওয়া দিবো করতে করবো করব করা "
    "যাবে লাগবে এর ও এবং থেকে মধ্যে জন্য আমার আমাদের একটু বলো বলুন জানাও জানতে চাই নিয়ে নোটিশ শেষ "
    "kobe kokhon kothay koto kivabe ki ke kar kon konta ache achhe hobe hoy holo dite dibo dewa "
    "korte korbo kora jabe lagbe er r e te ta ti gulo theke moddhe jonno amar amader ektu "
    "bolo bolun janao jante chai niye notish shesh"
)


def _words(text):
    return tok_stem(text)


_STOP = set(_words(STOPWORDS))
_TERMS = {}
for _said, _search in GLOSSARY:
    for _w in _words(_said):
        _TERMS[_w] = _search
_LATIN = [w for w in _TERMS if w.isascii()]
_SUFFIXES = ("gulo", "der", "er", "ta", "ti", "te", "r", "e")


def _lookup(word, known):
    """Search words for `word`, or None. Tries Banglish endings, then close spellings."""
    if word in _TERMS:
        return _TERMS[word]
    if not word.isascii() or word in known or not word.isalpha():
        return None
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and word[:-len(suffix)] in _TERMS:
            return _TERMS[word[:-len(suffix)]]
    if len(word) >= 5:
        close = get_close_matches(word, _LATIN, n=1, cutoff=0.8)
        if close:
            return _TERMS[close[0]]
    return None


def expand(query, known=frozenset()):
    """Rewrite a question for keyword search. `known` = words that occur in the notices."""
    out = []
    for word in _words(query):
        if word in _STOP:
            continue
        out.append(_lookup(word, known) or word)
    return " ".join(out) or query
