"""Conservative, dependency-free English inflection grouping for teaching.

This is a small, editable lexicon, not a contextual POS tagger. Unknown or
ambiguous spellings stay unchanged rather than being blindly stemmed.
"""
from __future__ import annotations

# Regular families are explicit so that spelling changes can be reviewed.
# These are original teaching examples, not an official exam vocabulary list.
REGULAR_FAMILIES = {
    "walk": "walks walked walking",
    "talk": "talks talked talking",
    "visit": "visits visited visiting",
    "learn": "learns learned learning learnt",
    "play": "plays played playing",
    "work": "works worked working",
    "help": "helps helped helping",
    "ask": "asks asked asking",
    "want": "wants wanted wanting",
    "need": "needs needed needing",
    "look": "looks looked looking",
    "listen": "listens listened listening",
    "watch": "watches watched watching",
    "wash": "washes washed washing",
    "finish": "finishes finished finishing",
    "start": "starts started starting",
    "stay": "stays stayed staying",
    "enjoy": "enjoys enjoyed enjoying",
    "study": "studies studied studying",
    "try": "tries tried trying",
    "carry": "carries carried carrying",
    "cry": "cries cried crying",
    "stop": "stops stopped stopping",
    "plan": "plans planned planning",
    "travel": "travels travelled traveling travelling traveled",
    "like": "likes liked liking",
    "live": "lives lived living",
    "dance": "dances danced dancing",
    "move": "moves moved moving",
    "hope": "hopes hoped hoping",
    "close": "closes closed closing",
    "change": "changes changed changing",
    "phone": "phones phoned phoning",
    "invite": "invites invited inviting",
    "answer": "answers answered answering",
    "open": "opens opened opening",
    "order": "orders ordered ordering",
    "arrive": "arrives arrived arriving",
    "decide": "decides decided deciding",
    "explain": "explains explained explaining",
    "remember": "remembers remembered remembering",
    "use": "uses used using",
    "wait": "waits waited waiting",
    "cook": "cooks cooked cooking",
    "clean": "cleans cleaned cleaning",
    "shop": "shops shopped shopping",
    "jump": "jumps jumped jumping",
    "smile": "smiles smiled smiling",
    "laugh": "laughs laughed laughing",
    "agree": "agrees agreed agreeing",
    "report": "reports reported reporting",
    "school": "schools",
    "museum": "museums",
    "book": "books",
    "student": "students",
    "teacher": "teachers",
    "friend": "friends",
    "class": "classes",
    "box": "boxes",
    "bottle": "bottles",
    "jacket": "jackets",
    "family": "families",
    "country": "countries",
    "city": "cities",
    "story": "stories",
    "party": "parties",
    "library": "libraries",
    "bus": "buses",
    "trip": "trips",
    "activity": "activities",
    "question": "questions",
    "example": "examples",
    "word": "words",
    "picture": "pictures",
    "holiday": "holidays",
}

IRREGULAR_FAMILIES = {
    "be": "am is are was were been being",
    "have": "has had having",
    "do": "does did done doing",
    "go": "goes went gone going",
    "come": "comes came coming",
    "take": "takes took taken taking",
    "give": "gives gave given giving",
    "make": "makes made making",
    "get": "gets getting got gotten",
    "eat": "eats ate eaten eating",
    "drink": "drinks drank drunk drinking",
    "write": "writes wrote written writing",
    "read": "reads reading",
    "speak": "speaks spoke spoken speaking",
    "meet": "meets met meeting",
    "buy": "buys bought buying",
    "bring": "brings brought bringing",
    "teach": "teaches taught teaching",
    "catch": "catches caught catching",
    "run": "runs ran running",
    "swim": "swims swam swum swimming",
    "fly": "flies flew flown flying",
    "sit": "sits sat sitting",
    "stand": "stands stood standing",
    "send": "sends sent sending",
    "put": "puts putting",
    "sleep": "sleeps slept sleeping",
    "feel": "feels felt feeling",
    "tell": "tells told telling",
    "understand": "understands understood understanding",
    "know": "knows knew known knowing",
    "see": "sees saw seen seeing",
    "find": "finds found finding",
    "leave": "leaves left leaving",
    "fall": "falls fell fallen falling",
    "rise": "rises rose risen rising",
    "choose": "chooses chose chosen choosing",
    "think": "thinks thought thinking",
    "drive": "drives drove driven driving",
    "ride": "rides rode ridden riding",
    "begin": "begins began begun beginning",
    "forget": "forgets forgot forgotten forgetting",
    "wear": "wears wore worn wearing",
    "hear": "hears heard hearing",
    "lose": "loses lost losing",
    "win": "wins won winning",
    "keep": "keeps kept keeping",
    "pay": "pays paid paying",
    "build": "builds built building",
    "sell": "sells sold selling",
    "grow": "grows grew grown growing",
    "draw": "draws drew drawn drawing",
    "sing": "sings sang sung singing",
    "child": "children",
    "man": "men",
    "woman": "women",
    "tooth": "teeth",
    "foot": "feet",
    "mouse": "mice",
}

# A form may have several plausible lemmas without context. Keep such forms
# separate rather than silently choosing a wrong meaning.
AMBIGUOUS = {"saw", "left", "found", "fell", "rose", "better", "best",
             "lives", "flies", "felt", "drunk", "meeting", "reading", "leaves", "thought", "lost",
             "writing", "being", "making", "shopping", "living", "meaning",
             "building", "news", "physics", "series", "species"}

FAMILY_MAP = {
    form: lemma
    for families in (REGULAR_FAMILIES, IRREGULAR_FAMILIES)
    for lemma, forms in families.items()
    for form in forms.split()
    if form not in AMBIGUOUS
}


def normalize(word: str) -> str:
    """Return a known base form, or preserve the original spelling."""
    return FAMILY_MAP.get(word, word)


def known_forms(base: str) -> set[str]:
    """Return candidate spellings; include flagged ambiguous forms for review."""
    forms = {base}
    for families in (REGULAR_FAMILIES, IRREGULAR_FAMILIES):
        forms.update(families.get(base, "").split())
    return forms
