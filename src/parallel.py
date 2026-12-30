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
            raise ValueError("Počet procesů musí být kladný.")

        if mode not in ["all", "limit", "timeout"]:
            raise ValueError("Neplatný režim výpočtu.")

        if mode == "limit" and (limit is None or limit < 1):
            raise ValueError("Limit řešení musí být kladný.")

        if mode == "timeout" and (timeout is None or timeout <= 0):
            raise ValueError("Časový limit musí být kladný.")

        if save_limit < 0:
            raise ValueError("Limit ukládání nesmí být záporný.")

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
            print("Výpočet již probíhá.")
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

        print("Výpočet byl spuštěn.")

    def pause(self):
        if self.is_running():
            self.pause_event.clear()
            self.log("PAUSE requested")
            print("Bylo vyžádáno pozastavení výpočtu.")
        else:
            print("Žádný výpočet právě neprobíhá.")

    def resume(self):
        if self.is_running():
            self.pause_event.set()
            self.log("RESUME requested")
            print("Výpočet byl obnoven.")
        else:
            print("Žádný výpočet právě neprobíhá.")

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
            print("Výpočet zatím nebyl spuštěn.")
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
            print("Stav výpočtu je dočasně nedostupný.")
            return

        try:
            counts = [counter.value for _, counter, _, _ in workers]
            total = self.total.value
        finally:
            lock.release()

        mode_names = {
            "all": "Bez omezení",
            "limit": "Omezený počet řešení",
            "timeout": "Časový limit"
        }

        print("\n=== STAV VÝPOČTU ===")
        print(f"Režim: {mode_names[self.mode]}")

        if self.is_preparing():
            if self.pause_event.is_set():
                print("Probíhá příprava výpočetních úloh.")
            else:
                print("Bylo vyžádáno pozastavení přípravy.")

        print(f"Počet vytvořených výpočetních procesů: {len(workers)}")

        for (process, _, checks, paused), count in zip(workers, counts):
            if process.is_alive():
                if self.stop_event.is_set():
                    state = "Ukončuje se"
                elif paused.is_set():
                    state = "Pozastaven"
                elif not self.pause_event.is_set():
                    state = "Pozastavuje se"
                else:
                    state = "Pracuje"
            elif process.exitcode == 0:
                state = "Dokončen"
            else:
                state = "Chyba"

            print(f"\nProces {process.name} (PID: {process.pid})")
            print(f"  Stav: {state}")
            print(f"  Nalezené rozpisy: {count}")
            print(f"  Kontrolní kroky: {checks.value}")

        saved = total if self.save_limit == 0 else min(total, self.save_limit)

        print("\n=== SOUHRN VÝPOČTU ===")
        print(f"Nalezené rozpisy: {total}")
        print(f"Uložené rozpisy: {saved}")
        print(f"Soubor s výsledky: {self.result_path}")
        print(f"Složka se záznamy: {self.log_directory}")

        self.log(f"STATUS schedules={total} saved={saved}")

        if self.preparation_error is not None:
            print(f"\nChyba při přípravě výpočtu: {self.preparation_error}")
        elif self.timeout_event.is_set():
            print("\nBylo dosaženo časového limitu.")
        elif self.impossible_reason is not None:
            print(f"\nNelze sestavit přípustný rozpis: {self.impossible_reason}")
        elif any(process.exitcode not in [None, 0] for process, _, _, _ in workers):
            print("\nVýpočet skončil chybou.")
        elif self.limit is not None and total >= self.limit:
            print("\nBylo dosaženo požadovaného počtu rozpisů.")
        elif not self.is_running():
            print("\nVýpočet byl dokončen.")