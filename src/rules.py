def is_valid_assignment(shift, team, shifts, schedule, rules):
    for qualification, minimum in shift.required_qualifications.items():
        count = sum(qualification in doctor.qualifications for doctor in team)

        if count < minimum:
            return False

    for rule in rules:
        if rule["type"] == "max_shifts_per_day":
            for doctor in team:
                count = sum(
                    doctor in previous_team
                    for previous_shift, previous_team in zip(shifts, schedule)
                    if previous_shift.day == shift.day
                )

                if count >= rule["max"]:
                    return False

    return True