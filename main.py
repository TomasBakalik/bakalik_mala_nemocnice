from pathlib import Path
from src.configuration import load_config
from src.generator import generate_schedules


def main():
    path = Path(__file__).resolve().parent / "config" / "hospital.json"
    doctors, shifts, rules = load_config(path)

    input("Press Enter to start calculation...")

    count = 0

    for schedule in generate_schedules(doctors, shifts, rules):
        count += 1

    print(f"Found schedules: {count}")


if __name__ == "__main__":
    main()