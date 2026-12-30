import unittest
from datetime import date
from src.models import Doctor, Shift
from src.precheck import find_impossible_requirement


class TestPrecheck(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            Doctor("adam", "Adam", {"surgery"}),
            Doctor("barbora", "Barbora")
        ]

    def test_insufficient_doctors(self):
        shifts = [Shift(date(2027, 1, 4), "day", 3)]

        result = find_impossible_requirement(self.doctors, shifts, [])

        self.assertIsNotNone(result)
        self.assertIn("nedostatek lékařů", result)
        self.assertIn("Požadováno: 3, dostupných: 2", result)

    def test_insufficient_qualifications(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 2, {"surgery": 2})
        ]

        result = find_impossible_requirement(self.doctors, shifts, [])

        self.assertIsNotNone(result)
        self.assertIn("nesplnitelný požadavek na kvalifikaci surgery", result)
        self.assertIn("Požadováno: 2", result)
        self.assertIn("dostupných kvalifikovaných lékařů: 1", result)

    def test_insufficient_daily_capacity(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1)
        ]

        rules = [
            {"type": "max_shifts_per_day", "max": 1},
            {"type": "unavailable", "doctors": ["barbora"]}
        ]

        result = find_impossible_requirement(self.doctors, shifts, rules)

        self.assertIsNotNone(result)
        self.assertIn("nedostatečná denní kapacita", result)
        self.assertIn("Požadováno obsadit 2 míst", result)
        self.assertIn("dostupná kapacita: 1", result)

    def test_valid_configuration(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1)
        ]

        rules = [{"type": "max_shifts_per_day", "max": 1}]

        result = find_impossible_requirement(self.doctors, shifts, rules)

        self.assertIsNone(result)