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


def calculate_workload(doctors, shifts, schedule):
    workload = {}

    for doctor in doctors:
        workload[doctor.id] = {
            "id": doctor.id,
            "name": doctor.name,
            "day": 0,
            "night": 0,
            "preferred_shift": doctor.preferred_shift
        }

    for shift, team in zip(shifts, schedule):
        for doctor in team:
            workload[doctor.id][shift.shift_type] += 1

    for item in workload.values():
        item["total"] = item["day"] + item["night"]
        item["hours"] = item["total"] * 12

        preferred = item["preferred_shift"]
        item["preferred_matches"] = item[preferred] if preferred else 0

    return list(workload.values())


def save_schedule(path, number, doctors, shifts, schedule):
    result = {
        "number": number,
        "shifts": [],
        "workload": calculate_workload(doctors, shifts, schedule)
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

                workload = result.get("workload", [])

                if workload:
                    print("\nDoctor workload:")

                    for item in workload:
                        print(
                            f"{item['name']}: day={item['day']}, "
                            f"night={item['night']}, total={item['total']}, "
                            f"hours={item['hours']}"
                        )

                        if item.get("preferred_shift"):
                            print(
                                f"  Preference: {item['preferred_shift']}, "
                                f"matched={item['preferred_matches']}/{item['total']}"
                            )

                    totals = [item["total"] for item in workload]

                    print(f"Workload difference: {max(totals) - min(totals)} shifts")

                return

    print("Schedule not saved or not found yet")