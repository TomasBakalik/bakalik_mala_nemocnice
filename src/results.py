import json
from pathlib import Path
from datetime import datetime
from uuid import uuid4


SHIFT_NAMES = {
    "day": "Denní",
    "night": "Noční"
}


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
        print("Zatím nejsou dostupné žádné výsledky.")
        return

    with open(path, encoding="utf-8") as file:
        for line in file:
            try:
                result = json.loads(line)
            except json.JSONDecodeError:
                break

            if result["number"] == number:
                print(f"\n=== ROZPIS Č. {number} ===")

                print(f"{'Datum':<12} | {'Směna':<8} | Lékaři")
                print("-" * 50)

                for shift in result["shifts"]:
                    names = ", ".join(
                        doctor["name"] for doctor in shift["doctors"]
                    )

                    shift_name = SHIFT_NAMES[shift["type"]]

                    print(
                        f"{shift['date']:<12} | "
                        f"{shift_name:<8} | "
                        f"{names or 'Bez obsazení'}"
                    )

                workload = result.get("workload", [])

                if workload:
                    print("\n=== VYTÍŽENOST LÉKAŘŮ ===")

                    print(
                        f"{'Lékař':<20} | {'Denní':>6} | "
                        f"{'Noční':>6} | {'Celkem':>6} | {'Hodiny':>6}"
                    )

                    print("-" * 60)

                    for item in workload:
                        print(
                            f"{item['name']:<20} | "
                            f"{item['day']:>6} | "
                            f"{item['night']:>6} | "
                            f"{item['total']:>6} | "
                            f"{item['hours']:>6}"
                        )

                    preferences = [
                        item for item in workload
                        if item.get("preferred_shift")
                    ]

                    if preferences:
                        print("\n=== PREFERENCE LÉKAŘŮ ===")

                        for item in preferences:
                            preferred = SHIFT_NAMES[item["preferred_shift"]]

                            print(f"\n{item['name']}")
                            print(f"  Preferovaná směna: {preferred}")

                            if item["total"] == 0:
                                print("  Lékař nemá přidělenou žádnou směnu.")
                            else:
                                print(
                                    f"  Směny odpovídající preferenci: "
                                    f"{item['preferred_matches']}/{item['total']}"
                                )

                    totals = [item["total"] for item in workload]

                    print(
                        f"\nRozdíl mezi nejvíce a nejméně "
                        f"vytíženým lékařem: {max(totals) - min(totals)} směn"
                    )

                return

    print("Rozpis nebyl uložen nebo dosud nebyl nalezen.")