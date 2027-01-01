from multiprocessing import freeze_support


if __name__ == "__main__":
    freeze_support()

    from main import main

    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nAplikace byla ukončena.")