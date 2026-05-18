"""
test_phase3.py — Phase 3 tests: personalities, student definitions, and topics.

These are pure data-validation tests — no Discord or LLM calls needed.

Coverage targets: personalities.py, students.py, topics.py
Gate: all tests pass, ≥70% combined coverage on the three files.

Run:
    pytest tests/test_phase3.py -v --cov=personalities --cov=students --cov=topics --cov-report=term-missing
"""

import pytest
import personalities
from students import STUDENTS
from topics import TOPICS


# ------------------------------------------------------------------ #
# personalities.py                                                     #
# ------------------------------------------------------------------ #

PERSONALITY_KEYS = [
    "OVERACHIEVER", "PROCRASTINATOR", "ATHLETE", "ARTIST", "GAMER",
    "SOCIALITE", "INTROVERT", "STEM_NERD", "TRANSFER", "ACTIVIST",
]


def test_all_expected_personality_keys_exist():
    """Every expected archetype key is defined in personalities.py."""
    for key in PERSONALITY_KEYS:
        assert hasattr(personalities, key), f"Missing personality: {key}"


def test_all_personalities_are_nonempty_strings():
    """Every personality value is a non-empty string."""
    for key in PERSONALITY_KEYS:
        value = getattr(personalities, key)
        assert isinstance(value, str), f"{key} is not a string"
        assert len(value.strip()) > 0, f"{key} is empty"


def test_personalities_are_sufficiently_detailed():
    """Each personality string is at least 50 characters (not a stub)."""
    for key in PERSONALITY_KEYS:
        value = getattr(personalities, key)
        assert len(value) >= 50, f"{key} personality is too short ({len(value)} chars)"


def test_all_ten_personalities_are_distinct():
    """No two personality strings are identical."""
    values = [getattr(personalities, k) for k in PERSONALITY_KEYS]
    assert len(set(values)) == len(values), "Duplicate personality strings found"


# ------------------------------------------------------------------ #
# students.py                                                          #
# ------------------------------------------------------------------ #

REQUIRED_FIELDS = ["name", "emoji", "avatar_url", "personality", "system_prompt"]


def test_students_list_is_nonempty():
    """STUDENTS contains at least one student."""
    assert len(STUDENTS) > 0


def test_students_list_has_twelve_entries():
    """STUDENTS contains exactly 12 student definitions."""
    assert len(STUDENTS) == 12


def test_every_student_has_required_fields():
    """Each student dict contains all required fields."""
    for student in STUDENTS:
        for field in REQUIRED_FIELDS:
            assert field in student, f"Student '{student.get('name', '?')}' missing field '{field}'"


def test_student_names_are_nonempty_strings():
    """Every student name is a non-empty string."""
    for student in STUDENTS:
        assert isinstance(student["name"], str)
        assert len(student["name"].strip()) > 0


def test_no_duplicate_student_names():
    """All student names are unique."""
    names = [s["name"] for s in STUDENTS]
    assert len(names) == len(set(names)), f"Duplicate names: {names}"


def test_student_emojis_are_nonempty_strings():
    """Every student emoji field is a non-empty string."""
    for student in STUDENTS:
        assert isinstance(student["emoji"], str)
        assert len(student["emoji"].strip()) > 0


def test_student_avatar_url_is_string_or_none():
    """avatar_url is either None or a non-empty string."""
    for student in STUDENTS:
        url = student["avatar_url"]
        assert url is None or (isinstance(url, str) and len(url) > 0), (
            f"Invalid avatar_url for {student['name']}: {url!r}"
        )


def test_student_personality_is_string():
    """Each student's personality field is a non-empty string."""
    for student in STUDENTS:
        assert isinstance(student["personality"], str)
        assert len(student["personality"].strip()) > 0


def test_student_system_prompt_contains_personality():
    """Each student's system_prompt includes their personality string."""
    for student in STUDENTS:
        assert student["personality"] in student["system_prompt"], (
            f"{student['name']}'s system_prompt does not include their personality"
        )


def test_student_system_prompts_are_distinct():
    """No two students share the same system_prompt."""
    prompts = [s["system_prompt"] for s in STUDENTS]
    assert len(prompts) == len(set(prompts)), "Duplicate system_prompts found"


def test_student_personality_is_a_known_archetype():
    """Each student's personality string matches one of the defined archetypes."""
    known = {getattr(personalities, k) for k in PERSONALITY_KEYS}
    for student in STUDENTS:
        assert student["personality"] in known, (
            f"{student['name']} has an unrecognised personality string"
        )


# ------------------------------------------------------------------ #
# topics.py                                                            #
# ------------------------------------------------------------------ #

def test_topics_is_a_list():
    """TOPICS is a list."""
    assert isinstance(TOPICS, list)


def test_topics_has_at_least_ten_entries():
    """TOPICS contains at least 10 discussion topics."""
    assert len(TOPICS) >= 10, f"Only {len(TOPICS)} topics defined"


def test_all_topics_are_nonempty_strings():
    """Every topic is a non-empty string."""
    for i, topic in enumerate(TOPICS):
        assert isinstance(topic, str), f"Topic {i} is not a string"
        assert len(topic.strip()) > 0, f"Topic {i} is empty"


def test_no_duplicate_topics():
    """All topic strings are unique."""
    assert len(TOPICS) == len(set(TOPICS)), "Duplicate topics found"
