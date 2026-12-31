import json


def read_schedules(path, numbers):
    results = {}
    wanted = set(numbers)

    if path is None:
        return results

    with open(path, encoding="utf-8") as file:
        for line in file:
            try:
                result = json.loads(line)
            except json.JSONDecodeError:
                break

            number = result["number"]

            if number in wanted:
                results[number] = result

            if len(results) == len(wanted):
                break

    return results


def workload_gap(workload):
    totals = [item["total"] for item in workload]

    return max(totals, default=0) - min(totals, default=0)


def compare_schedules(first, second):
    first_shifts = first["shifts"]
    second_shifts = second["shifts"]

    if len(first_shifts) != len(second_shifts):
        raise ValueError("Rozpisy nemají stejný počet směn.")

    changed_shifts = []

    for before, after in zip(first_shifts, second_shifts):
        if (
            before["date"] != after["date"]
            or before["type"] != after["type"]
        ):
            raise ValueError("Rozpisy neobsahují shodné směny.")

        before_doctors = {
            doctor["id"]: doctor["name"]
            for doctor in before["doctors"]
        }

        after_doctors = {
            doctor["id"]: doctor["name"]
            for doctor in after["doctors"]
        }

        if before_doctors.keys() != after_doctors.keys():
            changed_shifts.append({
                "date": before["date"],
                "type": before["type"],
                "removed": [
                    name for doctor_id, name in before_doctors.items()
                    if doctor_id not in after_doctors
                ],
                "added": [
                    name for doctor_id, name in after_doctors.items()
                    if doctor_id not in before_doctors
                ]
            })

    first_workload = {
        item["id"]: item for item in first["workload"]
    }

    second_workload = {
        item["id"]: item for item in second["workload"]
    }

    if first_workload.keys() != second_workload.keys():
        raise ValueError("Rozpisy neobsahují stejné lékaře.")

    workload_changes = []

    for doctor_id, before in first_workload.items():
        after = second_workload[doctor_id]

        workload_changes.append({
            "id": doctor_id,
            "name": before["name"],
            "first_total": before["total"],
            "second_total": after["total"],
            "hours_difference": after["hours"] - before["hours"]
        })

    return {
        "total_shifts": len(first_shifts),
        "changed_shifts": changed_shifts,
        "workload_changes": workload_changes,
        "first_gap": workload_gap(first["workload"]),
        "second_gap": workload_gap(second["workload"]),
        "first_preferences": sum(
            item["preferred_matches"] for item in first["workload"]
        ),
        "second_preferences": sum(
            item["preferred_matches"] for item in second["workload"]
        ),
        "has_preferences": any(
            item["preferred_shift"] for item in first["workload"]
        )
    }


def show_comparison(path, first_number, second_number):
    if path is None:
        print("Zatím nejsou dostupné žádné výsledky.")
        return

    if first_number == second_number:
        print("Vyberte dva různé rozpisy.")
        return

    schedules = read_schedules(path, [first_number, second_number])

    for number in [first_number, second_number]:
        if number not in schedules:
            print(f"Rozpis č. {number} není uložen nebo dosud nebyl nalezen.")
            return

    comparison = compare_schedules(
        schedules[first_number],
        schedules[second_number]
    )

    print("\n=== POROVNÁNÍ ROZPISŮ ===")
    print(f"Rozpis č. {first_number} a rozpis č. {second_number}")

    print(
        f"Změněné směny: "
        f"{len(comparison['changed_shifts'])}/{comparison['total_shifts']}"
    )

    print("\n=== ZMĚNY OBSAZENÍ ===")

    if not comparison["changed_shifts"]:
        print("Obsazení všech směn je shodné.")

    for shift in comparison["changed_shifts"]:
        shift_name = "Denní" if shift["type"] == "day" else "Noční"

        print(f"\n{shift['date']} | {shift_name}")
        print(f"  Odebráni: {', '.join(shift['removed']) or 'nikdo'}")
        print(f"  Přidáni: {', '.join(shift['added']) or 'nikdo'}")

    print("\n=== ZMĚNY VYTÍŽENOSTI ===")

    print(
        f"{'Lékař':<20} | "
        f"{'Rozpis ' + str(first_number):>10} | "
        f"{'Rozpis ' + str(second_number):>10} | "
        f"{'Rozdíl hodin':>12}"
    )

    print("-" * 62)

    for item in comparison["workload_changes"]:
        print(
            f"{item['name']:<20} | "
            f"{item['first_total']:>10} | "
            f"{item['second_total']:>10} | "
            f"{item['hours_difference']:>+12}"
        )

    print("\n=== ROVNOMĚRNOST VYTÍŽENÍ ===")
    print(f"Rozpis č. {first_number}: rozdíl {comparison['first_gap']} směn")
    print(f"Rozpis č. {second_number}: rozdíl {comparison['second_gap']} směn")

    print("\n=== SPLNĚNÍ PREFERENCÍ ===")

    if comparison["has_preferences"]:
        print(
            f"Rozpis č. {first_number}: "
            f"{comparison['first_preferences']} odpovídajících směn"
        )

        print(
            f"Rozpis č. {second_number}: "
            f"{comparison['second_preferences']} odpovídajících směn"
        )
    else:
        print("Žádné preference nebyly nastaveny.")