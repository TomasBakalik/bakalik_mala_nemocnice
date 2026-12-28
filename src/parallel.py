from itertools import combinations
from multiprocessing import Process, Value, Event
from time import monotonic
from src.generator import generate_schedules
from src.rules import is_valid_assignment


def split_tasks(doctors, shifts, rules, target, deadline=None):
    tasks = [()]

    while tasks and len(tasks) < target and len(tasks[0]) < len(shifts):
        next_tasks = []

        for schedule in tasks:
            shift = shifts[len(schedule)]

            for team in combinations(doctors, shift.required_doctors):
                if deadline is not None and monotonic() >= deadline:
                    return None

                if is_valid_assignment(shift, team, shifts, schedule, rules):
                    next_tasks.append(schedule + (team,))

        tasks = next_tasks

    return tasks


def worker(doctors, shifts, rules, tasks, counter, total, pause_event,
           stop_event, timeout_event, limit, deadline):

    def check_timeout():
        if deadline is not None and monotonic() >= deadline:
            timeout_event.set()
            stop_event.set()
            pause_event.set()
            return True

        return False

    def should_continue():
        while not stop_event.is_set():
            if check_timeout():
                return False

            if pause_event.is_set():
                return True

            pause_event.wait(0.05)

        return False

    for task in tasks:
        for schedule in generate_schedules(
            doctors, shifts, rules, task, should_continue
        ):
            with total.get_lock():
                if stop_event.is_set() or check_timeout():
                    return

                if limit is not None and total.value >= limit:
                    return

                counter.value += 1
                total.value += 1

                if limit is not None and total.value >= limit:
                    stop_event.set()
                    pause_event.set()
                    return


class ParallelPlanner:

    def __init__(self, doctors, shifts, rules, worker_count,
                 mode="all", limit=None, timeout=None):

        if worker_count < 1:
            raise ValueError("Worker count must be positive")

        if mode not in ["all", "limit", "timeout"]:
            raise ValueError("Invalid mode")

        if mode == "limit" and (limit is None or limit < 1):
            raise ValueError("Limit must be positive")

        if mode == "timeout" and (timeout is None or timeout <= 0):
            raise ValueError("Timeout must be positive")

        self.doctors = doctors
        self.shifts = shifts
        self.rules = rules
        self.worker_count = worker_count
        self.mode = mode
        self.limit = limit if mode == "limit" else None
        self.timeout = timeout if mode == "timeout" else None

        self.workers = []
        self.counters = []
        self.total = Value("Q", 0)
        self.pause_event = Event()
        self.stop_event = Event()
        self.timeout_event = Event()
        self.started = False

    def is_running(self):
        return any(process.is_alive() for process in self.workers)

    def start(self):
        if self.is_running():
            print("Calculation is already running")
            return

        self.stop()

        self.workers = []
        self.counters = []
        self.total = Value("Q", 0)
        self.pause_event = Event()
        self.stop_event = Event()
        self.timeout_event = Event()
        self.pause_event.set()
        self.started = True

        deadline = None

        if self.timeout is not None:
            deadline = monotonic() + self.timeout

        tasks = split_tasks(
            self.doctors, self.shifts, self.rules,
            self.worker_count, deadline
        )

        if tasks is None:
            self.timeout_event.set()
            self.stop_event.set()
            print("Timeout reached")
            return

        count = min(self.worker_count, len(tasks))

        for i in range(count):
            counter = Value("Q", 0)

            process = Process(
                target=worker,
                args=(
                    self.doctors,
                    self.shifts,
                    self.rules,
                    tasks[i::count],
                    counter,
                    self.total,
                    self.pause_event,
                    self.stop_event,
                    self.timeout_event,
                    self.limit,
                    deadline
                ),
                name=f"worker_{i + 1}"
            )

            process.start()

            self.workers.append(process)
            self.counters.append(counter)

        print(f"Started {count} processes")

    def pause(self):
        if self.is_running():
            self.pause_event.clear()
            print("Pause requested")
        else:
            print("No active calculation")

    def resume(self):
        if self.is_running():
            self.pause_event.set()
            print("Calculation resumed")
        else:
            print("No active calculation")

    def stop(self):
        self.stop_event.set()
        self.pause_event.set()

        for process in self.workers:
            process.join(timeout=0.5)

            if process.is_alive():
                process.terminate()

            process.join()

    def restart(self):
        self.stop()
        self.start()

    def status(self):
        if not self.started:
            print("Calculation not started")
            return

        with self.total.get_lock():
            counts = [counter.value for counter in self.counters]
            total = self.total.value

        print(f"Mode: {self.mode.upper()}")

        for process, count in zip(self.workers, counts):
            if process.is_alive():
                if self.stop_event.is_set():
                    state = "Stopping"
                elif self.pause_event.is_set():
                    state = "Running"
                else:
                    state = "Pause requested"
            elif process.exitcode == 0:
                state = "Finished"
            else:
                state = "Failed"

            print(
                f"{process.name}: PID={process.pid}, "
                f"state={state}, schedules={count}"
            )

        print(f"Found schedules: {total}")

        if self.timeout_event.is_set():
            print("Timeout reached")
        elif self.limit is not None and total >= self.limit:
            print("Limit reached")
        elif any(process.exitcode not in [None, 0] for process in self.workers):
            print("Calculation failed")
        elif not self.is_running():
            print("Calculation completed")