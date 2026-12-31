import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from src.configuration import load_config
from src.generator import generate_schedules


class TestConfiguration(unittest.TestCase):

    def setUp(self):
        self.data = {
            "start_date": "2027-01-04",
            "days": 2,
            "doctors": [
                {"id": "adam", "name": "Adam"},
                {"id": "barbora", "name": "Barbora"}
            ],
            "staffing": {
                "day": {"required_doctors": 1},
                "night": {"required_doctors": 1}
            },
            "rules": [
                {"type": "max_shifts_per_day", "max": 1}
            ]
        }

    def load_data(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "test_config.json"
            path.write_text(json.dumps(self.data), encoding="utf-8")
            return load_config(path)

    def test_valid_config(self):
        doctors, shifts, rules = self.load_data()

        self.assertEqual(len(doctors), 2)
        self.assertEqual(len(shifts), 4)
        self.assertEqual(len(rules), 1)

    def test_description(self):
        self.data["description"] = "Ukázková konfigurace nemocnice."

        doctors, shifts, rules = self.load_data()

        self.assertEqual(len(doctors), 2)
        self.assertEqual(len(shifts), 4)
        self.assertEqual(len(rules), 1)

    def test_invalid_description(self):
        self.data["description"] = 123

        with self.assertRaises(ValueError):
            self.load_data()

    def test_weekend_staffing(self):
        self.data["start_date"] = "2027-01-08"

        self.data["staffing"]["day"] = {
            "required_doctors": 2,
            "required_qualifications": {"surgery": 1}
        }

        self.data["weekend_staffing"] = {
            "day": {"required_doctors": 1}
        }

        doctors, shifts, rules = self.load_data()

        self.assertEqual(shifts[0].required_doctors, 2)
        self.assertEqual(shifts[2].required_doctors, 1)
        self.assertEqual(shifts[2].required_qualifications, {"surgery": 1})

    def test_negative_days(self):
        self.data["days"] = -5

        with self.assertRaises(ValueError):
            self.load_data()

    def test_duplicate_doctor_id(self):
        self.data["doctors"][1]["id"] = "adam"

        with self.assertRaises(ValueError):
            self.load_data()

    def test_unknown_rule(self):
        self.data["rules"] = [{"type": "unknown"}]

        with self.assertRaises(ValueError):
            self.load_data()

    def test_unknown_doctor(self):
        self.data["rules"] = [{
            "type": "unavailable",
            "doctors": ["unknown"]
        }]

        with self.assertRaises(ValueError):
            self.load_data()

    def test_invalid_date(self):
        self.data["start_date"] = "2027-02-30"

        with self.assertRaises(ValueError):
            self.load_data()

    def test_invalid_min_max(self):
        self.data["rules"] = [{
            "type": "shift_count",
            "doctors": ["adam"],
            "min": 3,
            "max": 2
        }]

        with self.assertRaises(ValueError):
            self.load_data()

    def test_unknown_field(self):
        self.data["rules"] = [{
            "type": "unavailable",
            "doctors": ["adam"],
            "week_day": [0]
        }]

        with self.assertRaises(ValueError):
            self.load_data()

    def test_insufficient_staff(self):
        self.data["staffing"]["day"]["required_doctors"] = 3

        doctors, shifts, rules = self.load_data()

        schedules = list(generate_schedules(doctors, shifts, rules))

        self.assertEqual(len(schedules), 0)