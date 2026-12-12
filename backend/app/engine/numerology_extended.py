"""Extended numerology calculations: Expression, Soul Urge, Personality, Maturity, Cycles, Pinnacles, Challenges."""

from datetime import datetime
from typing import Dict, List, Optional

from app.interpretation.translations import get_translation

from .constants import (
    LETTER_VALUES,
    plain_letters,
    reduce_number,
    split_vowels_consonants,
)

# Karmic debt numbers and their core meanings
KARMIC_DEBT_NUMBERS: Dict[int, Dict] = {
    13: {
        "label": "Karmic Debt 13/4",
        "theme": "Laziness redeemed through discipline",
        "description": "Past-life tendencies toward laziness or off-loading burdens onto others. This life demands hard work, responsibility, and building solid foundations from the ground up.",
    },
    14: {
        "label": "Karmic Debt 14/5",
        "theme": "Excess redeemed through moderation",
        "description": "Past-life overindulgence in sensory pleasures or abuse of freedom. This life calls for adaptability, temperance, and embracing change without escapism or addiction.",
    },
    16: {
        "label": "Karmic Debt 16/7",
        "theme": "Ego dissolved through humility",
        "description": "Past-life misuse of love, trust, or spiritual power. This life brings unexpected ego collapses that clear the way for genuine spiritual growth and inner truth.",
    },
    19: {
        "label": "Karmic Debt 19/1",
        "theme": "Selfishness redeemed through compassionate independence",
        "description": "Past-life abuse of power and self-centeredness. This life requires true self-reliance without trampling others — independence balanced with empathy and cooperation.",
    },
}

NUMBER_MEANINGS = {
    1: {
        "keyword": "Leadership",
        "description": "Independent pioneer. Forge your own path.",
    },
    2: {
        "keyword": "Cooperation",
        "description": "Diplomatic partner. Excel through collaboration.",
    },
    3: {
        "keyword": "Expression",
        "description": "Creative communicator. Let your artistry shine.",
    },
    4: {
        "keyword": "Foundation",
        "description": "Practical builder. Create lasting structures.",
    },
    5: {
        "keyword": "Freedom",
        "description": "Adventurous spirit. Embrace change and variety.",
    },
    6: {
        "keyword": "Responsibility",
        "description": "Nurturing caretaker. Serve through love.",
    },
    7: {
        "keyword": "Analysis",
        "description": "Spiritual seeker. Trust deeper truths.",
    },
    8: {
        "keyword": "Power",
        "description": "Ambitious achiever. Master material success.",
    },
    9: {
        "keyword": "Humanitarianism",
        "description": "Compassionate visionary. Serve the greater good.",
    },
    11: {
        "keyword": "Illumination",
        "description": "Intuitive visionary. Trust your inner light.",
    },
    22: {
        "keyword": "Master Builder",
        "description": "Powerful manifestor. Build a lasting legacy.",
    },
    33: {
        "keyword": "Master Teacher",
        "description": "Spiritual healer. Uplift through love.",
    },
}


def calculate_expression_number(full_name: str) -> int:
    """Expression/Destiny Number: Sum of all letters in birth name."""
    name = plain_letters(full_name).replace(" ", "").replace("-", "")
    total = sum(LETTER_VALUES.get(c, 0) for c in name if c.isalpha())
    return reduce_number(total)


def calculate_soul_urge_number(full_name: str) -> int:
    """Soul Urge/Heart's Desire: Sum of vowels only."""
    vowels, _ = split_vowels_consonants(full_name)
    return reduce_number(sum(LETTER_VALUES.get(c, 0) for c in vowels))


