import json
from datetime import date, timedelta
from src.models import Doctor, Shift
from src.validation import validate_config


def load_config(path):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)

    validate_config(data)

    doctors = []

    for item in data["doctors"]:
        doctors.append(
            Doctor(
                item["id"],
                item["name"],
                set(item.get("qualifications", [])),
                item.get("preferred_shift")
            )
        )

    shifts = []
    start_date = date.fromisoformat(data["start_date"])

    for i in range(data["days"]):
        day = start_date + timedelta(days=i)

        for shift_type in ["day", "night"]:
            settings = data["staffing"][shift_type].copy()

            if day.weekday() >= 5:
                settings.update(
                    data.get("weekend_staffing", {}).get(shift_type, {})
                )

            shifts.append(
                Shift(
                    day,
                    shift_type,
                    settings["required_doctors"],
                    settings.get("required_qualifications", {})
                )
            )

    return doctors, shifts, data.get("rules", [])