import unittest
import json
import shutil
from datetime import date
from io import StringIO
from contextlib import redirect_stdout
from src.models import Doctor, Shift
from src.parallel import ParallelPlanner
from src.results import show_schedule


class TestOutput(unittest.TestCase):

    def setUp(self):
        self.doctors = [
            Doctor("adam", "Adam"),
            Doctor("barbora", "Barbora")
        ]

        self.shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1),
            Shift(date(2027, 1, 5), "day", 1),
            Shift(date(2027, 1, 5), "night", 1)
        ]

        self.rules = [
            {"type": "max_shifts_per_day", "max": 1}
        ]

    def cleanup(self, planner):
        planner.stop()

        if planner.result_path is not None:
            planner.result_path.unlink(missing_ok=True)

        if planner.log_directory is not None:
            shutil.rmtree(planner.log_directory)

    def create_planner(self, save_limit):
        planner = ParallelPlanner(
            self.doctors,
            self.shifts,
            self.rules,
            2,
            save_limit=save_limit
        )

        self.addCleanup(self.cleanup, planner)

        planner.start()

        for process in planner.workers:
            process.join(timeout=10)

            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode, 0)

        return planner

    def test_save_limit(self):
        planner = self.create_planner(2)

        with open(planner.result_path, encoding="utf-8") as file:
            results = [json.loads(line) for line in file]

        self.assertEqual(planner.total.value, 4)
        self.assertEqual(len(results), 2)
        self.assertEqual([result["number"] for result in results], [1, 2])

    def test_save_all(self):
        planner = self.create_planner(0)

        with open(planner.result_path, encoding="utf-8") as file:
            results = [json.loads(line) for line in file]

        self.assertEqual(len(results), 4)

        schedules = {
            tuple(
                shift["doctors"][0]["id"]
                for shift in result["shifts"]
            )
            for result in results
        }

        self.assertEqual(len(schedules), 4)

        with redirect_stdout(StringIO()) as output:
            show_schedule(planner.result_path, 1)

        self.assertIn("=== ROZPIS Č. 1 ===", output.getvalue())
        self.assertIn("=== VYTÍŽENOST LÉKAŘŮ ===", output.getvalue())

    def test_logs(self):
        planner = self.create_planner(2)

        planner.status()

        main_log = (planner.log_directory / "main.log").read_text(
            encoding="utf-8"
        )

        self.assertIn("START", main_log)
        self.assertIn("STATUS", main_log)

        for process in planner.workers:
            worker_log = (
                planner.log_directory / f"{process.name}.log"
            ).read_text(encoding="utf-8")

            self.assertIn("START", worker_log)
            self.assertIn("END", worker_log)