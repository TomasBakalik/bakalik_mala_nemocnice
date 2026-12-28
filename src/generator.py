from itertools import combinations
from src.rules import is_valid_assignment


def generate_schedules(doctors, shifts, rules, schedule=()):
    index = len(schedule)

    if index == len(shifts):
        yield schedule
        return

    shift = shifts[index]

    for team in combinations(doctors, shift.required_doctors):
        if is_valid_assignment(shift, team, shifts, schedule, rules):
            yield from generate_schedules(
                doctors,
                shifts,
                rules,
                schedule + (team,)
            )