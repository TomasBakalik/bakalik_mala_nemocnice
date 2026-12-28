import unittest
from datetime import date
from src.models import Doctor, Shift
from src.generator import generate_schedules


class TestGenerator(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            Doctor("adam", "Adam", {"surgery"}),
            Doctor("barbora", "Barbora")
        ]

        self.shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1),
            Shift(date(2027, 1, 5), "day", 1),
            Shift(date(2027, 1, 5), "night", 1)
        ]

    def test_without_rules(self):
        schedules = list(generate_schedules(self.doctors, self.shifts, []))

        self.assertEqual(len(schedules), 16)

    def test_max_shifts_per_day(self):
        rules = [{"type": "max_shifts_per_day", "max": 1}]

        schedules = list(generate_schedules(self.doctors, self.shifts, rules))

        self.assertEqual(len(schedules), 4)

        actual = {
            tuple(team[0].id for team in schedule)
            for schedule in schedules
        }

        expected = {
            ("adam", "barbora", "adam", "barbora"),
            ("adam", "barbora", "barbora", "adam"),
            ("barbora", "adam", "adam", "barbora"),
            ("barbora", "adam", "barbora", "adam")
        }

        self.assertEqual(actual, expected)

    def test_qualifications(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1, {"surgery": 1})
        ]

        schedules = list(generate_schedules(self.doctors, shifts, []))

        self.assertEqual(len(schedules), 1)
        self.assertEqual(schedules[0][0][0].id, "adam")

    def test_impossible_schedule(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 2),
            Shift(date(2027, 1, 4), "night", 2)
        ]

        rules = [{"type": "max_shifts_per_day", "max": 1}]

        schedules = list(generate_schedules(self.doctors, shifts, rules))

        self.assertEqual(len(schedules), 0)