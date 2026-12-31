import json
from pathlib import Path
from math import isfinite
from src.configuration import load_config
from src.validation import validate_config
from src.parallel import ParallelPlanner
from src.results import show_schedule
from src.comparison import show_comparison


MODE_NAMES = {
    "all": "Bez omezení",
    "limit": "Omezený počet řešení",
    "timeout": "Časový limit"
}

SHIFT_NAMES = {
    "day": "denní",
    "night": "noční"
}

WEEKDAY_NAMES = [
    "pondělí", "úterý", "středa", "čtvrtek",
    "pátek", "sobota", "neděle"
]


def read_integer(prompt, minimum=1, default=None):
    while True:
        value = input(prompt).strip()

        try:
            if not value and default is not None:
                return default

            number = int(value)

            if number >= minimum:
                return number

        except ValueError:
            pass

        print(f"Zadejte celé číslo nejméně {minimum}.")


def read_timeout():
    while True:
        try:
            value = float(
                input("Časový limit v sekundách: ").replace(",", ".")
            )

            if isfinite(value) and value > 0:
                return value

        except ValueError:
            pass

        print("Zadejte kladné konečné číslo.")


def list_configurations(directory):
    files = sorted(
        (
            path for path in directory.iterdir()
            if path.is_file() and path.suffix.lower() == ".json"
        ),
        key=lambda path: path.name.lower()
    )

    print("\n=== DOSTUPNÉ KONFIGURACE ===")

    for number, path in enumerate(files, 1):
        print(f"\n{number}. {path.name}")

        try:
            with path.open(encoding="utf-8") as file:
                data = json.load(file)

            validate_config(data)

            print(f"   Počet dní: {data['days']}")
            print(f"   Počet lékařů: {len(data['doctors'])}")
            print(f"   Počet pravidel: {len(data.get('rules', []))}")

            description = data.get("description", "").strip()

            if description:
                print(f"   Popis: {description}")

        except (OSError, ValueError, OverflowError) as error:
            print(f"   Neplatná konfigurace: {error}")

    return files


def configure(directory):
    while True:
        try:
            files = list_configurations(directory)
        except OSError as error:
            print(f"Nelze načíst složku konfigurací: {error}")
            return None

        if not files:
            print("Nebyly nalezeny žádné konfigurace.")
            return None

        default = next(
            (path.name for path in files
             if path.name.lower() == "01_jednoduche_planovani.json"),
            None
        )

        print()

        selection = input(
            "Vyberte číslo nebo název souboru"
            + (f" [Enter = {default}, q = zrušit]: "
               if default else " [q = zrušit]: ")
        ).strip()

        if selection.lower() == "q":
            return None

        if not selection and default is not None:
            selection = default

        selected = next(
            (
                path for number, path in enumerate(files, 1)
                if selection == str(number)
                or selection.lower() == path.name.lower()
            ),
            None
        )

        if selected is None:
            print("Zvolená konfigurace neexistuje.")
            continue

        filename = selected.name

        try:
            doctors, shifts, rules = load_config(selected)
            break

        except (OSError, ValueError, OverflowError) as error:
            print(f"Chyba konfigurace: {error}")

    print(f"\nVybraná konfigurace: {filename}")

    worker_count = read_integer("Počet výpočetních procesů: ")

    mode = "all"
    limit = None
    timeout = None

    while True:
        print("\n=== REŽIM VÝPOČTU ===")
        print("1. Bez omezení – vyhledání všech přípustných rozpisů")
        print("2. Limit – vyhledání zadaného počtu rozpisů")
        print("3. Časový limit – vyhledávání po určenou dobu")

        choice = input("Vyberte režim: ").strip()

        if choice == "1":
            break
        elif choice == "2":
            mode = "limit"
            limit = read_integer("Počet požadovaných rozpisů: ")
            break
        elif choice == "3":
            mode = "timeout"
            timeout = read_timeout()
            break
        else:
            print("Neplatný režim.")

    default_save_limit = limit if mode == "limit" else 20

    print("\nUkládání rozpisů neomezuje počet vyhledaných řešení.")
    print("Hodnota 0 uloží všechny nalezené rozpisy.")

    save_limit = read_integer(
        f"Kolik rozpisů uložit [Enter = {default_save_limit}, "
        f"0 = všechny]: ",
        minimum=0,
        default=default_save_limit
    )

    planner = ParallelPlanner(
        doctors, shifts, rules, worker_count, mode, limit, timeout, save_limit
    )

    return planner, filename