def _find_karmic_debts(name: str, dob: str) -> List[Dict]:
    """Detect karmic debt numbers (13, 14, 16, 19) in pre-reduction intermediates of core numbers."""
    found: Dict[int, List[str]] = {}

    def _check(label: str, raw_sum: int) -> None:
        """Walk the reduction chain and flag any karmic debt intermediate."""
        n = abs(raw_sum)
        while n > 9 and n not in {11, 22, 33}:
            if n in KARMIC_DEBT_NUMBERS:
                found.setdefault(n, [])
                if label not in found[n]:
                    found[n].append(label)
            n = sum(int(d) for d in str(n))

    # Life Path: check the sum of reduced month + day + year components
    parts = dob.split("-")
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])
    month_r = reduce_number(month, keep_master=False)
    day_r = reduce_number(day, keep_master=False)
    year_r = reduce_number(year, keep_master=False)
    _check("life_path", month_r + day_r + year_r)

    # Expression: raw sum of all letter values
    clean = plain_letters(name).replace(" ", "").replace("-", "")
    _check("expression", sum(LETTER_VALUES.get(c, 0) for c in clean if c.isalpha()))

    # Soul Urge and Personality: raw sums of vowel and consonant letter values
    vowels, consonants = split_vowels_consonants(name)
    _check("soul_urge", sum(LETTER_VALUES.get(c, 0) for c in vowels))
    _check("personality", sum(LETTER_VALUES.get(c, 0) for c in consonants))

    return [
        {"raw": n, "sources": sources, **KARMIC_DEBT_NUMBERS[n]}
        for n, sources in sorted(found.items())
    ]


def calculate_personality_number(full_name: str) -> int:
    """Personality Number: Sum of consonants only."""
    _, consonants = split_vowels_consonants(full_name)
    return reduce_number(sum(LETTER_VALUES.get(c, 0) for c in consonants))


def calculate_maturity_number(life_path: int, expression: int) -> int:
    """Maturity Number: Life Path + Expression, reduced."""
    return reduce_number(life_path + expression)


def calculate_personal_year(dob: str, year: int = None) -> int:
    """Personal Year: birth month + birth day + current year, reduced to 1-9.

    Personal cycles run 1 to 9 everywhere in the product, the same as the iOS
    app shows them. Master numbers belong to the core numbers (Life Path,
    Expression, Soul Urge); a cycle that passes through 11 or 22 is still a 2
    or a 4. The daily reading notes a master day separately.
    """
    parts = dob.split("-")
    month, day = int(parts[1]), int(parts[2])
    if year is None:
        year = datetime.now().year
    return reduce_number(month + day + year, keep_master=False)


def calculate_personal_month(personal_year: int, month: int) -> int:
    """Personal Month: Personal Year + calendar month, reduced to 1-9."""
    return reduce_number(personal_year + month, keep_master=False)


def calculate_personal_day(personal_month: int, day: int) -> int:
    """Personal Day: Personal Month + calendar day, reduced to 1-9."""
    return reduce_number(personal_month + day, keep_master=False)


# Short 1-line phase themes per Pinnacle numerological value
PINNACLE_THEMES: Dict[int, str] = {
    1: "A phase of independence — initiate, lead, and forge your own path.",
    2: "A phase of cooperation — develop patience, sensitivity, and partnerships.",
    3: "A phase of expression — creative energy, communication, and social joy.",
    4: "A phase of foundations — disciplined effort, structure, and lasting stability.",
    5: "A phase of freedom — embrace change, adventure, and new experiences.",
    6: "A phase of responsibility — home, family, healing, and service.",
    7: "A phase of inner growth — seek wisdom, solitude, and spiritual truth.",
    8: "A phase of achievement — material mastery, authority, and ambition.",
    9: "A phase of completion — release the past and serve with compassion.",
    11: "A phase of illumination — heightened intuition and inspired vision.",
    22: "A phase of mastery — build something lasting and of lasting significance.",
}


