import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4


def create_result_file():
    directory = Path(__file__).resolve().parent.parent / "results"
    directory.mkdir(exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = directory / f"{timestamp}_{uuid4().hex[:8]}.jsonl"

    path.touch(exist_ok=False)

    return path


def save_schedule(path, number, shifts, schedule):
    result = {
        "number": number,
        "shifts": []
    }

    for shift, team in zip(shifts, schedule):
        result["shifts"].append({
            "date": shift.day.isoformat(),
            "type": shift.shift_type,
            "doctors": [
                {"id": doctor.id, "name": doctor.name}
                for doctor in team
            ]
        })

    with open(path, "a", encoding="utf-8") as file:
        file.write(json.dumps(result) + "\n")


def show_schedule(path, number):
    if path is None:
        print("No results available")
        return

    with open(path, encoding="utf-8") as file:
        for line in file:
            try:
                result = json.loads(line)
            except json.JSONDecodeError:
                break

            if result["number"] == number:
                print(f"\nSchedule {number}:")

                for shift in result["shifts"]:
                    names = ", ".join(
                        doctor["name"] for doctor in shift["doctors"]
                    )

                    print(f"{shift['date']} {shift['type']}: {names}")

                return

    print("Schedule not saved or not found yet")