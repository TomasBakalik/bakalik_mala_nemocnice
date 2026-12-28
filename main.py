from datetime import date
from src.models import Doctor, Shift


def main():
    adam = Doctor("adam", "Adam", {"surgery"})
    barbora = Doctor("barbora", "Barbora")

    shift = Shift(date(2027, 1, 4), "day", 2, {"surgery": 1})

    print(adam)
    print(barbora)
    print(shift)


if __name__ == "__main__":
    main()