def calculate_pinnacles(dob: str, lang: str = "en") -> List[Dict]:
    """Calculate the 4 Pinnacles with their periods and numbers."""
    parts = dob.split("-")
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])

    # Reduce each component
    month_r = reduce_number(month, keep_master=False)
    day_r = reduce_number(day, keep_master=False)
    year_r = reduce_number(year, keep_master=False)

    # Life Path for timing, reduced to one digit: a master 11 or 22 times the
    # pinnacles as 2 or 4, so the first pinnacle always ends between 27 and 35.
    life_path = reduce_number(month_r + day_r + year_r, keep_master=False)

    # Pinnacle numbers
    p1 = reduce_number(month_r + day_r)
    p2 = reduce_number(day_r + year_r)
    p3 = reduce_number(p1 + p2)
    p4 = reduce_number(month_r + year_r)

    # Pinnacle timing (36 - Life Path = end of first pinnacle)
    first_end = 36 - life_path
    birth_year = year

    # Localize period strings
    if lang == "en":
        period1 = f"Birth to age {first_end}"
        period2 = f"Age {first_end + 1} to {first_end + 9}"
        period3 = f"Age {first_end + 10} to {first_end + 18}"
        period4 = f"Age {first_end + 19} onwards"
    else:
        # Templates
        t_birth = (
            get_translation(lang, "numerology_periods", "birth_to_age")
            or "Birth to age {age}"
        )
        t_range = (
            get_translation(lang, "numerology_periods", "age_range")
            or "Age {start} to {end}"
        )
        t_onwards = (
            get_translation(lang, "numerology_periods", "age_onwards")
            or "Age {start} onwards"
        )

        period1 = t_birth.format(age=first_end)
        period2 = t_range.format(start=first_end + 1, end=first_end + 9)
        period3 = t_range.format(start=first_end + 10, end=first_end + 18)
        period4 = t_onwards.format(start=first_end + 19)

    return [
        {
            "index": 1,
            "number": p1,
            "period": period1,
            "short_meaning": PINNACLE_THEMES.get(p1, ""),
            "start_year": birth_year,
            "end_year": birth_year + first_end,
        },
        {
            "index": 2,
            "number": p2,
            "period": period2,
            "short_meaning": PINNACLE_THEMES.get(p2, ""),
            "start_year": birth_year + first_end + 1,
            "end_year": birth_year + first_end + 9,
        },
        {
            "index": 3,
            "number": p3,
            "period": period3,
            "short_meaning": PINNACLE_THEMES.get(p3, ""),
            "start_year": birth_year + first_end + 10,
            "end_year": birth_year + first_end + 18,
        },
        {
            "index": 4,
            "number": p4,
            "period": period4,
            "short_meaning": PINNACLE_THEMES.get(p4, ""),
            "start_year": birth_year + first_end + 19,
            "end_year": None,
        },
    ]


# What each challenge number asks of you. A challenge is the difference of two
# reduced birth-date parts, so it is always 0-8.
CHALLENGE_MEANINGS = {
    0: {
        "keyword": "Choice",
        "description": "Every lesson is open to you, so the work is choosing which one to take on instead of drifting between them.",
    },
    1: {
        "keyword": "Self-reliance",
        "description": "Learning to stand on your own and act on your own judgment, without either leaning on others or overpowering them.",
    },
    2: {
        "keyword": "Sensitivity",
        "description": "Learning to trust your own worth without needing constant reassurance, and to stop taking small slights to heart.",
    },
    3: {
        "keyword": "Self-expression",
        "description": "Learning to say what you think and create without fear of judgment, and to focus instead of scattering your gifts.",
    },
    4: {
        "keyword": "Discipline",
        "description": "Learning patience and steady effort, and building order without becoming rigid or resisting all change.",
    },
    5: {
        "keyword": "Freedom",
        "description": "Learning to use freedom well: welcoming change without restlessness, excess or running from commitment.",
    },
    6: {
        "keyword": "Responsibility",
        "description": "Learning to care for others without taking over their burdens, and to accept people as they are rather than as ideals.",
    },
    7: {
        "keyword": "Faith",
        "description": "Learning to trust yourself and others, and to let people in instead of retreating into doubt or isolation.",
    },
    8: {
        "keyword": "Power and money",
        "description": "Learning a balanced relationship with money, status and control, so that ambition serves your life rather than running it.",
    },
}


