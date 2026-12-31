import unittest
from datetime import date
from src.models import Doctor, Shift
from src.generator import generate_schedules


class TestRules(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            Doctor("adam", "Adam"),
            Doctor("barbora", "Barbora"),
            Doctor("cyril", "Cyril")
        ]

    def generate(self, shifts, rules):
        return list(generate_schedules(self.doctors, shifts, rules))

    def test_unavailable(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1)
        ]

        rules = [{
            "type": "unavailable",
            "doctors": ["adam"],
            "weekdays": [0],
            "shift_types": ["day"]
        }]

        schedules = self.generate(shifts, rules)

        self.assertEqual(len(schedules), 6)

        for schedule in schedules:
            self.assertNotEqual(schedule[0][0].id, "adam")

    def test_unavailable_interval(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 5), "day", 1),
            Shift(date(2027, 1, 6), "day", 1)
        ]

        rules = [{
            "type": "unavailable",
            "doctors": ["adam"],
            "start_date": "2027-01-04",
            "end_date": "2027-01-05",
            "except_dates": ["2027-01-05"]
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 18)

    def test_forbidden_transition(self):
        shifts = [
            Shift(date(2027, 1, 4), "night", 1),
            Shift(date(2027, 1, 5), "day", 1)
        ]

        rules = [{
            "type": "forbidden_transition",
            "from": "night",
            "to": "day"
        }]

        schedules = self.generate(shifts, rules)

        self.assertEqual(len(schedules), 6)

        for schedule in schedules:
            self.assertNotEqual(schedule[0][0].id, schedule[1][0].id)

    def test_forbidden_pair(self):
        shifts = [Shift(date(2027, 1, 4), "day", 2)]

        rules = [{
            "type": "forbidden_pair",
            "doctors": ["adam", "barbora"]
        }]

        schedules = self.generate(shifts, rules)

        self.assertEqual(len(schedules), 2)

        for schedule in schedules:
            ids = {doctor.id for doctor in schedule[0]}
            self.assertFalse({"adam", "barbora"}.issubset(ids))

    def test_required_companion(self):
        shifts = [Shift(date(2027, 1, 4), "day", 2)]

        rules = [{
            "type": "required_companion",
            "doctor": "adam",
            "companions": ["barbora"]
        }]

        schedules = self.generate(shifts, rules)

        self.assertEqual(len(schedules), 2)

        for schedule in schedules:
            ids = {doctor.id for doctor in schedule[0]}

            if "adam" in ids:
                self.assertIn("barbora", ids)

    def test_shift_count(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 5), "day", 1)
        ]

        rules = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "min": 1,
            "max": 1
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 4)

    def test_weekly_shift_count(self):
        shifts = [
            Shift(date(2027, 1, 10), "day", 1),
            Shift(date(2027, 1, 11), "day", 1)
        ]

        rules = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "period": "week",
            "min": 1
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 1)

    def test_weekly_shift_count_interval(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 11), "day", 1)
        ]

        rules = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "period": "week",
            "start_date": "2027-01-04",
            "end_date": "2027-01-10",
            "min": 1
        }]

        schedules = self.generate(shifts, rules)

        self.assertEqual(len(schedules), 3)

        for schedule in schedules:
            self.assertEqual(schedule[0][0].id, "adam")

        self.assertEqual(
            {schedule[1][0].id for schedule in schedules},
            {"adam", "barbora", "cyril"}
        )

    def test_weekly_shift_count_no_capacity(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 0),
            Shift(date(2027, 1, 11), "day", 1)
        ]

        rules = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "period": "week",
            "start_date": "2027-01-04",
            "end_date": "2027-01-10",
            "min": 1
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 0)

    def test_total_shift_count_no_matching_shifts(self):
        shifts = [Shift(date(2027, 1, 11), "day", 1)]

        rules = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "period": "total",
            "start_date": "2027-01-04",
            "end_date": "2027-01-10",
            "min": 1
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 0)

    def test_max_consecutive_days(self):
        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 5), "day", 1),
            Shift(date(2027, 1, 6), "day", 1)
        ]

        rules = [{
            "type": "max_consecutive_days",
            "doctors": ["adam"],
            "max": 2
        }]

        self.assertEqual(len(self.generate(shifts, rules)), 26)