import unittest
from datetime import date, timedelta
from src.models import Doctor, Shift
from src.parallel import ParallelPlanner


class TestParallel(unittest.TestCase):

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

    def wait_for_finish(self, planner):
        for process in planner.workers:
            process.join(timeout=10)

            self.assertFalse(process.is_alive())
            self.assertEqual(process.exitcode, 0)

    def test_all(self):
        for workers in [1, 2, 4]:
            planner = ParallelPlanner(
                self.doctors, self.shifts, self.rules, workers
            )

            self.addCleanup(planner.stop)

            planner.start()
            self.wait_for_finish(planner)

            self.assertEqual(planner.total.value, 4)

    def test_limit(self):
        planner = ParallelPlanner(
            self.doctors, self.shifts, self.rules, 4, "limit", limit=1
        )

        self.addCleanup(planner.stop)

        planner.start()
        self.wait_for_finish(planner)

        self.assertEqual(planner.total.value, 1)

    def test_limit_larger_than_total(self):
        planner = ParallelPlanner(
            self.doctors, self.shifts, self.rules, 4, "limit", limit=10
        )

        self.addCleanup(planner.stop)

        planner.start()
        self.wait_for_finish(planner)

        self.assertEqual(planner.total.value, 4)

    def create_stress_data(self):
        doctors = self.doctors + [
            Doctor("cyril", "Cyril"),
            Doctor("david", "David")
        ]

        shifts = []

        for i in range(10):
            day = date(2027, 1, 4) + timedelta(days=i)

            shifts.append(Shift(day, "day", 1))
            shifts.append(Shift(day, "night", 1))

        return doctors, shifts

    def test_parallel_limit(self):
        doctors, shifts = self.create_stress_data()

        planner = ParallelPlanner(
            doctors, shifts, self.rules, 4, "limit", limit=10000
        )

        self.addCleanup(planner.stop)

        planner.start()
        self.wait_for_finish(planner)

        self.assertEqual(planner.total.value, 10000)

        total = sum(counter.value for counter in planner.counters)

        self.assertEqual(total, 10000)

    def test_timeout(self):
        doctors, shifts = self.create_stress_data()

        planner = ParallelPlanner(
            doctors, shifts, self.rules, 4, "timeout", timeout=1
        )

        self.addCleanup(planner.stop)

        planner.start()
        self.wait_for_finish(planner)

        self.assertTrue(planner.timeout_event.is_set())
        self.assertFalse(planner.is_running())

    def test_stop(self):
        doctors, shifts = self.create_stress_data()

        planner = ParallelPlanner(
            doctors, shifts, self.rules, 4
        )

        self.addCleanup(planner.stop)

        planner.start()
        planner.stop()

        self.assertFalse(planner.is_running())