def calculate_challenges(dob: str, lang: str = "en") -> List[Dict]:
    """Calculate the 4 Challenges (Pythagorean system)."""
    parts = dob.split("-")
    year, month, day = int(parts[0]), int(parts[1]), int(parts[2])

    month_r = reduce_number(month, keep_master=False)
    day_r = reduce_number(day, keep_master=False)
    year_r = reduce_number(year, keep_master=False)

    c1 = abs(month_r - day_r)  # First Challenge  (early life)
    c2 = abs(day_r - year_r)  # Second Challenge (middle life)
    c3 = abs(c1 - c2)  # Third Challenge  (main / lifelong)
    c4 = abs(month_r - year_r)  # Fourth Challenge (lifetime undertone)

    # Localize labels and descriptions
    if lang == "en":
        l1, d1 = (
            "First Challenge",
            "Early life lesson — shapes youth and young adulthood.",
        )
        l2, d2 = "Second Challenge", "Middle life lesson — shapes the mature years."
        l3, d3 = (
            "Main Challenge",
            "Lifelong lesson — the recurring theme across all phases.",
        )
        l4, d4 = (
            "Fourth Challenge",
            "Lifetime undertone — present at every stage of life.",
        )
    else:
        l1 = (
            get_translation(lang, "numerology_challenges", "first_label")
            or "First Challenge"
        )
        d1 = (
            get_translation(lang, "numerology_challenges", "first_desc")
            or "Early life lesson"
        )
        l2 = (
            get_translation(lang, "numerology_challenges", "second_label")
            or "Second Challenge"
        )
        d2 = (
            get_translation(lang, "numerology_challenges", "second_desc")
            or "Middle life lesson"
        )
        l3 = (
            get_translation(lang, "numerology_challenges", "main_label")
            or "Main Challenge"
        )
        d3 = (
            get_translation(lang, "numerology_challenges", "main_desc")
            or "Lifelong lesson"
        )
        l4 = (
            get_translation(lang, "numerology_challenges", "fourth_label")
            or "Fourth Challenge"
        )
        d4 = (
            get_translation(lang, "numerology_challenges", "fourth_desc")
            or "Lifetime undertone"
        )

    return [
        {
            "index": index,
            "number": number,
            "label": label,
            "description": description,
            "keyword": CHALLENGE_MEANINGS[number]["keyword"],
            "number_description": CHALLENGE_MEANINGS[number]["description"],
        }
        for index, number, label, description in (
            (1, c1, l1, d1),
            (2, c2, l2, d2),
            (3, c3, l3, d3),
            (4, c4, l4, d4),
        )
    ]


def get_number_meaning(num: int, lang: str = "en") -> Dict:
    """Get keyword and description for a number."""
    base_data = NUMBER_MEANINGS.get(
        num, {"keyword": "Unknown", "description": "Unique energy."}
    )

    if lang == "en":
        return base_data

    keyword_key = f"numerology_number_{num}_keyword"
    description_key = f"numerology_number_{num}_description"

    keyword = get_translation(lang, "numerology_meanings", keyword_key)
    description = get_translation(lang, "numerology_meanings", description_key)

    return {
        "keyword": keyword if keyword else base_data["keyword"],
        "description": description if description else base_data["description"],
    }


