import csv
from datetime import datetime
from pathlib import Path
from threading import Lock


class StateManager:
    def __init__(self, log_dir="logs"):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        self.state = {}  # name -> "IN" | "OUT"
        self.lock = Lock()

        self.entry_log_path = self.log_dir / "entry_log.csv"
        self.exit_log_path = self.log_dir / "exit_log.csv"

        self._init_logs()
        self.rebuild_state_from_logs()   # 🔥 fixed logic

    def _init_logs(self):
        for path in [self.entry_log_path, self.exit_log_path]:
            if not path.exists():
                with open(path, "w", newline="") as f:
                    writer = csv.writer(f)
                    writer.writerow(["Name", "Status", "Timestamp", "Camera"])

    def get_state(self, name):
        return self.state.get(name, "OUT")

    # ✅ ENTRY (only if OUT)
    def process_entry(self, name):
        with self.lock:
            current = self.get_state(name)

            if current == "IN":
                print(f"[BLOCKED ENTRY] {name} already inside")
                return False, current

            self.state[name] = "IN"
            self._log_event(name, "IN", "Entry Camera", self.entry_log_path)
            print(f"[ENTRY] {name}")
            return True, "IN"

    # ✅ EXIT (only if IN)
    def process_exit(self, name):
        with self.lock:
            current = self.get_state(name)

            if current == "OUT":
                print(f"[BLOCKED EXIT] {name} already outside")
                return False, current

            self.state[name] = "OUT"
            self._log_event(name, "OUT", "Exit Camera", self.exit_log_path)
            print(f"[EXIT] {name}")
            return True, "OUT"

    def _log_event(self, name, status, camera, log_path):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with open(log_path, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([name, status, timestamp, camera])
        print(f"[LOGGED] {name} → {status}")

    # 🔥 FIXED: CORRECT STATE REBUILD
    def rebuild_state_from_logs(self):
        """
        Rebuild state using latest timestamp per person.
        This prevents incorrect counting.
        """
        self.state = {}
        latest = {}  # name -> (timestamp, state)

        # Entry logs
        if self.entry_log_path.exists():
            with open(self.entry_log_path, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row["Name"]
                    ts = row["Timestamp"]
                    latest[name] = (ts, "IN")

        # Exit logs (overwrite only if newer)
        if self.exit_log_path.exists():
            with open(self.exit_log_path, "r") as f:
                reader = csv.DictReader(f)
                for row in reader:
                    name = row["Name"]
                    ts = row["Timestamp"]

                    if name not in latest or ts > latest[name][0]:
                        latest[name] = (ts, "OUT")

        # Final state
        for name, (_, state) in latest.items():
            self.state[name] = state

    def get_currently_inside(self):
        return [name for name, state in self.state.items() if state == "IN"]

    def get_summary(self):
        inside = self.get_currently_inside()
        entry_logs = self.get_entry_logs(1000)
        exit_logs = self.get_exit_logs(1000)

        return {
            "total_inside": len(inside),
            "people_inside": inside,
            "total_entries_today": self._count_today(entry_logs),
            "total_exits_today": self._count_today(exit_logs),
        }

    def get_entry_logs(self, limit=100):
        return self._read_log(self.entry_log_path, limit)

    def get_exit_logs(self, limit=100):
        return self._read_log(self.exit_log_path, limit)

    def _read_log(self, path, limit):
        if not path.exists():
            return []
        rows = []
        with open(path, "r", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows.append(row)
        return list(reversed(rows[-limit:]))

    def _count_today(self, logs):
        today = datetime.now().strftime("%Y-%m-%d")
        return sum(1 for log in logs if log.get("Timestamp", "").startswith(today))