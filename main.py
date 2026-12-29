from pathlib import Path
from math import isfinite
from src.configuration import load_config
from src.parallel import ParallelPlanner
from src.results import show_schedule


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

        print(f"Enter an integer greater than or equal to {minimum}")


def read_timeout():
    while True:
        try:
            value = float(input("Timeout in seconds: "))

            if isfinite(value) and value > 0:
                return value

        except ValueError:
            pass

        print("Enter a positive number")


def configure(directory):
    while True:
        filename = input(
            "Configuration file [hospital.json, q=cancel]: "
        ).strip()

        if filename.lower() == "q":
            return None

        if not filename:
            filename = "hospital.json"

        try:
            doctors, shifts, rules = load_config(directory / filename)
            break

        except (OSError, ValueError, OverflowError) as error:
            print(f"Configuration error: {error}")

    worker_count = read_integer("Number of processes: ")

    mode = "all"
    limit = None
    timeout = None

    while True:
        print("\n1. ALL")
        print("2. LIMIT")
        print("3. TIMEOUT")

        choice = input("Select calculation mode: ")

        if choice == "1":
            break
        elif choice == "2":
            mode = "limit"
            limit = read_integer("Maximum schedules: ")
            break
        elif choice == "3":
            mode = "timeout"
            timeout = read_timeout()
            break
        else:
            print("Invalid mode")

    default_save_limit = limit if mode == "limit" else 20

    save_limit = read_integer(
        f"Maximum saved schedules [{default_save_limit}, 0=all]: ",
        minimum=0,
        default=default_save_limit
    )

    planner = ParallelPlanner(
        doctors, shifts, rules, worker_count, mode, limit, timeout, save_limit
    )

    return planner, filename


def show_configuration(planner, filename):
    print(f"\nConfiguration: {filename}")
    print(f"Processes: {planner.worker_count}")
    print(f"Mode: {planner.mode.upper()}")
    print(f"Limit: {planner.limit}")
    print(f"Timeout: {planner.timeout}")
    print(f"Save limit: {planner.save_limit}")

    print("\nDoctors:")

    for doctor in planner.doctors:
        qualifications = ", ".join(sorted(doctor.qualifications))
        print(f"{doctor.id}: {doctor.name} [{qualifications}]")

    print("\nShifts:")

    for shift in planner.shifts:
        print(
            f"{shift.day} {shift.shift_type}: "
            f"{shift.required_doctors} doctors, "
            f"qualifications={shift.required_qualifications}"
        )

    print("\nRules:")

    for rule in planner.rules:
        print(rule)


def main():
    directory = Path(__file__).resolve().parent / "config"

    configuration = configure(directory)

    if configuration is None:
        return

    planner, filename = configuration

    try:
        while True:
            print("\n=== HOSPITAL PLANNER ===")
            print("1. Start")
            print("2. Status")
            print("3. Pause")
            print("4. Resume")
            print("5. Restart")
            print("6. Exit")
            print("7. Show schedule")
            print("8. Change configuration")
            print("9. Show configuration")

            choice = input("Select option: ")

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
                    number = read_integer("Schedule number: ")
                    show_schedule(planner.result_path, number)
                elif choice == "8":
                    new_configuration = configure(directory)

                    if new_configuration is not None:
                        planner.stop()
                        planner, filename = new_configuration
                        print("Configuration changed")
                elif choice == "9":
                    show_configuration(planner, filename)
                else:
                    print("Invalid option")

            except (OSError, ValueError, RuntimeError, OverflowError) as error:
                print(f"Error: {error}")

    finally:
        planner.stop()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nApplication closed")