def get_full_numerology_profile(name: str, dob: str, lang: str = "en") -> Dict:
    """Generate complete numerology profile."""
    from .numerology import calculate_life_path_number

    life_path = calculate_life_path_number(dob)
    expression = calculate_expression_number(name)
    soul_urge = calculate_soul_urge_number(name)
    personality = calculate_personality_number(name)
    maturity = calculate_maturity_number(life_path, expression)

    now = datetime.now()
    personal_year = calculate_personal_year(dob, now.year)
    personal_month = calculate_personal_month(personal_year, now.month)
    personal_day = calculate_personal_day(personal_month, now.day)

    pinnacles = calculate_pinnacles(dob, lang=lang)
    challenges = calculate_challenges(dob, lang=lang)

    return {
        "core_numbers": {
            "life_path": {
                "number": life_path,
                **get_number_meaning(life_path, lang=lang),
            },
            "expression": {
                "number": expression,
                **get_number_meaning(expression, lang=lang),
            },
            "soul_urge": {
                "number": soul_urge,
                **get_number_meaning(soul_urge, lang=lang),
            },
            "personality": {
                "number": personality,
                **get_number_meaning(personality, lang=lang),
            },
            "maturity": {"number": maturity, **get_number_meaning(maturity, lang=lang)},
        },
        "cycles": {
            "personal_year": {
                "number": personal_year,
                **get_number_meaning(personal_year, lang=lang),
            },
            "personal_month": {
                "number": personal_month,
                **get_number_meaning(personal_month, lang=lang),
            },
            "personal_day": {
                "number": personal_day,
                **get_number_meaning(personal_day, lang=lang),
            },
        },
        "pinnacles": [
            {
                "index": p["index"],
                "number": p["number"],
                "period": p["period"],
                "short_meaning": p["short_meaning"],
                **get_number_meaning(p["number"], lang=lang),
            }
            for p in pinnacles
        ],
        "challenges": [
            {
                "index": c["index"],
                "number": c["number"],
                "label": c["label"],
                **get_number_meaning(c["number"], lang=lang),
            }
            for c in challenges
        ],
        "karmic_debts": _find_karmic_debts(name, dob),
        # --- Phase 4 additions ---
        "essence": calculate_essence_cycles(name, dob, now.year),
        "planes_of_expression": calculate_planes_of_expression(name),
        "balance_number": calculate_balance_number(name),
        "intensity_numbers": calculate_intensity_numbers(name),
        "bridge_numbers": calculate_bridge_numbers(
            life_path, expression, soul_urge, personality
        ),
        "hidden_passion": calculate_hidden_passion(name),
        "name_transit": calculate_name_transit(name, dob, now.year),
    }


def analyze_name(name: str, lang: str = "en") -> Dict:
    """Analyze any name for numerology numbers."""
    expression = calculate_expression_number(name)
    soul_urge = calculate_soul_urge_number(name)
    personality = calculate_personality_number(name)

    return {
        "name": name,
        "expression": {
            "number": expression,
            **get_number_meaning(expression, lang=lang),
        },
        "soul_urge": {"number": soul_urge, **get_number_meaning(soul_urge, lang=lang)},
        "personality": {
            "number": personality,
            **get_number_meaning(personality, lang=lang),
        },
    }


# ---------------------------------------------------------------------------
# Phase 4 additions
# ---------------------------------------------------------------------------

# Planes of Expression letter assignments (26 letters, no overlap)
_PLANE_LETTERS: Dict[str, set] = {
    "physical": set("demvw"),  # D E M V W
    "mental": set("ahjnp"),  # A H J N P
    "emotional": set("biorst xz"),  # B I O R S T X Z  (space excluded implicitly)
    "intuitive": set("cfgklquy"),  # C F G K L Q U Y
}
_PLANE_LETTERS["emotional"] = set("biorsttxz")  # tighten up (no space)

_PLANE_DESCRIPTIONS = {
    "physical": "Practical, hands-on, action-oriented — expresses through doing",
    "mental": "Intellectual, analytical, communicative — expresses through thinking",
    "emotional": "Feeling, empathetic, sensitive — expresses through emotion",
    "intuitive": "Spiritual, creative, perceptive — expresses through knowing",
}

_BRIDGE_MEANINGS = {
    0: "Numbers are in harmony — you naturally integrate these energies",
    1: "Independence and initiative needed to bridge the gap",
    2: "Cooperation, patience, and diplomacy bridge the gap",
    3: "Creative self-expression and joy bridge the gap",
    4: "Practical work and discipline bridge the gap",
    5: "Flexibility, adaptability, and change bridge the gap",
    6: "Service, responsibility, and love bridge the gap",
    7: "Spiritual understanding and inner work bridge the gap",
    8: "Material mastery, ambition, and authority bridge the gap",
    9: "Universal compassion and humanitarian action bridge the gap",
}


