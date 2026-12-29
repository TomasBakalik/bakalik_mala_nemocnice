from itertools import combinations
from multiprocessing import Process, Value, Event
from threading import Thread, Lock
from time import monotonic
from src.rules import is_valid_assignment
from src.results import create_result_file
from src.worker import worker
from src.diagnostics import create_log_directory, log_event
from src.precheck import find_impossible_requirement


def split_tasks(doctors, shifts, rules, target, should_continue=None):
    tasks = [()]

    while tasks and len(tasks) < target and len(tasks[0]) < len(shifts):
        next_tasks = []

        for schedule in tasks:
            shift = shifts[len(schedule)]

            for team in combinations(doctors, shift.required_doctors):
                if should_continue is not None and not should_continue():
                    return None

                if is_valid_assignment(shift, team, shifts, schedule, rules):
                    next_tasks.append(schedule + (team,))

        tasks = next_tasks

    return tasks


class ParallelPlanner:

    def __init__(self, doctors, shifts, rules, worker_count,
                 mode="all", limit=None, timeout=None, save_limit=20):

        if worker_count < 1:
            raise ValueError("Worker count must be positive")

        if mode not in ["all", "limit", "timeout"]:
            raise ValueError("Invalid mode")

        if mode == "limit" and (limit is None or limit < 1):
            raise ValueError("Limit must be positive")

        if mode == "timeout" and (timeout is None or timeout <= 0):
            raise ValueError("Timeout must be positive")

        if save_limit < 0:
            raise ValueError("Save limit cannot be negative")

        self.doctors = doctors
        self.shifts = shifts
        self.rules = rules
        self.worker_count = worker_count
        self.mode = mode
        self.limit = limit if mode == "limit" else None
        self.timeout = timeout if mode == "timeout" else None
        self.save_limit = save_limit

        self.result_path = None
        self.log_directory = None
        self.impossible_reason = None
        self.preparation_error = None
        self.preparation_thread = None
        self.state_lock = Lock()

        self.workers = []
        self.counters = []
        self.checks = []
        self.paused_events = []

        self.total = Value("Q", 0)
        self.pause_event = Event()
        self.stop_event = Event()
        self.timeout_event = Event()
        self.started = False

    def log(self, message):
        if self.log_directory is not None:
            log_event(self.log_directory / "main.log", message)

    def is_preparing(self):
        return (
            self.preparation_thread is not None
            and self.preparation_thread.is_alive()
        )

    def is_running(self):
        if self.is_preparing():
            return True

        with self.state_lock:
            return any(process.is_alive() for process in self.workers)

    def can_prepare(self, deadline):
        while not self.stop_event.is_set():
            if deadline is not None and monotonic() >= deadline:
                self.timeout_event.set()
                self.stop_event.set()
                self.pause_event.set()
                return False

            if self.pause_event.is_set():
                return True

            self.pause_event.wait(0.05)

        return False

    def prepare(self, deadline):
        def should_continue():
            return self.can_prepare(deadline)

        try:
            self.impossible_reason = find_impossible_requirement(
                self.doctors, self.shifts, self.rules, should_continue
            )

            if not should_continue():
                return

            if self.impossible_reason is not None:
                self.log(f"NO SOLUTION: {self.impossible_reason}")
                return

            tasks = split_tasks(
                self.doctors,
                self.shifts,
                self.rules,
                self.worker_count,
                should_continue
            )

            if tasks is None:
                return

            count = min(self.worker_count, len(tasks))

            for i in range(count):
                if not should_continue():
                    return

                counter = Value("Q", 0)
                checks = Value("Q", 0)
                paused_event = Event()
                name = f"worker_{i + 1}"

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
                        deadline,
                        self.result_path,
                        self.save_limit,
                        checks,
                        paused_event,
                        self.log_directory / f"{name}.log"
                    ),
                    name=name
                )

                process.start()

                with self.state_lock:
                    self.workers.append(process)
                    self.counters.append(counter)
                    self.checks.append(checks)
                    self.paused_events.append(paused_event)

                self.log(f"PROCESS START name={name} pid={process.pid}")

            self.log("PREPARATION completed")

        except Exception as error:
            self.preparation_error = str(error)
            self.stop_event.set()
            self.pause_event.set()
            self.log(f"PREPARATION ERROR: {error}")

    def start(self, background=False):
        if self.is_running():
            print("Calculation is already running")
            return

        self.stop()

        self.workers = []
        self.counters = []
        self.checks = []
        self.paused_events = []
        self.impossible_reason = None
        self.preparation_error = None
        self.preparation_thread = None

        self.total = Value("Q", 0)
        self.pause_event = Event()
        self.stop_event = Event()
        self.timeout_event = Event()
        self.pause_event.set()
        self.started = True

        deadline = None

        if self.timeout is not None:
            deadline = monotonic() + self.timeout

        self.result_path = create_result_file()
        self.log_directory = create_log_directory(self.result_path)

        self.log(
            f"START mode={self.mode} doctors={len(self.doctors)} "
            f"shifts={len(self.shifts)} workers={self.worker_count} "
            f"limit={self.limit} timeout={self.timeout}"
        )

        if background:
            self.preparation_thread = Thread(
                target=self.prepare,
                args=(deadline,),
                name="preparation"
            )

            self.preparation_thread.start()

        else:
            self.prepare(deadline)

        print("Calculation started")

    def pause(self):
        if self.is_running():
            self.pause_event.clear()
            self.log("PAUSE requested")
            print("Pause requested")
        else:
            print("No active calculation")

    def resume(self):
        if self.is_running():
            self.pause_event.set()
            self.log("RESUME requested")
            print("Calculation resumed")
        else:
            print("No active calculation")

    def stop(self):
        self.stop_event.set()
        self.pause_event.set()

        try:
            self.log("STOP requested")

        finally:
            if self.preparation_thread is not None:
                self.preparation_thread.join()

            for process in self.workers:
                process.join(timeout=0.5)

                if process.is_alive():
                    process.terminate()

                process.join()

        self.log("STOP completed")

    def restart(self, background=False):
        self.log("RESTART requested")
        self.stop()
        self.start(background)

    def status(self):
        if not self.started:
            print("Calculation not started")
            return

        with self.state_lock:
            workers = list(zip(
                self.workers,
                self.counters,
                self.checks,
                self.paused_events
            ))

        lock = self.total.get_lock()

        if not lock.acquire(timeout=0.2):
            print("Status temporarily unavailable")
            return

        try:
            counts = [counter.value for _, counter, _, _ in workers]
            total = self.total.value
        finally:
            lock.release()

        print(f"Mode: {self.mode.upper()}")

        if self.is_preparing():
            if self.pause_event.is_set():
                print("Preparing tasks")
            else:
                print("Preparation pause requested")

        for (process, _, checks, paused), count in zip(workers, counts):
            if process.is_alive():
                if self.stop_event.is_set():
                    state = "Stopping"
                elif paused.is_set():
                    state = "Paused"
                elif not self.pause_event.is_set():
                    state = "Pause requested"
                else:
                    state = "Running"
            elif process.exitcode == 0:
                state = "Finished"
            else:
                state = "Failed"

            print(
                f"{process.name}: PID={process.pid}, "
                f"state={state}, schedules={count}, checks={checks.value}"
            )

        saved = total if self.save_limit == 0 else min(total, self.save_limit)

        print(f"Found schedules: {total}")
        print(f"Saved schedules: {saved}")
        print(f"Results file: {self.result_path}")
        print(f"Logs: {self.log_directory}")

        self.log(f"STATUS schedules={total} saved={saved}")

        if self.preparation_error is not None:
            print(f"Preparation failed: {self.preparation_error}")
        elif self.timeout_event.is_set():
            print("Timeout reached")
        elif self.impossible_reason is not None:
            print(f"No possible schedule: {self.impossible_reason}")
        elif any(process.exitcode not in [None, 0] for process, _, _, _ in workers):
            print("Calculation failed")
        elif self.limit is not None and total >= self.limit:
            print("Limit reached")
        elif not self.is_running():
            print("Calculation completed")