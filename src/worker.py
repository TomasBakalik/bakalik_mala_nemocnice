from time import monotonic
from src.generator import generate_schedules
from src.results import save_schedule
from src.diagnostics import log_event


def worker(doctors, shifts, rules, tasks, counter, total, pause_event,
           stop_event, timeout_event, limit, deadline, result_path, save_limit,
           checks, paused_event, log_path):

    checked = 0
    last_report = monotonic()

    def report(message):
        checks.value = checked
        log_event(
            log_path,
            f"{message} schedules={counter.value} checks={checked}"
        )

    def check_timeout():
        if deadline is not None and monotonic() >= deadline:
            timeout_event.set()
            stop_event.set()
            pause_event.set()
            return True

        return False

    def should_continue():
        nonlocal checked, last_report

        checked += 1

        while not stop_event.is_set():
            if check_timeout():
                return False

            if pause_event.is_set():
                if paused_event.is_set():
                    paused_event.clear()
                    report("RESUMED")

                if monotonic() - last_report >= 2:
                    report("PROGRESS")
                    last_report = monotonic()

                return True

            if not paused_event.is_set():
                paused_event.set()
                report("PAUSED")

            pause_event.wait(0.05)

        return False

    report(f"START tasks={len(tasks)}")

    try:
        for task in tasks:
            for schedule in generate_schedules(
                doctors, shifts, rules, task, should_continue
            ):
                with total.get_lock():
                    if stop_event.is_set() or check_timeout():
                        return

                    if limit is not None and total.value >= limit:
                        return

                    number = total.value + 1

                    if save_limit == 0 or number <= save_limit:
                        save_schedule(
                            result_path, number, doctors, shifts, schedule
                        )

                    counter.value += 1
                    total.value = number

                    if limit is not None and total.value >= limit:
                        stop_event.set()
                        pause_event.set()
                        return

    except Exception as error:
        report(f"ERROR {type(error).__name__}: {error}")
        stop_event.set()
        pause_event.set()
        raise

    finally:
        paused_event.clear()
        report("END")