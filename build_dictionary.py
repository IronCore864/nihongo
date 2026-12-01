#!/usr/bin/env python3
"""Build a searchable, standalone HTML dictionary from dict.json.

Usage:
    python3 build_dictionary.py
    python3 build_dictionary.py path/to/dict.json path/to/dictionary.html

The script uses only the Python standard library. Edit CATEGORY_KEYWORDS or
CATEGORY_OVERRIDES below when you want to refine the generated study groups.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_INPUT = Path(__file__).with_name("dict.json")
DEFAULT_OUTPUT = Path(__file__).with_name("dictionary.html")
KANJI_MAPPINGS_FILE = "kanji_mappings.json"
KANJI_READINGS_FILE = "kanji_readings.json"
CHINESE_TRANSLATIONS_FILE = "chinese_translations.json"

CATEGORY_ORDER = [
    "Essential Conversation",
    "People & Family",
    "Food & Drink",
    "Time & Numbers",
    "Places & Travel",
    "Home & Everyday Objects",
    "Study & Work",
    "Activities & Hobbies",
    "Nature & Weather",
    "Body & Health",
    "Descriptions & Feelings",
    "Actions & Verbs",
    "Grammar & Connectors",
    "Names & Proper Nouns",
    "Other Vocabulary",
]

CATEGORY_META = {
    "Essential Conversation": ("会話", "Greetings, polite phrases, and everyday responses"),
    "People & Family": ("人", "Family, relationships, people, and occupations"),
    "Food & Drink": ("食", "Meals, ingredients, drinks, and dining"),
    "Time & Numbers": ("時", "Dates, time, frequency, numbers, and counters"),
    "Places & Travel": ("旅", "Locations, transport, directions, and travel"),
    "Home & Everyday Objects": ("物", "Rooms, clothing, devices, and useful objects"),
    "Study & Work": ("学", "School, languages, jobs, and the workplace"),
    "Activities & Hobbies": ("楽", "Sports, arts, entertainment, and leisure"),
    "Nature & Weather": ("空", "Weather, seasons, animals, plants, and the outdoors"),
    "Body & Health": ("健", "The body, illness, medicine, and wellbeing"),
    "Descriptions & Feelings": ("感", "Qualities, colors, opinions, and emotions"),
    "Actions & Verbs": ("動", "Common actions and polite verb forms"),
    "Grammar & Connectors": ("文", "Particles, connectors, question words, and structure"),
    "Names & Proper Nouns": ("名", "Countries, cities, landmarks, and named things"),
    "Other Vocabulary": ("語", "Words that do not yet have a more specific group"),
}

# Matching uses English glosses. Longer, specific phrases work best. Categories
# may overlap; the strongest match becomes the primary study group.
CATEGORY_KEYWORDS = {
    "Essential Conversation": {
        "hello", "hi", "good afternoon", "good evening", "goodbye", "bye",
        "thank you", "thanks", "excuse me", "sorry", "pardon me", "please",
        "welcome", "nice to meet you", "see you", "yes", "no", "okay",
        "alright", "what’s your name?", "what's your name?",
    },
    "People & Family": {
        "person", "people", "family", "parent", "parents", "mother", "father",
        "mom", "dad", "brother", "sister", "sibling", "child", "children",
        "son", "daughter", "husband", "wife", "boyfriend", "girlfriend",
        "friend", "friends", "teacher", "student", "doctor", "police",
        "director", "staff", "employee", "customer", "guest", "adult", "actor",
        "lawyer", "engineer", "coach", "client", "american", "canadian",
        "brazilian", "vietnamese",
    },
    "Food & Drink": {
        "food", "meal", "breakfast", "lunch", "dinner", "rice", "rice ball",
        "bread", "meat", "beef", "pork", "chicken", "fish", "egg", "vegetable",
        "fruit", "strawberry", "apple", "candy", "candies", "sweets", "snack",
        "cake", "cupcake", "cookie", "donut", "pie", "ice cream", "chocolate",
        "cheesecake", "dessert", "popcorn", "sushi", "udon", "soba", "gyudon",
        "ramen", "tempura", "tofu", "matcha", "pasta", "pizza", "steak", "salad",
        "sandwich", "french fries", "curry", "soup", "sauce", "french cuisine",
        "salt", "soy sauce", "water", "tea", "green tea", "black tea", "coffee",
        "juice", "cola", "wine", "beer", "alcohol", "drink", "restaurant", "cafeteria",
        "cafe", "bar", "pizzeria", "menu", "recipe",
    },
    "Time & Numbers": {
        "time", "today", "tomorrow", "yesterday", "morning", "afternoon", "evening",
        "night", "week", "weekend", "month", "year", "day", "hour", "minute",
        "o'clock", "a.m.", "p.m.", "birthday", "january", "february", "march",
        "april", "may", "june", "july", "august", "september", "october", "november",
        "december", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday",
        "sunday", "spring", "summer", "autumn", "winter", "now", "soon", "next",
        "always", "often", "sometimes", "occasionally", "usually", "never", "first", "last",
        "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
        "ten", "eleven", "twelve", "hundred", "thousand", "zero", "thirty", "years old", "times", "how many",
    },
    "Places & Travel": {
        "place", "station", "train station", "airport", "hotel", "inn", "park",
        "temple", "shrine", "building", "hospital", "bank", "post office", "store",
        "shop", "department store", "convenience store", "movie theater", "museum",
        "library", "school", "university", "office", "home", "house", "country",
        "city", "town", "street", "road", "bridge", "plaza", "zoo", "apartment",
        "supermarket", "bookstore", "pool", "court", "section", "second floor", "which floor",
        "ticket", "ticket gate", "train", "bus", "taxi", "car", "bicycle", "airplane",
        "subway", "platform", "transfer", "stop", "last stop", "map", "passport", "trip", "travel", "sightseeing",
        "tour", "tourist", "entrance", "exit", "upstairs", "downstairs", "underground",
        "left", "right", "straight", "near", "far", "here", "there", "where",
    },
    "Home & Everyday Objects": {
        "room", "kitchen", "bath", "restroom", "toilet", "door", "window", "chair",
        "table", "bed", "stairs", "refrigerator", "washing machine", "vacuum cleaner",
        "television", "tv", "computer", "phone", "telephone", "smartphone", "camera",
        "radio", "wifi", "microwave oven", "air conditioner", "elevator", "printer", "outlet",
        "clock", "wristwatch", "umbrella", "bag", "suitcase", "wallet", "key", "book",
        "bookshelf", "desk", "magazine", "newspaper", "picture", "photo", "album", "video",
        "poster", "postcard", "pen", "pencil", "paper", "shoe", "shoes", "shirt", "t-shirt",
        "clothes", "clothing", "glove", "jacket", "skirt", "suit", "dress", "tie", "necklace",
        "blouse", "hat", "glasses", "souvenir", "gift", "trash can", "coin locker", "vending machine",
    },
    "Study & Work": {
        "study", "class", "lesson", "homework", "test", "exam", "question", "answer",
        "language", "english", "japanese", "korean", "chinese", "word", "letter",
        "work", "job", "company", "meeting", "reception", "orientation", "presentation",
        "business", "printer", "news", "name",
    },
    "Activities & Hobbies": {
        "music", "song", "movie", "film", "anime", "manga", "action", "comedy", "drama",
        "documentary", "nonfiction", "fiction", "fantasy", "horror", "mystery", "story",
        "jazz", "rock", "band", "game", "puzzle", "sport", "sports", "soccer",
        "baseball", "tennis", "basketball", "volleyball", "judo", "karate", "swimming", "swim",
        "skiing", "yoga", "dance", "sing", "concert", "festival", "firework", "party", "date",
        "romance", "shopping", "reading", "painting", "photography", "hobby", "picnic", "karaoke",
    },
    "Nature & Weather": {
        "weather", "sunny", "clear", "rain", "rainy", "snow", "wind", "cloud", "sky",
        "sea", "ocean", "beach", "river", "mountain", "tree", "flower", "animal", "lion",
        "dog", "cat", "bird", "hot spring", "outside", "temperature",
    },
    "Body & Health": {
        "body", "head", "face", "eye", "eyes", "ear", "ears", "mouth", "tooth",
        "teeth", "hand", "hands", "foot", "feet", "stomach", "heart", "health",
        "healthy", "sick", "ill", "unwell", "pain", "medicine", "pill", "ambulance",
        "fever", "cold", "tired", "dangerous", "allergy",
    },
    "Descriptions & Feelings": {
        "good", "bad", "big", "small", "long", "short", "new", "old", "young",
        "hot", "warm", "cold", "cool", "bright", "dark", "clean", "dirty", "quiet",
        "noisy", "beautiful", "pretty", "cute", "lovely", "stylish", "interesting", "fun", "funny",
        "boring", "easy", "difficult", "expensive", "cheap", "fast", "slow", "busy",
        "free", "convenient", "famous", "kind", "lively", "fine", "happy", "sad",
        "scary", "afraid", "like", "love", "favorite", "want", "wants", "raw", "delicious", "tasty", "salty",
        "sweet", "red", "blue", "white", "black", "green", "yellow", "color",
        "narrow", "wide", "cramped", "strong", "weak", "same", "different",
    },
    "Names & Proper Nouns": {
        "japan", "korea", "taiwan", "china", "america", "united states", "britain",
        "indonesia", "australia", "canada", "france", "brazil", "vietnam", "tokyo",
        "osaka", "kyoto", "shibuya", "asakusa", "akihabara", "harajuku", "seoul",
        "toronto", "ueno park", "mt. fuji", "j-pop", "k-pop",
    },
}

# Exact headword overrides beat keyword matching. They also prevent an English
# compound or grammatical phrase from being classified by an incidental token.
CATEGORY_OVERRIDES = {
    "〇": "Time & Numbers",
    "か": "Grammar & Connectors", "が": "Grammar & Connectors", "で": "Grammar & Connectors",
    "と": "Grammar & Connectors", "に": "Grammar & Connectors", "の": "Grammar & Connectors",
    "は": "Grammar & Connectors", "へ": "Grammar & Connectors", "も": "Grammar & Connectors",
    "を": "Grammar & Connectors", "から": "Grammar & Connectors", "まで": "Grammar & Connectors",
    "より": "Grammar & Connectors", "ね": "Grammar & Connectors", "よ": "Grammar & Connectors",
    "けど": "Grammar & Connectors", "ので": "Grammar & Connectors", "そして": "Grammar & Connectors",
    "でも": "Grammar & Connectors", "じゃない": "Grammar & Connectors",
    "あれ": "Grammar & Connectors", "があります": "Grammar & Connectors",
    "がいます": "Grammar & Connectors", "ができます": "Grammar & Connectors",
    "どのぐらい": "Grammar & Connectors", "どんな": "Grammar & Connectors",
    "な": "Grammar & Connectors", "はありますか": "Grammar & Connectors",
    "はありません": "Grammar & Connectors", "はいますか": "Grammar & Connectors",
    "はいません": "Grammar & Connectors", "はすきですか": "Grammar & Connectors",
    "ありがとうございます": "Essential Conversation", "こんにちは": "Essential Conversation",
    "こんばんは": "Essential Conversation", "すみません": "Essential Conversation",
    "おねがいします": "Essential Conversation", "ください": "Essential Conversation",
    "いいえ": "Essential Conversation", "はじめまして": "Essential Conversation",
    "何ですか": "Essential Conversation", "どうですか": "Essential Conversation",
    "よろしくおねがいします": "Essential Conversation",
    "いま": "Time & Numbers", "えん": "Time & Numbers", "ぜんぶで": "Time & Numbers",
    "何さい": "Time & Numbers",
    "さんは": "People & Family", "私": "People & Family",
    "ホットドッグ": "Food & Drink",
    "一階": "Places & Travel",
    "ふとん": "Home & Everyday Objects",
    "かんこく": "Names & Proper Nouns", "アメリカの": "Names & Proper Nouns",
    "ニューヨーク": "Names & Proper Nouns", "日本の": "Names & Proper Nouns",
    "います": "Actions & Verbs", "おきます": "Actions & Verbs",
    "よやくします": "Actions & Verbs", "会います": "Actions & Verbs",
    "がたのしみです": "Descriptions & Feelings", "さむい": "Descriptions & Feelings",
    "セール": "Activities & Hobbies", "休み": "Activities & Hobbies",
    "もの": "Other Vocabulary", "何": "Grammar & Connectors",
}

GRAMMAR_WORDS = {
    "あの", "あまり", "あと", "いくら", "いっしょに", "いま", "いつ", "ええと", "か", "が", "から", "ぐらい", "けど",
    "ここ", "こちら", "この", "このあと", "これ", "ごろ", "じゃない", "すこし", "そして", "そこ", "その", "それ",
    "たぶん", "だけ", "ちゃんと", "で", "です", "でも", "と", "とても", "どう", "どうですか", "どこ", "どちら", "どの", "なぜ", "に",
    "の", "ので", "は", "ひとりで", "へ", "ほんとうに", "まだ", "まで", "も", "もっと", "より", "わたしの", "を", "んです", "ね", "よ",
}

ACTION_WORDS = {
    "ask", "buy", "call", "come", "cook", "do", "drink", "eat", "enter", "get up",
    "give", "go", "hang out", "hear", "listen", "live", "look", "make", "meet", "open",
    "play", "put", "read", "return", "run", "see", "sit", "sleep", "speak", "stand",
    "stay", "take", "talk", "teach", "use", "wait", "walk", "watch", "wear", "write",
}

HIRAGANA_RE = re.compile(r"^[\u3040-\u309fー]+$")
KATAKANA_RE = re.compile(r"^[\u30a0-\u30ffーA-Za-z0-9]+$")
KANJI_RE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
JAPANESE_PUNCT_RE = re.compile(r"[、。！？「」『』（）・〜～]")

KANA_CHARTS = [
    {
        "name": "Basic Gojūon",
        "label": "基础五十音",
        "items": [
            ["あ", "ア", "a"], ["い", "イ", "i"], ["う", "ウ", "u"], ["え", "エ", "e"], ["お", "オ", "o"],
            ["か", "カ", "ka"], ["き", "キ", "ki"], ["く", "ク", "ku"], ["け", "ケ", "ke"], ["こ", "コ", "ko"],
            ["さ", "サ", "sa"], ["し", "シ", "shi"], ["す", "ス", "su"], ["せ", "セ", "se"], ["そ", "ソ", "so"],
            ["た", "タ", "ta"], ["ち", "チ", "chi"], ["つ", "ツ", "tsu"], ["て", "テ", "te"], ["と", "ト", "to"],
            ["な", "ナ", "na"], ["に", "ニ", "ni"], ["ぬ", "ヌ", "nu"], ["ね", "ネ", "ne"], ["の", "ノ", "no"],
            ["は", "ハ", "ha"], ["ひ", "ヒ", "hi"], ["ふ", "フ", "fu"], ["へ", "ヘ", "he"], ["ほ", "ホ", "ho"],
            ["ま", "マ", "ma"], ["み", "ミ", "mi"], ["む", "ム", "mu"], ["め", "メ", "me"], ["も", "モ", "mo"],
            ["や", "ヤ", "ya"], ["ゆ", "ユ", "yu"], ["よ", "ヨ", "yo"],
            ["ら", "ラ", "ra"], ["り", "リ", "ri"], ["る", "ル", "ru"], ["れ", "レ", "re"], ["ろ", "ロ", "ro"],
            ["わ", "ワ", "wa"], ["を", "ヲ", "wo"], ["ん", "ン", "n"],
        ],
    },
    {
        "name": "Voiced & Semi-Voiced",
        "label": "浊音与半浊音",
        "items": [
            ["が", "ガ", "ga"], ["ぎ", "ギ", "gi"], ["ぐ", "グ", "gu"], ["げ", "ゲ", "ge"], ["ご", "ゴ", "go"],
            ["ざ", "ザ", "za"], ["じ", "ジ", "ji"], ["ず", "ズ", "zu"], ["ぜ", "ゼ", "ze"], ["ぞ", "ゾ", "zo"],
            ["だ", "ダ", "da"], ["ぢ", "ヂ", "ji"], ["づ", "ヅ", "zu"], ["で", "デ", "de"], ["ど", "ド", "do"],
            ["ば", "バ", "ba"], ["び", "ビ", "bi"], ["ぶ", "ブ", "bu"], ["べ", "ベ", "be"], ["ぼ", "ボ", "bo"],
            ["ぱ", "パ", "pa"], ["ぴ", "ピ", "pi"], ["ぷ", "プ", "pu"], ["ぺ", "ペ", "pe"], ["ぽ", "ポ", "po"],
        ],
    },
    {
        "name": "Contracted Sounds",
        "label": "拗音",
        "items": [
            ["きゃ", "キャ", "kya"], ["きゅ", "キュ", "kyu"], ["きょ", "キョ", "kyo"],
            ["ぎゃ", "ギャ", "gya"], ["ぎゅ", "ギュ", "gyu"], ["ぎょ", "ギョ", "gyo"],
            ["しゃ", "シャ", "sha"], ["しゅ", "シュ", "shu"], ["しょ", "ショ", "sho"],
            ["じゃ", "ジャ", "ja"], ["じゅ", "ジュ", "ju"], ["じょ", "ジョ", "jo"],
            ["ちゃ", "チャ", "cha"], ["ちゅ", "チュ", "chu"], ["ちょ", "チョ", "cho"],
            ["にゃ", "ニャ", "nya"], ["にゅ", "ニュ", "nyu"], ["にょ", "ニョ", "nyo"],
            ["ひゃ", "ヒャ", "hya"], ["ひゅ", "ヒュ", "hyu"], ["ひょ", "ヒョ", "hyo"],
            ["びゃ", "ビャ", "bya"], ["びゅ", "ビュ", "byu"], ["びょ", "ビョ", "byo"],
            ["ぴゃ", "ピャ", "pya"], ["ぴゅ", "ピュ", "pyu"], ["ぴょ", "ピョ", "pyo"],
            ["みゃ", "ミャ", "mya"], ["みゅ", "ミュ", "myu"], ["みょ", "ミョ", "myo"],
            ["りゃ", "リャ", "rya"], ["りゅ", "リュ", "ryu"], ["りょ", "リョ", "ryo"],
        ],
    },
]


def normalize(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip().casefold()


def keyword_match(gloss: str, keyword: str) -> bool:
    gloss = normalize(gloss)
    keyword = normalize(keyword)
    if gloss == keyword:
        return True
    # Word boundaries prevent short terms such as "car" matching "scary".
    return re.search(r"(?<![a-z0-9])" + re.escape(keyword) + r"(?![a-z0-9])", gloss) is not None


def script_group(text: str) -> str:
    normalized = unicodedata.normalize("NFKC", text)
    compact = re.sub(r"\s+", "", normalized)
    if HIRAGANA_RE.fullmatch(compact):
        return "Hiragana"
    if KATAKANA_RE.fullmatch(compact) and re.search(r"[\u30a0-\u30ff]", compact):
        return "Katakana"
    if KANJI_RE.search(compact):
        return "Kanji & Mixed"
    return "Latin & Symbols"


def is_katakana_dominant(text: str) -> bool:
    if KANJI_RE.search(text):
        return False
    katakana_count = len(re.findall(r"[\u30a0-\u30ff]", text))
    hiragana_count = len(re.findall(r"[\u3040-\u309f]", text))
    return katakana_count > hiragana_count


def is_expression(text: str, glosses: list[str]) -> bool:
    if any(ch.isspace() for ch in text) or JAPANESE_PUNCT_RE.search(text):
        return True
    if len(text) >= 7 and any(text.endswith(suffix) for suffix in ("ます", "ません", "でした", "です")):
        return True
    return any(len(gloss.split()) >= 4 for gloss in glosses)


def category_scores(glosses: list[str]) -> dict[str, int]:
    scores: dict[str, int] = {}
    for category, keywords in CATEGORY_KEYWORDS.items():
        score = 0
        for gloss in glosses:
            for keyword in keywords:
                if keyword_match(gloss, keyword):
                    score += 2 if normalize(gloss) == normalize(keyword) else 1
                    score += min(2, keyword.count(" "))
        if score:
            scores[category] = score
    return scores


def categorize(text: str, glosses: list[str]) -> tuple[str, list[str]]:
    if text in CATEGORY_OVERRIDES:
        primary = CATEGORY_OVERRIDES[text]
        return primary, [primary]

    if text in GRAMMAR_WORDS:
        return "Grammar & Connectors", ["Grammar & Connectors"]

    scores = category_scores(glosses)
    if scores:
        order_index = {name: i for i, name in enumerate(CATEGORY_ORDER)}
        ranked = sorted(scores, key=lambda name: (-scores[name], order_index[name]))
        primary = ranked[0]
        return primary, ranked[:4]

    first = normalize(glosses[0]) if glosses else ""
    if text.endswith(("ます", "ません")) or any(keyword_match(first, verb) for verb in ACTION_WORDS):
        return "Actions & Verbs", ["Actions & Verbs"]
    if is_expression(text, glosses):
        return "Essential Conversation", ["Essential Conversation"]
    return "Other Vocabulary", ["Other Vocabulary"]


def gojuon_row(text: str) -> str:
    first = unicodedata.normalize("NFKC", text[:1])
    rows = [
        ("あ", "あいうえおぁぃぅぇぉ"), ("か", "かきくけこがぎぐげご"),
        ("さ", "さしすせそざじずぜぞ"), ("た", "たちつてとだぢづでどっ"),
        ("な", "なにぬねの"), ("は", "はひふへほばびぶべぼぱぴぷぺぽ"),
        ("ま", "まみむめも"), ("や", "やゆよゃゅょ"), ("ら", "らりるれろ"),
        ("わ", "わをん"),
    ]
    # Approximate katakana row assignment by Unicode offset.
    if "ァ" <= first <= "ヶ":
        first = chr(ord(first) - 0x60)
    for label, chars in rows:
        if first in chars:
            return label
    return "他"


def stable_id(text: str) -> str:
    # UTF-8 hex is deterministic and collision-free for unique headwords.
    return "word-" + text.encode("utf-8").hex()


def validate_source(source: object) -> tuple[list[dict], list[str]]:
    if not isinstance(source, dict):
        raise ValueError("Top-level JSON value must be an object")
    entries = source.get("learnedLexemes")
    if not isinstance(entries, list):
        raise ValueError("learnedLexemes must be an array")

    warnings: list[str] = []
    seen: set[str] = set()
    required = {"text", "translations", "audioURL", "isNew"}
    for index, entry in enumerate(entries):
        label = f"learnedLexemes[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(f"{label} must be an object")
        missing = required - entry.keys()
        if missing:
            raise ValueError(f"{label} is missing: {', '.join(sorted(missing))}")
        if not isinstance(entry["text"], str) or not entry["text"].strip():
            raise ValueError(f"{label}.text must be a non-empty string")
        if entry["text"] in seen:
            warnings.append(f"duplicate headword: {entry['text']}")
        seen.add(entry["text"])
        if not isinstance(entry["translations"], list) or not entry["translations"] or not all(isinstance(x, str) and x.strip() for x in entry["translations"]):
            raise ValueError(f"{label}.translations must be a non-empty array of strings")
        if not isinstance(entry["audioURL"], str):
            raise ValueError(f"{label}.audioURL must be a string")
        parsed = urlparse(entry["audioURL"])
        if parsed.scheme != "https" or not parsed.netloc:
            warnings.append(f"invalid audio URL for {entry['text']}")
        if not isinstance(entry["isNew"], bool):
            raise ValueError(f"{label}.isNew must be a boolean")

    pagination = source.get("pagination")
    if isinstance(pagination, dict):
        for key in ("totalLexemes", "pageSize"):
            if isinstance(pagination.get(key), int) and pagination[key] != len(entries):
                warnings.append(f"pagination.{key} is {pagination[key]}, but there are {len(entries)} entries")
    else:
        warnings.append("pagination object is missing")
    return entries, warnings


def compile_entries(
    raw_entries: list[dict],
    kanji_mappings: dict[str, str],
    kanji_readings: dict[str, str],
    chinese_translations: dict[str, list[str]],
) -> list[dict]:
    compiled = []
    gloss_groups: dict[tuple[str, ...], list[str]] = defaultdict(list)
    for entry in raw_entries:
        key = tuple(normalize(value) for value in entry["translations"])
        gloss_groups[key].append(entry["text"])

    for entry in raw_entries:
        text = entry["text"].strip()
        glosses = [value.strip() for value in entry["translations"]]
        primary, tags = categorize(text, glosses)
        related = [item for item in gloss_groups[tuple(normalize(value) for value in entry["translations"])] if item != text]
        compiled.append({
            "id": stable_id(text),
            "text": text,
            "kanji": kanji_mappings.get(text, text if KANJI_RE.search(text) else ""),
            "reading": text if text in kanji_mappings else kanji_readings.get(text, ""),
            "glosses": glosses,
            "chinese": chinese_translations.get(text, []),
            "audio": entry["audioURL"],
            "isNew": entry["isNew"],
            "category": primary,
            "tags": tags,
            "script": script_group(text),
            "katakanaDominant": is_katakana_dominant(text),
            "row": gojuon_row(text),
            "expression": is_expression(text, glosses),
            "related": related,
        })
    return compiled


HTML_TEMPLATE = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Japanese Learning Dictionary</title>
<style>
:root{--bg:#f5f1e8;--surface:#fffdf8;--surface-2:#eee8dc;--text:#25231f;--muted:#6d675e;--accent:#b4402b;--accent-2:#243f64;--line:#dcd4c6;--shadow:0 12px 30px rgba(45,37,25,.08);--radius:18px}
@media(prefers-color-scheme:dark){:root{--bg:#191816;--surface:#24221f;--surface-2:#302d28;--text:#f3eee5;--muted:#b8b0a4;--accent:#ef826c;--accent-2:#9dbce5;--line:#444038;--shadow:0 12px 30px rgba(0,0,0,.25)}}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans JP",sans-serif}button,input,select{font:inherit;color:inherit}button{cursor:pointer}.shell{width:min(1240px,calc(100% - 32px));margin:auto}.hero{padding:34px 0 18px}.eyebrow{color:var(--accent);font-size:.78rem;font-weight:800;letter-spacing:.15em;text-transform:uppercase}.hero h1{font-family:Georgia,"Yu Mincho",serif;font-size:clamp(2.2rem,6vw,4.2rem);line-height:1;margin:0}.stats{display:flex;gap:20px;flex-wrap:wrap;margin-top:16px}.stat strong{font-size:1.5rem}.stat span{color:var(--muted);margin-left:6px}.view-tabs{display:flex;gap:8px;border-bottom:1px solid var(--line);margin-bottom:28px}.view-tab{border:0;border-bottom:3px solid transparent;background:transparent;padding:11px 16px;color:var(--muted);font-weight:700}.view-tab.active{color:var(--text);border-bottom-color:var(--accent)}.view-panel[hidden]{display:none}.kana-section{padding:0 0 50px}.kana-panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:22px;box-shadow:var(--shadow)}.kana-heading{display:flex;align-items:end;justify-content:space-between;gap:16px;margin-bottom:14px}.kana-heading h2{font-family:Georgia,"Yu Mincho",serif;font-size:1.8rem;margin:0}.kana-heading p{color:var(--muted);margin:2px 0 0}.kana-tabs{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:16px}.kana-tab{border:1px solid var(--line);background:var(--surface-2);border-radius:999px;padding:7px 12px}.kana-tab.active{background:var(--accent-2);border-color:var(--accent-2);color:var(--surface)}.kana-grid{display:grid;grid-template-columns:repeat(10,minmax(62px,1fr));gap:8px}.kana-card{border:1px solid var(--line);background:var(--bg);border-radius:12px;padding:9px 5px;text-align:center}.kana-pair{display:flex;justify-content:center;gap:7px;font-size:1.35rem;line-height:1.2}.kana-hiragana{font-family:"Yu Mincho","Hiragino Mincho ProN","Noto Serif JP",serif}.kana-katakana{font-family:"Hiragino Kaku Gothic ProN","Yu Gothic","Noto Sans JP",sans-serif;font-weight:800;letter-spacing:.05em}.kana-romaji{display:block;color:var(--muted);font-size:.72rem;margin-top:4px}.kana-note{color:var(--muted);font-size:.8rem;margin:12px 0 0}.toolbar{position:sticky;top:0;z-index:10;background:color-mix(in srgb,var(--bg) 88%,transparent);backdrop-filter:blur(16px);border-block:1px solid var(--line);padding:12px 0}.controls{display:grid;grid-template-columns:minmax(240px,2fr) repeat(2,minmax(150px,1fr)) auto;gap:10px}.field,select,.toggle{height:44px;border:1px solid var(--line);background:var(--surface);border-radius:12px}.field{display:flex;align-items:center;padding:0 14px;gap:8px}.field input{width:100%;border:0;outline:0;background:transparent}.toggle{padding:0 14px}.toggle.active{background:var(--accent-2);color:var(--surface);border-color:var(--accent-2)}.main{display:grid;grid-template-columns:250px 1fr;gap:26px;padding:30px 0 80px}.sidebar{position:sticky;top:155px;align-self:start}.sidebar h2{font-size:.78rem;letter-spacing:.12em;text-transform:uppercase;color:var(--muted)}.groups{display:grid;gap:7px}.group-button{display:grid;grid-template-columns:32px 1fr auto;align-items:center;gap:8px;width:100%;padding:9px;border:0;border-radius:12px;background:transparent;text-align:left}.group-button:hover,.group-button.active{background:var(--surface)}.group-icon{display:grid;place-items:center;width:32px;height:32px;border-radius:10px;background:var(--surface-2);font-family:serif}.group-name{font-size:.88rem}.group-count{color:var(--muted);font-size:.75rem}.result-header{display:flex;align-items:end;justify-content:space-between;gap:16px;margin-bottom:16px}.result-header h2{font-family:Georgia,"Yu Mincho",serif;font-size:1.8rem;margin:0}.result-header p{margin:2px 0 0;color:var(--muted)}.progress{font-size:.85rem;color:var(--muted);text-align:right}.progress-bar{width:140px;height:5px;background:var(--line);border-radius:10px;overflow:hidden;margin-top:5px}.progress-fill{height:100%;background:var(--accent);width:0}.grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.card{position:relative;min-height:180px;background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:18px;box-shadow:var(--shadow);transition:transform .15s,border-color .15s}.card:hover{transform:translateY(-2px);border-color:var(--accent)}.card-top{display:flex;align-items:flex-start;justify-content:space-between;gap:12px}.word-block{min-width:0}.word{font-family:"Yu Mincho","Noto Serif JP",serif;font-size:2rem;line-height:1.2;margin:0}.katakana-card .word{font-family:"Hiragino Kaku Gothic ProN","Yu Gothic","Noto Sans JP",sans-serif;font-weight:800;letter-spacing:.06em}.reading{color:var(--muted);font-size:.9rem;margin-top:3px}.actions{display:flex;gap:6px}.icon-button{display:grid;place-items:center;width:36px;height:36px;border:1px solid var(--line);background:var(--surface-2);border-radius:10px}.icon-button:hover{border-color:var(--accent)}.mastered{color:var(--muted)}.mastered.active{background:#2e7650;color:white;border-color:#2e7650}.translations{display:grid;gap:7px;margin:14px 0 12px}.translation-row{display:grid;grid-template-columns:30px 1fr;gap:7px;align-items:start}.translation-label{color:var(--muted);font-size:.68rem;font-weight:800;letter-spacing:.08em;padding-top:3px}.translation-text{margin:0;font-size:.95rem}.meanings-hidden .translations{filter:blur(7px);user-select:none}.card.revealed .translations{filter:none;user-select:auto}.meta{display:flex;gap:6px;flex-wrap:wrap;margin-top:auto}.badge{background:var(--surface-2);color:var(--muted);border-radius:999px;padding:3px 8px;font-size:.7rem}.related{font-size:.78rem;color:var(--muted);margin:10px 0 0}.empty{grid-column:1/-1;padding:60px 20px;text-align:center;background:var(--surface);border:1px dashed var(--line);border-radius:var(--radius)}.empty strong{display:block;font-size:1.3rem}.footer{border-top:1px solid var(--line);padding:24px 0 50px;color:var(--muted);font-size:.85rem}.footer code{background:var(--surface-2);padding:2px 5px;border-radius:5px}.back-top{position:fixed;right:20px;bottom:20px;width:44px;height:44px;border:1px solid var(--line);border-radius:50%;background:var(--surface);box-shadow:var(--shadow);display:none}.back-top.visible{display:block}@media(max-width:900px){.kana-grid{grid-template-columns:repeat(7,minmax(58px,1fr))}.controls{grid-template-columns:1fr 1fr}.field{grid-column:1/-1}.main{grid-template-columns:minmax(0,1fr)}.sidebar{position:static}.groups{display:flex;overflow-x:auto;padding-bottom:8px}.group-button{flex:0 0 170px;width:auto;min-width:0;min-height:44px;grid-template-columns:28px minmax(0,1fr) auto;gap:6px;padding:7px}.group-icon{width:28px;height:28px;border-radius:8px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}@media(max-width:620px){.shell{width:min(100% - 20px,1240px)}.hero{padding-top:24px}.view-tabs{margin-bottom:20px}.kana-panel{padding:16px 12px}.kana-heading{align-items:start}.kana-grid{grid-template-columns:repeat(5,minmax(52px,1fr));gap:6px}.kana-card{padding:8px 3px}.kana-pair{font-size:1.15rem;gap:5px}.controls{grid-template-columns:1fr}.field{grid-column:auto}.group-button{flex-basis:148px;grid-template-columns:minmax(0,1fr) auto;padding:6px 8px}.group-icon{display:none}.group-name{font-size:.8rem;line-height:1.2}.grid{grid-template-columns:minmax(0,1fr)}.word{font-size:1.75rem}.result-header{align-items:start}.progress-bar{width:100px}}@media print{.toolbar,.sidebar,.actions,.back-top,.footer{display:none!important}.main{display:block;padding-top:0}.grid{grid-template-columns:repeat(2,1fr)}.card{break-inside:avoid;box-shadow:none}.hero{padding:20px 0}.translations{filter:none!important}}
</style>
</head>
<body>
<header class="hero shell">
<h1>日本語</h1>
<div class="stats"><div class="stat"><strong id="total-stat"></strong><span>words</span></div><div class="stat"><strong id="kana-stat"></strong><span>kana forms</span></div><div class="stat"><strong id="group-stat"></strong><span>groups</span></div><div class="stat"><strong id="mastered-stat">0</strong><span>mastered</span></div></div>
</header>
<nav class="view-tabs shell" aria-label="Main sections">
<button type="button" class="view-tab active" data-view="dictionary" aria-selected="true">Dictionary · 词典</button>
<button type="button" class="view-tab" data-view="kana" aria-selected="false">Kana · 假名</button>
</nav>
<section id="kana-view" class="kana-section shell view-panel" aria-labelledby="kana-title" hidden>
<div class="kana-panel">
<div class="kana-heading"><div><div class="eyebrow">Kana Reference</div><h2 id="kana-title">平假名 · 片假名</h2><p>Hiragana and katakana with Hepburn romanization.</p></div></div>
<div class="kana-tabs" id="kana-tabs" role="tablist" aria-label="Kana groups"></div>
<div class="kana-grid" id="kana-grid"></div>
<p class="kana-note">每格依次显示平假名、片假名和罗马字。基础五十音包含现代日语常用的46个清音。</p>
</div>
</section>
<div id="dictionary-view" class="view-panel">
<div class="toolbar">
<div class="shell">
<div class="controls">
<label class="field"><span aria-hidden="true">⌕</span><input id="search" type="search" placeholder="Search Japanese, English, or Chinese…" autocomplete="off"></label>
<select id="script-filter" aria-label="Filter by writing system"><option value="all">All Writing Systems</option><option>Hiragana</option><option>Katakana</option><option>Kanji &amp; Mixed</option><option>Latin &amp; Symbols</option></select>
<select id="status-filter" aria-label="Filter by study status"><option value="all">All Study Statuses</option><option value="learning">Still Learning</option><option value="mastered">Mastered</option></select>
<button class="toggle" id="hide-meanings" type="button" aria-pressed="false">Hide Meanings</button>
</div>
</div>
</div>
<main class="main shell">
<aside class="sidebar"><h2>Study Groups</h2><nav class="groups" id="groups"></nav></aside>
<section>
<div class="result-header"><div><h2 id="result-title">All Entries</h2><p id="result-summary"></p></div><div class="progress"><span id="progress-label"></span><div class="progress-bar"><div class="progress-fill" id="progress-fill"></div></div></div></div>
<div class="grid" id="word-grid"></div>
</section>
</main>
</div>
<footer class="footer"><div class="shell">Generated <span id="generated-date"></span> from <code>dict.json</code>. Run <code>python3 build_dictionary.py</code> after updating the source. Kanji forms are derived in part from <a href="https://www.edrdg.org/dokuwiki/doku.php?id=wiki_index.php_jmdict-edict_dictionary_project">JMdict/EDICT</a> by EDRDG under <a href="https://www.edrdg.org/edrdg/license.html">CC BY-SA 4.0</a>.</div></footer>
<button class="back-top" id="back-top" type="button" aria-label="Back to top">↑</button>
<script type="application/json" id="dictionary-data">__DATA__</script>
<script>
(() => {
  const payload = JSON.parse(document.getElementById('dictionary-data').textContent);
  const entries = payload.entries;
  const kanaCharts = payload.kanaCharts;
  const meta = payload.categories;
  const order = payload.categoryOrder;
  const collator = new Intl.Collator('ja');
  const storageKey = 'japanese-dictionary-mastered-v1';
  let mastered = new Set(JSON.parse(localStorage.getItem(storageKey) || '[]'));
  let activeKanaChart = 0;
  let state = {query: '', category: 'all', script: 'all', status: 'all', hide: false};
  const $ = id => document.getElementById(id);
  const escapeHtml = value => String(value).replace(/[&<>'"]/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;',"'":'&#39;','"':'&quot;'}[char]));
  const normalize = value => value.normalize('NFKC').toLocaleLowerCase().trim();
  const categoryCounts = Object.fromEntries(order.map(name => [name, entries.filter(e => e.category === name).length]));

  $('total-stat').textContent = entries.length.toLocaleString();
  $('kana-stat').textContent = kanaCharts.reduce((total, chart) => total + chart.items.length, 0).toLocaleString();
  $('group-stat').textContent = order.filter(name => categoryCounts[name]).length;
  $('generated-date').textContent = payload.generated;

  function renderKana() {
    $('kana-tabs').innerHTML = kanaCharts.map((chart, index) => `<button type="button" class="kana-tab${index === activeKanaChart ? ' active' : ''}" role="tab" aria-selected="${index === activeKanaChart}" data-kana-chart="${index}">${escapeHtml(chart.label)} · ${chart.items.length}</button>`).join('');
    $('kana-grid').innerHTML = kanaCharts[activeKanaChart].items.map(item => `<div class="kana-card"><div class="kana-pair"><span class="kana-hiragana" lang="ja">${escapeHtml(item[0])}</span><span class="kana-katakana" lang="ja">${escapeHtml(item[1])}</span></div><span class="kana-romaji">${escapeHtml(item[2])}</span></div>`).join('');
    document.querySelectorAll('[data-kana-chart]').forEach(button => button.addEventListener('click', () => {
      activeKanaChart = Number(button.dataset.kanaChart);
      renderKana();
    }));
  }

  function switchView(view) {
    const selected = view === 'kana' ? 'kana' : 'dictionary';
    $('dictionary-view').hidden = selected !== 'dictionary';
    $('kana-view').hidden = selected !== 'kana';
    document.querySelectorAll('[data-view]').forEach(button => {
      const active = button.dataset.view === selected;
      button.classList.toggle('active', active);
      button.setAttribute('aria-selected', active);
    });
    history.replaceState(null, '', selected === 'kana' ? '#kana' : '#dictionary');
    scrollTo({top: 0, behavior: 'smooth'});
  }

  function categoryButton(name) {
    const count = name === 'all' ? entries.length : categoryCounts[name] || 0;
    if (!count) return '';
    const active = state.category === name ? ' active' : '';
    const title = name === 'all' ? 'All Entries' : name;
    const icon = name === 'all' ? '全' : meta[name][0];
    return `<button type="button" class="group-button${active}" data-category="${escapeHtml(name)}"><span class="group-icon">${escapeHtml(icon)}</span><span class="group-name">${escapeHtml(title)}</span><span class="group-count">${count}</span></button>`;
  }

  function renderNavigation() {
    $('groups').innerHTML = categoryButton('all') + order.map(name => categoryButton(name)).join('');
    document.querySelectorAll('[data-category]').forEach(button => button.addEventListener('click', () => {
      state.category = button.dataset.category;
      render();
      if (window.innerWidth < 900) $('word-grid').scrollIntoView({behavior: 'smooth', block: 'start'});
    }));
  }

  function visibleEntries() {
    const query = normalize(state.query);
    return entries.filter(entry => {
      if (state.category !== 'all' && entry.category !== state.category) return false;
      if (state.script !== 'all' && entry.script !== state.script) return false;
      if (state.status === 'mastered' && !mastered.has(entry.id)) return false;
      if (state.status === 'learning' && mastered.has(entry.id)) return false;
      if (query) {
        const haystack = normalize([entry.text, entry.kanji, entry.reading, ...entry.glosses, ...entry.chinese, ...entry.related].join(' '));
        if (!haystack.includes(query)) return false;
      }
      return true;
    }).sort((a, b) => collator.compare(a.text, b.text));
  }

  function renderCard(entry) {
    const done = mastered.has(entry.id);
    const related = entry.related.length ? `<p class="related">Related: ${entry.related.map(escapeHtml).join(', ')}</p>` : '';
    const tags = [entry.category, entry.script, entry.expression ? 'Expression' : 'Word'];
    const displayWord = entry.kanji || entry.text;
    const reading = entry.reading && entry.reading !== displayWord ? `<div class="reading" lang="ja">${escapeHtml(entry.reading)}</div>` : '';
    const chinese = entry.chinese.length ? entry.chinese.map(escapeHtml).join(' · ') : '—';
    const chineseRow = entry.katakanaDominant ? '' : `<div class="translation-row"><span class="translation-label">中文</span><p class="translation-text" lang="zh-Hans">${chinese}</p></div>`;
    return `<article class="card${entry.katakanaDominant ? ' katakana-card' : ''}" id="${entry.id}" tabindex="0" data-id="${entry.id}">
      <div class="card-top"><div class="word-block"><h3 class="word" lang="ja">${escapeHtml(displayWord)}</h3>${reading}</div><div class="actions">
      <button type="button" class="icon-button audio" data-audio="${escapeHtml(entry.audio)}" aria-label="Play ${escapeHtml(entry.text)}">▶</button>
      <button type="button" class="icon-button mastered${done ? ' active' : ''}" data-master="${entry.id}" aria-label="Mark ${escapeHtml(entry.text)} as ${done ? 'learning' : 'mastered'}" aria-pressed="${done}">✓</button>
      </div></div>
      <div class="translations"><div class="translation-row"><span class="translation-label">EN</span><p class="translation-text" lang="en">${entry.glosses.map(escapeHtml).join(' · ')}</p></div>${chineseRow}</div>
      <div class="meta">${tags.map(tag => `<span class="badge">${escapeHtml(tag)}</span>`).join('')}</div>${related}</article>`;
  }

  function updateProgress() {
    const total = entries.length;
    const count = entries.filter(entry => mastered.has(entry.id)).length;
    $('mastered-stat').textContent = count.toLocaleString();
    $('progress-label').textContent = `${count} of ${total} mastered`;
    $('progress-fill').style.width = `${total ? count / total * 100 : 0}%`;
  }

  function bindCards() {
    document.querySelectorAll('.audio').forEach(button => button.addEventListener('click', async event => {
      event.stopPropagation();
      document.querySelectorAll('.audio').forEach(item => item.textContent = '▶');
      button.textContent = '…';
      try {
        const audio = new Audio(button.dataset.audio);
        audio.addEventListener('ended', () => button.textContent = '▶', {once: true});
        audio.addEventListener('error', () => { button.textContent = '!'; button.title = 'Audio could not be loaded'; }, {once: true});
        await audio.play();
        button.textContent = '■';
      } catch (_) { button.textContent = '!'; button.title = 'Audio could not be played'; }
    }));
    document.querySelectorAll('[data-master]').forEach(button => button.addEventListener('click', event => {
      event.stopPropagation();
      const id = button.dataset.master;
      mastered.has(id) ? mastered.delete(id) : mastered.add(id);
      localStorage.setItem(storageKey, JSON.stringify([...mastered]));
      renderResults();
      updateProgress();
    }));
    document.querySelectorAll('.card').forEach(card => {
      const reveal = () => { if (state.hide) card.classList.toggle('revealed'); };
      card.addEventListener('click', event => { if (!event.target.closest('button')) reveal(); });
      card.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); reveal(); } });
    });
  }

  function renderResults() {
    const visible = visibleEntries();
    const title = state.category === 'all' ? 'All Entries' : state.category;
    $('result-title').textContent = title;
    const description = state.category === 'all' ? 'Browse the complete collection.' : meta[state.category][1];
    $('result-summary').textContent = `${visible.length.toLocaleString()} shown. ${description}`;
    $('word-grid').innerHTML = visible.length ? visible.map(renderCard).join('') : '<div class="empty"><strong>No matching entries</strong>Try clearing a filter or using a different search term.</div>';
    $('word-grid').classList.toggle('meanings-hidden', state.hide);
    bindCards();
  }

  function render() { renderNavigation(); renderResults(); updateProgress(); }
  $('search').addEventListener('input', event => { state.query = event.target.value; renderResults(); });
  $('script-filter').addEventListener('change', event => { state.script = event.target.value; renderResults(); });
  $('status-filter').addEventListener('change', event => { state.status = event.target.value; renderResults(); });
  $('hide-meanings').addEventListener('click', event => {
    state.hide = !state.hide;
    event.currentTarget.classList.toggle('active', state.hide);
    event.currentTarget.setAttribute('aria-pressed', state.hide);
    event.currentTarget.textContent = state.hide ? 'Show Meanings' : 'Hide Meanings';
    renderResults();
  });
  const backTop = $('back-top');
  window.addEventListener('scroll', () => backTop.classList.toggle('visible', scrollY > 500), {passive: true});
  backTop.addEventListener('click', () => scrollTo({top: 0, behavior: 'smooth'}));
  document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click', () => switchView(button.dataset.view)));
  renderKana();
  render();
  switchView(location.hash === '#kana' ? 'kana' : 'dictionary');
})();
</script>
</body>
</html>
'''


def load_json_object(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"{label} file not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise SystemExit(f"{label} must be a JSON object: {path}")
    return value


def build(input_path: Path, output_path: Path) -> None:
    try:
        source = json.loads(input_path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise SystemExit(f"Input file not found: {input_path}") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit(f"Invalid JSON in {input_path}: {exc}") from exc

    try:
        raw_entries, warnings = validate_source(source)
    except ValueError as exc:
        raise SystemExit(f"Source validation failed: {exc}") from exc

    supplemental_dir = input_path.parent
    kanji_mappings = load_json_object(supplemental_dir / KANJI_MAPPINGS_FILE, "Kanji mappings")
    kanji_readings = load_json_object(supplemental_dir / KANJI_READINGS_FILE, "Kanji readings")
    chinese_translations = load_json_object(supplemental_dir / CHINESE_TRANSLATIONS_FILE, "Chinese translations")
    source_words = {entry["text"] for entry in raw_entries}
    unknown_kanji = set(kanji_mappings) - source_words
    unknown_readings = set(kanji_readings) - source_words
    missing_chinese = source_words - set(chinese_translations)
    if unknown_kanji:
        warnings.append(f"{len(unknown_kanji)} kanji mapping keys are not in the source")
    if unknown_readings:
        warnings.append(f"{len(unknown_readings)} reading keys are not in the source")
    if missing_chinese:
        warnings.append(f"{len(missing_chinese)} entries have no Chinese translation")

    entries = compile_entries(raw_entries, kanji_mappings, kanji_readings, chinese_translations)
    category_counts = Counter(entry["category"] for entry in entries)
    payload = {
        "generated": datetime.now().astimezone().strftime("%B %-d, %Y at %-I:%M %p %Z"),
        "entries": entries,
        "kanaCharts": KANA_CHARTS,
        "categoryOrder": CATEGORY_ORDER,
        "categories": {name: CATEGORY_META[name] for name in CATEGORY_ORDER},
    }
    serialized = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    output_path.write_text(HTML_TEMPLATE.replace("__DATA__", serialized), encoding="utf-8")

    print(f"Built {output_path} with {len(entries)} entries.")
    print("Study groups:")
    for name in CATEGORY_ORDER:
        print(f"  {name}: {category_counts[name]}")
    for warning in warnings:
        print(f"Warning: {warning}", file=sys.stderr)


if __name__ == "__main__":
    if len(sys.argv) > 3:
        raise SystemExit("Usage: python3 build_dictionary.py [input.json] [output.html]")
    input_file = Path(sys.argv[1]).expanduser() if len(sys.argv) >= 2 else DEFAULT_INPUT
    output_file = Path(sys.argv[2]).expanduser() if len(sys.argv) == 3 else DEFAULT_OUTPUT
    build(input_file.resolve(), output_file.resolve())