def show_rule(rule):
    rule_names = {
        "max_shifts_per_day": "Maximální počet směn za den",
        "unavailable": "Nedostupnost lékaře",
        "forbidden_transition": "Zakázaný přechod mezi směnami",
        "forbidden_pair": "Zakázaná dvojice lékařů",
        "required_companion": "Povinný spolupracující lékař",
        "shift_count": "Omezení počtu směn",
        "max_consecutive_days": "Maximální počet pracovních dní za sebou"
    }

    field_names = {
        "doctors": "Lékaři",
        "doctor": "Lékař",
        "companions": "Spolupracující lékaři",
        "min": "Minimum",
        "max": "Maximum",
        "period": "Období",
        "dates": "Data",
        "except_dates": "Výjimky",
        "weekdays": "Dny v týdnu",
        "start_date": "Začátek období",
        "end_date": "Konec období",
        "shift_types": "Typy směn",
        "from": "Předchozí směna",
        "to": "Následující směna"
    }

    print(f"\n- {rule_names[rule['type']]}")

    for key, value in rule.items():
        if key == "type":
            continue

        if key in ["from", "to"]:
            value = SHIFT_NAMES[value]
        elif key == "shift_types":
            value = [SHIFT_NAMES[item] for item in value]
        elif key == "weekdays":
            value = [WEEKDAY_NAMES[item] for item in value]
        elif key == "period":
            value = "týden" if value == "week" else "celé období"

        if isinstance(value, list):
            value = ", ".join(str(item) for item in value)

        print(f"  {field_names.get(key, key)}: {value}")


def show_configuration(planner, filename):
    print("\n=== AKTUÁLNÍ KONFIGURACE ===")
    print(f"Soubor: {filename}")
    print(f"Počet procesů: {planner.worker_count}")
    print(f"Režim: {MODE_NAMES[planner.mode]}")
    print(
        f"Limit řešení: "
        f"{planner.limit if planner.limit is not None else 'bez omezení'}"
    )
    print(
        f"Časový limit (s): "
        f"{planner.timeout if planner.timeout is not None else 'bez omezení'}"
    )
    print(f"Limit ukládání: {planner.save_limit or 'všechny rozpisy'}")

    print(f"\n=== LÉKAŘI ({len(planner.doctors)}) ===")

    for doctor in planner.doctors:
        qualifications = ", ".join(sorted(doctor.qualifications))

        print(f"\n{doctor.name} (ID: {doctor.id})")
        print(f"  Kvalifikace: {qualifications or 'neuvedena'}")
        print(
            f"  Preferovaná směna: "
            f"{SHIFT_NAMES.get(doctor.preferred_shift, 'bez preference')}"
        )

    print(f"\n=== SMĚNY ({len(planner.shifts)}) ===")

    for shift in planner.shifts:
        qualifications = ", ".join(
            f"{name}: {count}"
            for name, count in shift.required_qualifications.items()
        )

        print(
            f"{shift.day} | {SHIFT_NAMES[shift.shift_type]} | "
            f"Počet lékařů: {shift.required_doctors} | "
            f"Kvalifikace: {qualifications or 'bez požadavků'}"
        )

    print(f"\n=== PRAVIDLA ({len(planner.rules)}) ===")

    for rule in planner.rules:
        show_rule(rule)


def main():
    directory = Path(__file__).resolve().parent / "config"

    configuration = configure(directory)

    if configuration is None:
        return

    planner, filename = configuration

    try:
        while True:
            print("\n=== PLÁNOVAČ NEMOCNIČNÍCH SLUŽEB ===")
            print(f"Aktuální konfigurace: {filename}")
            print()
            print("1. Spustit výpočet")
            print("2. Zobrazit stav výpočtu")
            print("3. Pozastavit výpočet")
            print("4. Obnovit výpočet")
            print("5. Restartovat výpočet")
            print("6. Ukončit aplikaci")
            print("7. Zobrazit nalezený rozpis")
            print("8. Změnit konfiguraci")
            print("9. Zobrazit aktuální konfiguraci")
            print("10. Porovnat dva rozpisy")

            choice = input("\nVyberte možnost: ").strip()

            try:
                if choice == "1":
                    planner.start(background=True)
                elif choice == "2":
                    planner.status()
                elif choice == "3":
                    planner.pause()
                elif choice == "4":
                    planner.resume()
                elif choice == "5":
                    planner.restart(background=True)
                elif choice == "6":
                    break
                elif choice == "7":
                    number = read_integer("Číslo rozpisu: ")
                    show_schedule(planner.result_path, number)
                elif choice == "8":
                    new_configuration = configure(directory)

                    if new_configuration is not None:
                        planner.stop()
                        planner, filename = new_configuration
                        print("Konfigurace byla změněna.")
                elif choice == "9":
                    show_configuration(planner, filename)
                elif choice == "10":
                    if planner.result_path is None:
                        print("Zatím nejsou dostupné žádné výsledky.")
                    else:
                        first = read_integer("Číslo prvního rozpisu: ")
                        second = read_integer("Číslo druhého rozpisu: ")

                        show_comparison(
                            planner.result_path,
                            first,
                            second
                        )
                else:
                    print("Neplatná možnost.")

            except (OSError, ValueError, RuntimeError, OverflowError) as error:
                print(f"Chyba: {error}")

    finally:
        planner.stop()

    print("Aplikace byla ukončena.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nAplikace byla ukončena.")