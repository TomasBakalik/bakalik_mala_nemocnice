from src.rules import matches_shift


def available_doctors(doctors, shift, rules):
    return [
        doctor for doctor in doctors
        if not any(
            rule["type"] == "unavailable"
            and doctor.id in rule["doctors"]
            and matches_shift(shift, rule)
            for rule in rules
        )
    ]


def find_impossible_requirement(doctors, shifts, rules, should_continue=None):
    requirements = {}
    availability = {}

    for shift in shifts:
        if should_continue is not None and not should_continue():
            return None

        available = available_doctors(doctors, shift, rules)

        if len(available) < shift.required_doctors:
            return f"{shift.day} {shift.shift_type}: insufficient doctors"

        for qualification, minimum in shift.required_qualifications.items():
            count = sum(
                qualification in doctor.qualifications
                for doctor in available
            )

            if count < minimum or minimum > shift.required_doctors:
                return f"{shift.day} {shift.shift_type}: insufficient qualifications"

        requirements[shift.day] = (
            requirements.get(shift.day, 0) + shift.required_doctors
        )

        counts = availability.setdefault(shift.day, {})

        for doctor in available:
            counts[doctor.id] = counts.get(doctor.id, 0) + 1

    limits = [
        rule["max"]
        for rule in rules
        if rule["type"] == "max_shifts_per_day"
    ]

    if limits:
        daily_limit = min(limits)

        for day, required in requirements.items():
            if should_continue is not None and not should_continue():
                return None

            capacity = sum(
                min(count, daily_limit)
                for count in availability[day].values()
            )

            if required > capacity:
                return f"{day}: required {required}, available capacity {capacity}"

    return None