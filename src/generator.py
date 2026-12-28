from itertools import combinations
from src.rules import is_valid_assignment


def generate_schedules(doctors, shifts, rules, schedule=(), should_continue=None):
    if should_continue is not None and not should_continue():
        return

    index = len(schedule)

    if index == len(shifts):
        yield schedule
        return

    shift = shifts[index]

    for team in combinations(doctors, shift.required_doctors):
        if should_continue is not None and not should_continue():
            return

        if is_valid_assignment(shift, team, shifts, schedule, rules):
            yield from generate_schedules(
                doctors,
                shifts,
                rules,
                schedule + (team,),
                should_continue
            )