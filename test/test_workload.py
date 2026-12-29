import unittest
from datetime import date
from src.models import Doctor, Shift
from src.results import calculate_workload


class TestWorkload(unittest.TestCase):

    def test_workload_and_preference(self):
        adam = Doctor("adam", "Adam", preferred_shift="day")
        barbora = Doctor("barbora", "Barbora", preferred_shift="night")

        shifts = [
            Shift(date(2027, 1, 4), "day", 1),
            Shift(date(2027, 1, 4), "night", 1)
        ]

        schedule = ((adam,), (barbora,))

        result = calculate_workload([adam, barbora], shifts, schedule)

        self.assertEqual(result[0]["hours"], 12)
        self.assertEqual(result[0]["preferred_matches"], 1)
        self.assertEqual(result[1]["hours"], 12)
        self.assertEqual(result[1]["preferred_matches"], 1)

    def test_unassigned_doctor(self):
        adam = Doctor("adam", "Adam")
        barbora = Doctor("barbora", "Barbora")

        shifts = [Shift(date(2027, 1, 4), "day", 1)]
        schedule = ((adam,),)

        result = calculate_workload([adam, barbora], shifts, schedule)

        self.assertEqual(result[1]["total"], 0)
        self.assertEqual(result[1]["hours"], 0)