def calculate_essence_cycles(
    full_name: str, dob: str, ref_year: Optional[int] = None
) -> Dict:
    """
    Essence number for a given year.

    Each letter in a name has a duration equal to its Pythagorean value.
    Letters cycle through the name; the active letter for each name part
    at the reference age is the *transit*.  The Essence = sum of all
    transits, reduced.
    """
    if ref_year is None:
        ref_year = datetime.now().year

    birth_year = int(dob.split("-")[0])
    # Use whole-year age as of ref_year's birthday
    age = ref_year - birth_year

    parts = [p for p in full_name.split() if p]
    essence_total = 0
    transits: List[Dict] = []

    for part in parts:
        letters = [c for c in plain_letters(part) if c.isalpha()]
        if not letters:
            continue

        durations = [LETTER_VALUES.get(c, 9) or 9 for c in letters]  # value 0 → use 9
        cycle_len = sum(durations)
        if cycle_len == 0:
            continue

        pos_in_cycle = age % cycle_len
        cumulative = 0
        active_letter = letters[0]
        active_value = LETTER_VALUES.get(letters[0], 0)
        years_remaining = durations[0]

        for letter, duration in zip(letters, durations):
            if pos_in_cycle < cumulative + duration:
                active_letter = letter
                active_value = LETTER_VALUES.get(letter, 0)
                years_remaining = duration - (pos_in_cycle - cumulative)
                break
            cumulative += duration

        essence_total += active_value
        transits.append(
            {
                "name_part": part,
                "letter": active_letter.upper(),
                "value": active_value,
                "years_remaining": years_remaining,
            }
        )

    essence = reduce_number(essence_total)
    meaning = NUMBER_MEANINGS.get(essence, {})
    return {
        "essence": essence,
        "year": ref_year,
        "transits": transits,
        "keyword": meaning.get("keyword", ""),
        "description": meaning.get("description", ""),
        "interpretation": (
            f"Essence {essence} in {ref_year}: "
            f"{meaning.get('description', 'Transformative energy in motion.')}"
        ),
    }


def calculate_planes_of_expression(full_name: str) -> Dict:
    """
    Planes of Expression: Physical, Mental, Emotional, Intuitive.

    Counts and sums letter values per plane to reveal how a person's
    energy is most naturally expressed.
    """
    letters = [c for c in plain_letters(full_name) if c.isalpha()]
    counts: Dict[str, int] = {p: 0 for p in _PLANE_LETTERS}
    totals: Dict[str, int] = {p: 0 for p in _PLANE_LETTERS}

    for letter in letters:
        for plane, letter_set in _PLANE_LETTERS.items():
            if letter in letter_set:
                counts[plane] += 1
                totals[plane] += LETTER_VALUES.get(letter, 0)
                break

    dominant_plane = (
        max(counts, key=lambda p: counts[p]) if any(counts.values()) else "balanced"
    )

    planes_out = {}
    for plane in _PLANE_LETTERS:
        reduced = reduce_number(totals[plane]) if totals[plane] > 0 else 0
        planes_out[plane] = {
            "count": counts[plane],
            "total": totals[plane],
            "reduced": reduced,
            "description": _PLANE_DESCRIPTIONS[plane],
        }

    return {
        "planes": planes_out,
        "dominant_plane": dominant_plane,
        "interpretation": (
            f"Dominant plane: {dominant_plane.title()} — "
            f"{_PLANE_DESCRIPTIONS.get(dominant_plane, 'Balanced across all planes')}."
        ),
    }


def calculate_balance_number(full_name: str) -> Dict:
    """
    Balance Number: sum of the first letter of each name segment, reduced.

    Reveals how a person handles stress and emotional imbalance.
    """
    parts = [p for p in plain_letters(full_name).split() if p and p[0].isalpha()]
    first_letters = [p[0] for p in parts]
    total = sum(LETTER_VALUES.get(c, 0) for c in first_letters)
    balance = reduce_number(total)
    meaning = NUMBER_MEANINGS.get(
        balance, {"keyword": "Unique", "description": "Unique balancing energy."}
    )
    return {
        "number": balance,
        "first_letters": [c.upper() for c in first_letters],
        "keyword": meaning["keyword"],
        "description": meaning["description"],
    }


