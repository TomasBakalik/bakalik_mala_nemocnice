from pathlib import Path
from src.configuration import load_config


def main():
    path = Path(__file__).resolve().parent / "config" / "hospital.json"

    doctors, shifts, rules = load_config(path)

    print("Doctors:")

    for doctor in doctors:
        print(doctor.name)

    print("\nShifts:")

    for shift in shifts:
        print(shift.day, shift.shift_type, shift.required_doctors)


if __name__ == "__main__":
    main()