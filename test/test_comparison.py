import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from io import StringIO
from contextlib import redirect_stdout
from src.models import Doctor, Shift
from src.results import save_schedule
from src.comparison import (
    read_schedules,
    compare_schedules,
    show_comparison
)


class TestComparison(unittest.TestCase):

    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)

        self.path = Path(directory.name) / "results.jsonl"

        adam = Doctor("adam", "Adam", preferred_shift="day")
        barbora = Doctor("barbora", "Barbora", preferred_shift="night")
        cyril = Doctor("cyril", "Cyril")

        doctors = [adam, barbora, cyril]

        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1),
            Shift(date(2027, 1, 5), "day", 1),
            Shift(date(2027, 1, 5), "night", 1)
        ]

        first = (
            (adam,),
            (barbora,),
            (adam,),
            (barbora,)
        )

        second = (
            (cyril,),
            (barbora,),
            (adam,),
            (cyril,)
        )

        save_schedule(self.path, 1, doctors, shifts, first)
        save_schedule(self.path, 2, doctors, shifts, second)

        results = read_schedules(self.path, [1, 2])

        self.first = results[1]
        self.second = results[2]

    def test_changed_shifts(self):
        result = compare_schedules(self.first, self.second)

        self.assertEqual(result["total_shifts"], 4)
        self.assertEqual(len(result["changed_shifts"]), 2)

        change = result["changed_shifts"][0]

        self.assertEqual(change["date"], "2027-01-04")
        self.assertEqual(change["type"], "day")
        self.assertEqual(change["removed"], ["Adam"])
        self.assertEqual(change["added"], ["Cyril"])

    def test_workload_changes(self):
        result = compare_schedules(self.first, self.second)

        changes = {
            item["id"]: item
            for item in result["workload_changes"]
        }

        self.assertEqual(changes["adam"]["hours_difference"], -12)
        self.assertEqual(changes["barbora"]["hours_difference"], -12)
        self.assertEqual(changes["cyril"]["hours_difference"], 24)

        self.assertEqual(result["first_gap"], 2)
        self.assertEqual(result["second_gap"], 1)

    def test_preferences(self):
        result = compare_schedules(self.first, self.second)

        self.assertTrue(result["has_preferences"])
        self.assertEqual(result["first_preferences"], 4)
        self.assertEqual(result["second_preferences"], 2)

    def test_identical_schedules(self):
        result = compare_schedules(self.first, self.first)

        self.assertEqual(result["changed_shifts"], [])

        for item in result["workload_changes"]:
            self.assertEqual(item["hours_difference"], 0)

    def test_missing_schedule(self):
        with redirect_stdout(StringIO()) as output:
            show_comparison(self.path, 1, 99)

        self.assertIn("Rozpis č. 99 není uložen", output.getvalue())

    def test_show_comparison(self):
        with redirect_stdout(StringIO()) as output:
            show_comparison(self.path, 1, 2)

        self.assertIn("=== POROVNÁNÍ ROZPISŮ ===", output.getvalue())
        self.assertIn("Změněné směny: 2/4", output.getvalue())