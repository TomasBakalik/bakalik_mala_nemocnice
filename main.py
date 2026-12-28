from pathlib import Path
from src.configuration import load_config
from src.parallel import ParallelPlanner
from src.results import show_schedule


def main():
    directory = Path(__file__).resolve().parent / "config"

    filename = input("Configuration file [hospital.json]: ").strip()

    if not filename:
        filename = "hospital.json"

    doctors, shifts, rules = load_config(directory / filename)

    worker_count = int(input("Number of processes: "))

    print("\n1. ALL")
    print("2. LIMIT")
    print("3. TIMEOUT")

    mode_choice = input("Select calculation mode: ")

    mode = "all"
    limit = None
    timeout = None

    if mode_choice == "2":
        mode = "limit"
        limit = int(input("Maximum schedules: "))
    elif mode_choice == "3":
        mode = "timeout"
        timeout = float(input("Timeout in seconds: "))
    elif mode_choice != "1":
        print("Invalid mode")
        return

    default_save_limit = limit if mode == "limit" else 20

    saved_input = input(
        f"Maximum saved schedules [{default_save_limit}, 0=all]: "
    )

    save_limit = int(saved_input) if saved_input else default_save_limit

    planner = ParallelPlanner(
        doctors, shifts, rules, worker_count, mode, limit, timeout, save_limit
    )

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

            choice = input("Select option: ")

            if choice == "1":
                planner.start()
            elif choice == "2":
                planner.status()
            elif choice == "3":
                planner.pause()
            elif choice == "4":
                planner.resume()
            elif choice == "5":
                planner.restart()
            elif choice == "6":
                break
            elif choice == "7":
                number = int(input("Schedule number: "))
                show_schedule(planner.result_path, number)
            else:
                print("Invalid option")

    finally:
        planner.stop()


if __name__ == "__main__":
    main()