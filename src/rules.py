from datetime import timedelta


def matches_shift(shift, rule):
    day = shift.day.isoformat()

    if "dates" in rule and day not in rule["dates"]:
        return False

    if "except_dates" in rule and day in rule["except_dates"]:
        return False

    if "weekdays" in rule and shift.day.weekday() not in rule["weekdays"]:
        return False

    if "start_date" in rule and day < rule["start_date"]:
        return False

    if "end_date" in rule and day > rule["end_date"]:
        return False

    if "shift_types" in rule and shift.shift_type not in rule["shift_types"]:
        return False

    return True


def is_valid_shift_count(shift, shifts, schedule, rule):
    indices = []

    for index, item in enumerate(shifts):
        if rule.get("period") == "week":
            if item.day.isocalendar()[:2] != shift.day.isocalendar()[:2]:
                continue

        if matches_shift(item, rule):
            indices.append(index)

    if rule.get("period") == "week" and not indices:
        return True

    remaining = sum(
        index >= len(schedule) and shifts[index].required_doctors > 0
        for index in indices
    )

    for doctor_id in rule["doctors"]:
        count = sum(
            any(doctor.id == doctor_id for doctor in schedule[index])
            for index in indices
            if index < len(schedule)
        )

        if "max" in rule and count > rule["max"]:
            return False

        if "min" in rule and count + remaining < rule["min"]:
            return False

    return True


def is_valid_consecutive_days(shift, team, shifts, schedule, rule):
    for doctor in team:
        if doctor.id not in rule["doctors"]:
            continue

        worked_days = {
            previous_shift.day
            for previous_shift, previous_team in zip(shifts, schedule)
            if doctor in previous_team
        }

        count = 1
        day = shift.day - timedelta(days=1)

        while day in worked_days:
            count += 1
            day -= timedelta(days=1)

        if count > rule["max"]:
            return False

    return True


def is_valid_assignment(shift, team, shifts, schedule, rules):
    team_ids = {doctor.id for doctor in team}

    for qualification, minimum in shift.required_qualifications.items():
        count = sum(qualification in doctor.qualifications for doctor in team)

        if count < minimum:
            return False

    for rule in rules:
        rule_type = rule["type"]

        if rule_type == "max_shifts_per_day":
            for doctor in team:
                count = sum(
                    doctor in previous_team
                    for previous_shift, previous_team in zip(shifts, schedule)
                    if previous_shift.day == shift.day
                )

                if count >= rule["max"]:
                    return False

        elif rule_type == "unavailable":
            if matches_shift(shift, rule):
                if team_ids.intersection(rule["doctors"]):
                    return False

        elif rule_type == "forbidden_transition":
            if shift.shift_type == rule["to"]:
                for previous_shift, previous_team in zip(shifts, schedule):
                    if previous_shift.day == shift.day - timedelta(days=1):
                        if previous_shift.shift_type == rule["from"]:
                            for doctor in team:
                                if doctor in previous_team:
                                    if "doctors" not in rule or doctor.id in rule["doctors"]:
                                        return False

        elif rule_type == "forbidden_pair":
            if matches_shift(shift, rule):
                if set(rule["doctors"]).issubset(team_ids):
                    return False

        elif rule_type == "required_companion":
            if matches_shift(shift, rule):
                if rule["doctor"] in team_ids:
                    if not team_ids.intersection(rule["companions"]):
                        return False

        elif rule_type == "shift_count":
            if not is_valid_shift_count(shift, shifts, schedule + (team,), rule):
                return False

        elif rule_type == "max_consecutive_days":
            if not is_valid_consecutive_days(shift, team, shifts, schedule, rule):
                return False

        else:
            raise ValueError(f"Unknown rule type: {rule_type}")

    return True