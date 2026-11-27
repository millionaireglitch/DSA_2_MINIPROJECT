"""Reproducible dataset generators for campus directory names and misspellings."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Dict, List, Tuple

from src.ranker import CampusDictionary

FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Alice", "Amara", "Ananya", "Andrew", "Arjun",
    "Benjamin", "Bhavna", "Catherine", "Chaitanya", "Chloe", "Daniel", "Deepak",
    "Devika", "Elena", "Elizabeth", "Emily", "Ethan", "Farhan", "Fatima",
    "Gabriel", "Gaurav", "Grace", "Hannah", "Harsh", "Ishaan", "Jacob",
    "Jasmine", "Joanna", "John", "Jonathan", "Joseph", "Kabir", "Karan",
    "Katherine", "Kavya", "Liam", "Lucas", "Madhav", "Maya", "Meera",
    "Michael", "Mohammed", "Nadia", "Nandini", "Nathan", "Neha", "Nicholas",
    "Nikhil", "Noah", "Olivia", "Omkar", "Pooja", "Pranav", "Priya", "Rachel",
    "Rahul", "Rhea", "Rohan", "Saanvi", "Samuel", "Sara", "Sarah", "Shreya",
    "Siddharth", "Sneha", "Sophia", "Tanvi", "Varun", "Vikram", "Zainab",
]

LAST_NAMES = [
    "Agarwal", "Banerjee", "Bhattacharya", "Chaturvedi", "Chen", "Das",
    "Deshmukh", "Fernandes", "Garcia", "Gupta", "Iyer", "Jain", "Johnson",
    "Joshi", "Kapoor", "Khan", "Kulkarni", "Kumar", "Lee", "Malhotra",
    "Martinez", "Mehta", "Menon", "Mishra", "Mukherjee", "Nair", "Patel",
    "Pillai", "Prasad", "Rao", "Reddy", "Rodriguez", "Roy", "Sengupta",
    "Shah", "Sharma", "Singh", "Sinha", "Smith", "Subramanian", "Taylor",
    "Tiwari", "Varma", "Venkataraman", "Verma", "Williams", "Yadav", "Zhang",
]

SYLLABLES = [
    "an", "ar", "ch", "da", "de", "el", "en", "er", "ha", "in", "ja", "ka",
    "la", "li", "ma", "mi", "na", "ni", "om", "pa", "pr", "ra", "ri", "ro",
    "sa", "sh", "si", "ta", "ti", "va", "vi", "ya", "za",
]

CURATED_CAMPUS_ENTRIES: List[Tuple[str, int]] = [
    ("Sneha Chaturvedi", 45),
    ("Sneha Sharma", 80),
    ("Sneh Verma", 12),
    ("Michael Johnson", 120),
    ("Michelle Johnson", 35),
    ("John Smith", 200),
    ("Joan Smith", 30),
    ("Jon Smith", 40),
    ("Johan Smith", 15),
    ("Sara Khan", 95),
    ("Sarah Khan", 110),
    ("Aarav Patel", 75),
    ("Arjun Patel", 60),
    ("Katherine Lee", 88),
    ("Catherine Lee", 62),
    ("Siddharth Subramanian", 25),
    ("Ananya Bhattacharya", 34),
    ("Nikhil Deshmukh", 50),
    ("Priya Venkataraman", 22),
    ("Rohan Kulkarni", 41),
]


@dataclass(frozen=True)
class QueryCase:
    """A deliberately misspelled query paired with its ground-truth target."""

    query: str
    target: str
    category: str


def generate_campus_directory(n: int, seed: int = 42) -> CampusDictionary:
    """Generate a reproducible campus directory of n distinct entries with Zipf-like frequencies."""
    rng = random.Random(seed)
    seen = set()
    entries: List[Tuple[str, int]] = []

    # Include curated realistic names when n is large enough.
    for name, freq in CURATED_CAMPUS_ENTRIES:
        if len(entries) >= n:
            break
        key = name.lower()
        if key not in seen:
            seen.add(key)
            entries.append((name, freq))

    # Deterministic combinatorial expansion using first/last names and synthetic tokens.
    idx = 0
    while len(entries) < n:
        mode = idx % 4
        if mode == 0:
            first = FIRST_NAMES[rng.randrange(len(FIRST_NAMES))]
            last = LAST_NAMES[rng.randrange(len(LAST_NAMES))]
            candidate = f"{first} {last}"
        elif mode == 1:
            first = FIRST_NAMES[rng.randrange(len(FIRST_NAMES))]
            mid = chr(ord("A") + rng.randrange(26))
            last = LAST_NAMES[rng.randrange(len(LAST_NAMES))]
            candidate = f"{first} {mid}. {last}"
        elif mode == 2:
            # Realistic single-token username/mononym of varying length (5..14).
            syll_count = rng.randint(2, 5)
            token = "".join(SYLLABLES[rng.randrange(len(SYLLABLES))] for _ in range(syll_count))
            candidate = token.capitalize()
        else:
            # Compound or hyphenated academic directory name.
            first = "".join(SYLLABLES[rng.randrange(len(SYLLABLES))] for _ in range(rng.randint(2, 3))).capitalize()
            last1 = LAST_NAMES[rng.randrange(len(LAST_NAMES))]
            last2 = LAST_NAMES[rng.randrange(len(LAST_NAMES))]
            candidate = f"{first} {last1}-{last2}"

        key = candidate.lower()
        if key not in seen:
            seen.add(key)
            # Zipf-like popularity weight: few common names, many rare names.
            freq = max(1, int(500 / ((len(entries) % 100) + 1)))
            entries.append((candidate, freq))
        idx += 1

    return CampusDictionary.from_names(entries, deduplicate=True)


def generate_uniform_length_directory(
    n: int,
    length: int = 12,
    shared_prefix: str = "",
    seed: int = 123,
) -> CampusDictionary:
    """Generate an adversarial dictionary where every entry has identical length.

    This defeats length-difference pruning (0% of entries pruned by length).
    When shared_prefix is non-empty, early row abort in banded DP is also delayed.
    """
    rng = random.Random(seed)
    alphabet = "abcdefghijklmnopqrstuvwxyz"
    suffix_len = length - len(shared_prefix)
    if suffix_len <= 0:
        raise ValueError("length must exceed len(shared_prefix)")

    seen = set()
    entries: List[Tuple[str, int]] = []
    while len(entries) < n:
        suffix = "".join(alphabet[rng.randrange(len(alphabet))] for _ in range(suffix_len))
        name = f"{shared_prefix}{suffix}"
        if name not in seen:
            seen.add(name)
            entries.append((name, 1 + (len(entries) % 10)))
    return CampusDictionary.from_names(entries, deduplicate=False)


def corrupt_insertion(word: str, rng: random.Random) -> str:
    pos = rng.randrange(len(word) + 1)
    ch = rng.choice("etaoinshrdlu")
    return word[:pos] + ch + word[pos:]


def corrupt_deletion(word: str, rng: random.Random) -> str:
    if len(word) <= 2:
        return word
    # Avoid deleting spaces so word shape stays realistic; pick non-space index if possible.
    indices = [i for i, c in enumerate(word) if c != " "]
    pos = rng.choice(indices)
    return word[:pos] + word[pos + 1 :]


def corrupt_substitution(word: str, rng: random.Random) -> str:
    indices = [i for i, c in enumerate(word) if c != " "]
    pos = rng.choice(indices)
    orig = word[pos]
    repl = rng.choice([c for c in "aeiounrstl" if c != orig])
    return word[:pos] + repl + word[pos + 1 :]


def corrupt_transposition(word: str, rng: random.Random) -> str:
    pairs = [
        i
        for i in range(len(word) - 1)
        if word[i] != word[i + 1] and word[i] != " " and word[i + 1] != " "
    ]
    if not pairs:
        return corrupt_substitution(word, rng)
    pos = rng.choice(pairs)
    return word[:pos] + word[pos + 1] + word[pos] + word[pos + 2 :]


def generate_misspelled_queries(
    dictionary: CampusDictionary,
    per_category: int = 25,
    seed: int = 99,
) -> List[QueryCase]:
    """Generate categorized deliberately misspelled queries from a dictionary."""
    rng = random.Random(seed)
    eligible = [e.normalized for e in dictionary.entries if len(e.normalized) >= 6]
    if not eligible:
        eligible = [e.normalized for e in dictionary.entries]

    cases: List[QueryCase] = []
    generators: Dict[str, callable] = {
        "insertion": corrupt_insertion,
        "deletion": corrupt_deletion,
        "substitution": corrupt_substitution,
        "transposition": corrupt_transposition,
    }

    for category, fn in generators.items():
        sampled = rng.sample(eligible, min(per_category, len(eligible)))
        for target in sampled:
            q = fn(target, rng)
            if q == target:
                q = corrupt_substitution(target, rng)
            cases.append(QueryCase(query=q, target=target, category=category))

    # Two-edit queries (mix of insertion/deletion/substitution)
    sampled_two = rng.sample(eligible, min(per_category, len(eligible)))
    for target in sampled_two:
        q = corrupt_substitution(corrupt_deletion(target, rng), rng)
        cases.append(QueryCase(query=q, target=target, category="two_edit"))

    return cases
