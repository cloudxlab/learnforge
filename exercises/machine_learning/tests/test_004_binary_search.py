"""Hidden test suite for the binary search exercise (ml_004).

Imports the learner's solution from solution.py, which lives in the same
temp directory as this test file when the CodeRunner executes it.
"""
import pytest

from solution import binary_search


# ── basic correctness ──────────────────────────────────────────────────────────

def test_found_at_beginning():
    assert binary_search([1, 3, 5, 7, 9], 1) == 0


def test_found_at_end():
    assert binary_search([1, 3, 5, 7, 9], 9) == 4


def test_found_in_middle():
    assert binary_search([1, 3, 5, 7, 9], 5) == 2


def test_not_found_returns_minus_one():
    assert binary_search([1, 3, 5, 7, 9], 4) == -1


def test_not_found_below_range():
    assert binary_search([1, 3, 5, 7, 9], 0) == -1


def test_not_found_above_range():
    assert binary_search([1, 3, 5, 7, 9], 100) == -1


# ── edge cases ─────────────────────────────────────────────────────────────────

def test_empty_array():
    assert binary_search([], 1) == -1


def test_single_element_found():
    assert binary_search([42], 42) == 0


def test_single_element_not_found():
    assert binary_search([42], 7) == -1


def test_two_elements_first():
    assert binary_search([3, 9], 3) == 0


def test_two_elements_second():
    assert binary_search([3, 9], 9) == 1


# ── negative numbers ───────────────────────────────────────────────────────────

def test_negative_numbers():
    assert binary_search([-10, -5, -1, 0, 3], -5) == 1


def test_all_negative():
    assert binary_search([-100, -50, -20], -20) == 2


# ── larger input ───────────────────────────────────────────────────────────────

def test_large_sorted_array():
    arr = list(range(0, 10_000, 2))   # [0, 2, 4, ..., 9998]
    assert binary_search(arr, 500) == 250


def test_large_array_not_found():
    arr = list(range(0, 10_000, 2))
    assert binary_search(arr, 501) == -1  # 501 is odd, not in even-only list