def calculate_intensity_numbers(full_name: str) -> Dict:
    """
    Intensity Number Table: counts how many times each digit 1–9 appears
    across all letter values in the full birth name.

    - Most frequent digit(s) = intensities / strengths
    - Absent digit(s) = missing energies / karmic challenges
    """
    letters = [c for c in plain_letters(full_name) if c.isalpha()]
    digit_counts: Dict[int, int] = {i: 0 for i in range(1, 10)}

    for letter in letters:
        val = LETTER_VALUES.get(letter, 0)
        if val in digit_counts:
            digit_counts[val] += 1

    max_count = max(digit_counts.values()) if digit_counts else 0
    intensities = [n for n, c in digit_counts.items() if c == max_count and c > 0]
    missing = [n for n, c in digit_counts.items() if c == 0]

    return {
        "table": digit_counts,
        "intensities": intensities,
        "missing": missing,
        "most_frequent_count": max_count,
    }


def calculate_bridge_numbers(
    life_path: int,
    expression: int,
    soul_urge: Optional[int] = None,
    personality: Optional[int] = None,
) -> Dict:
    """
    Bridge Numbers: the numerical gap between core numbers.

    Bridge 1 (Life Path ↔ Expression) — integrating who you are with your potential.
    Bridge 2 (Soul Urge ↔ Personality) — integrating inner desires with outer image.
    Bridge 0 means the energies already flow naturally together.
    """

    def _single(n: int) -> int:
        """Reduce master numbers to single digit for bridge arithmetic."""
        if n in (11, 22, 33):
            return n % 9 or 9
        return n

    bridge1 = abs(_single(life_path) - _single(expression))
    result: Dict = {
        "life_path_expression_bridge": bridge1,
        "life_path": life_path,
        "expression": expression,
        "interpretation_lp_exp": _BRIDGE_MEANINGS.get(bridge1, ""),
    }

    if soul_urge is not None and personality is not None:
        bridge2 = abs(_single(soul_urge) - _single(personality))
        result["soul_urge_personality_bridge"] = bridge2
        result["soul_urge"] = soul_urge
        result["personality"] = personality
        result["interpretation_su_pers"] = _BRIDGE_MEANINGS.get(bridge2, "")

    return result


def calculate_hidden_passion(full_name: str) -> Dict:
    """
    Hidden Passion Number: the most frequently recurring digit in the name.

    Unlike Expression (sum of all letters) this reveals an unconscious
    drive or obsession — an energy that keeps showing up naturally.
    """
    intensity = calculate_intensity_numbers(full_name)
    passions = intensity["intensities"]
    table = intensity["table"]

    meanings = [
        {
            "number": n,
            **NUMBER_MEANINGS.get(
                n, {"keyword": "Unique", "description": "Unique energy."}
            ),
        }
        for n in passions
    ]
    return {
        "numbers": passions,
        "count": intensity["most_frequent_count"],
        "table": table,
        "meanings": meanings,
        "interpretation": (
            f"Hidden Passion {'/'.join(str(n) for n in passions)}: "
            + " and ".join(m.get("description", "") for m in meanings)
        ),
    }


def calculate_name_transit(
    full_name: str, dob: str, ref_year: Optional[int] = None
) -> Dict:
    """
    Name Transit: which letter in each name part is active for a given year.

    Convention (when 3 name parts are present):
      First name  → Physical transit
      Middle name → Mental transit
      Last name   → Spiritual transit

    Returns the active letter, its value, and thematic focus for the year.
    """
    essence = calculate_essence_cycles(full_name, dob, ref_year)
    transits = essence["transits"]

    # Label physical/mental/spiritual when name has ≥2 parts
    labels = ["physical", "mental", "spiritual", "fourth", "fifth"]
    labelled = []
    for i, t in enumerate(transits):
        labelled.append(
            {
                **t,
                "transit_type": labels[i] if i < len(labels) else f"part_{i + 1}",
            }
        )

    return {
        "year": essence["year"],
        "transits": labelled,
        "essence": essence["essence"],
        "interpretation": essence["interpretation"],
    }
