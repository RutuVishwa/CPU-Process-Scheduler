import json
import os
import re
import shutil
import subprocess
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
SOURCE_FILES = [
    "src/main.cpp",
    "src/scheduler_common.cpp",
    "src/priority.cpp",
    "src/fcfs.cpp",
    "src/sjf.cpp",
    "src/round_robin.cpp",
]
POLICIES = {
    "priority": 1,
    "fcfs": 2,
    "sjf": 3,
    "round_robin": 4,
}
MAX_PROCESSES = 20
MAX_ARRIVAL = 100_000
MAX_BURST = 1_000
MAX_TOTAL_BURST = 1_000
MAX_OUTPUT_BYTES = 1_000_000
MAX_REQUEST_BYTES = 64_000
RUN_TIMEOUT_SECONDS = 5


def build_scheduler():
    compiler = os.environ.get("CXX", "g++")
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        raise RuntimeError(
            "C++ compiler not found. Install g++ and make sure it is on PATH."
        )

    build_directory = tempfile.TemporaryDirectory(prefix="cpu-scheduler-")
    binary_name = "scheduler.exe" if os.name == "nt" else "scheduler"
    binary_path = Path(build_directory.name) / binary_name
    command = [
        compiler_path,
        "-std=c++17",
        "-O2",
        "-Wall",
        "-Wextra",
        "-pedantic",
        *[str(ROOT / source) for source in SOURCE_FILES],
        "-o",
        str(binary_path),
    ]
    try:
        result = subprocess.run(
            command,
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        build_directory.cleanup()
        raise RuntimeError("C++ compilation timed out after 60 seconds.") from error

    if result.returncode != 0:
        build_directory.cleanup()
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError("Could not compile the scheduler:\n" + details)
    return build_directory, binary_path


def build_frontend(build_directory):
    node = shutil.which(os.environ.get("NODE", "node"))
    esbuild_script = ROOT / "node_modules" / "esbuild" / "bin" / "esbuild"
    if node is None or not esbuild_script.is_file():
        raise RuntimeError(
            "Material Web dependencies are missing. Run `npm install` in the project directory."
        )

    bundle_path = Path(build_directory.name) / "material.js"
    try:
        result = subprocess.run(
            [
                node,
                str(esbuild_script),
                str(WEB_ROOT / "material.js"),
                "--bundle",
                "--format=esm",
                "--outfile=" + str(bundle_path),
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("Material Web bundling timed out after 60 seconds.") from error

    if result.returncode != 0:
        details = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError("Could not bundle Material Web:\n" + details)
    return bundle_path


def require_integer(value, label, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(label + " must be an integer.")
    if value < minimum or value > maximum:
        raise ValueError(
            "{} must be between {} and {}.".format(label, minimum, maximum)
        )
    return value


def validate_request(payload):
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")

    processes = payload.get("processes")
    if not isinstance(processes, list) or not 1 <= len(processes) <= MAX_PROCESSES:
        raise ValueError("Add between 1 and {} processes.".format(MAX_PROCESSES))

    normalized_processes = []
    total_burst = 0
    for index, process in enumerate(processes, start=1):
        if not isinstance(process, dict):
            raise ValueError("Process {} must be an object.".format(index))
        arrival = require_integer(
            process.get("arrival"), "P{} arrival time".format(index), 0, MAX_ARRIVAL
        )
        burst = require_integer(
            process.get("burst"), "P{} burst time".format(index), 1, MAX_BURST
        )
        priority = require_integer(
            process.get("priority"),
            "P{} priority".format(index),
            -1_000_000,
            1_000_000,
        )
        total_burst += burst
        normalized_processes.append((arrival, burst, priority))

    if total_burst > MAX_TOTAL_BURST:
        raise ValueError(
            "The total burst time cannot exceed {}.".format(MAX_TOTAL_BURST)
        )

    policy = payload.get("policy")
    if not isinstance(policy, str) or policy not in POLICIES:
        raise ValueError("Choose a supported scheduling policy.")

    quantum = None
    if policy == "round_robin":
        quantum = require_integer(payload.get("quantum"), "Time quantum", 1, MAX_BURST)

    return normalized_processes, policy, quantum


def make_program_input(processes, policy, quantum):
    lines = [str(len(processes))]
    for arrival, burst, priority in processes:
        lines.extend((str(arrival), str(burst), str(priority)))
    lines.append(str(POLICIES[policy]))
    if quantum is not None:
        lines.append(str(quantum))
    return "\n".join(lines) + "\n"


def parse_scheduler_output(output, process_count):
    events = []
    process_results = []
    current_event = None
    in_results = False
    average_turnaround = None
    average_waiting = None

    iteration_pattern = re.compile(
        r"Iteration (\d+): P(\d+) runs from (\d+) to (\d+) \((\d+) units?\)\."
    )
    idle_pattern = re.compile(r"CPU idle from time (\d+) to (\d+)\.")
    remaining_pattern = re.compile(
        r"P(\d+) has (\d+) units? remaining and returns to the ready queue\."
    )
    result_pattern = re.compile(r"P(\d+)")

    for line in output.splitlines():
        idle_match = idle_pattern.fullmatch(line)
        if idle_match:
            start_time, end_time = map(int, idle_match.groups())
            events.append({
                "kind": "idle",
                "start": start_time,
                "end": end_time,
                "duration": end_time - start_time,
            })
            continue

        iteration_match = iteration_pattern.fullmatch(line)
        if iteration_match:
            if current_event is not None:
                raise ValueError("Scheduler output contains an incomplete iteration.")
            iteration, process_id, start_time, end_time, duration = map(
                int, iteration_match.groups()
            )
            current_event = {
                "kind": "run",
                "iteration": iteration,
                "processId": process_id,
                "start": start_time,
                "end": end_time,
                "duration": duration,
                "completed": False,
                "remaining": 0,
            }
            continue

        if current_event is not None:
            if line == "P{} completed.".format(current_event["processId"]):
                current_event["completed"] = True
            else:
                remaining_match = remaining_pattern.fullmatch(line)
                if remaining_match and int(remaining_match.group(1)) == current_event["processId"]:
                    current_event["remaining"] = int(remaining_match.group(2))
                elif line.startswith("Ready queue: "):
                    current_event["readyQueue"] = line[len("Ready queue: "):]
                    events.append(current_event)
                    current_event = None
            continue

        if line == "--- Results ---":
            in_results = True
            continue
        if line.startswith("Average turnaround time: "):
            average_turnaround = float(line.split(":", 1)[1].strip())
            continue
        if line.startswith("Average waiting time: "):
            average_waiting = float(line.split(":", 1)[1].strip())
            continue
        if in_results:
            columns = line.split()
            if len(columns) == 4 and result_pattern.fullmatch(columns[0]):
                process_results.append({
                    "processId": int(columns[0][1:]),
                    "completion": int(columns[1]),
                    "turnaround": int(columns[2]),
                    "waiting": int(columns[3]),
                })

    run_events = [event for event in events if event["kind"] == "run"]
    if current_event is not None or len(run_events) == 0:
        raise ValueError("Could not read the scheduler execution trace.")
    if len(process_results) != process_count:
        raise ValueError("Could not read the scheduler process results.")
    if average_turnaround is None or average_waiting is None:
        raise ValueError("Could not read the scheduler summary.")

    return {
        "events": events,
        "metrics": {
            "processCount": process_count,
            "dispatchCount": len(run_events),
            "totalTime": max(event["end"] for event in events),
            "averageTurnaround": average_turnaround,
            "averageWaiting": average_waiting,
        },
        "processResults": process_results,
    }


def send_json(handler, status, payload):
    body = json.dumps(payload).encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "application/json; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


class SchedulerHandler(BaseHTTPRequestHandler):
    server_version = "CPUScheduler/1.0"

    def end_headers(self):
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
            "connect-src 'self'; img-src 'self' data:; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'",
        )
        super().end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            send_json(self, 200, {"status": "ready"})
            return

        static_files = {
            "/": ("index.html", "text/html; charset=utf-8"),
            "/index.html": ("index.html", "text/html; charset=utf-8"),
            "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            "/app.js": ("app.js", "text/javascript; charset=utf-8"),
        }
        static_file = static_files.get(path)
        if static_file is None:
            if path == "/material.js":
                body = self.server.material_bundle.read_bytes()
                content_type = "text/javascript; charset=utf-8"
            else:
                self.send_error(404, "Not found")
                return
        else:
            filename, content_type = static_file
            body = (WEB_ROOT / filename).read_bytes()

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/api/run":
            send_json(self, 404, {"error": "Not found."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            send_json(self, 400, {"error": "Invalid content length."})
            return
        if content_length <= 0 or content_length > MAX_REQUEST_BYTES:
            send_json(self, 413, {"error": "Request body is empty or too large."})
            return

        try:
            payload = json.loads(self.rfile.read(content_length).decode("utf-8"))
            processes, policy, quantum = validate_request(payload)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as error:
            send_json(self, 400, {"error": str(error)})
            return

        try:
            result = subprocess.run(
                [str(self.server.scheduler_binary)],
                input=make_program_input(processes, policy, quantum),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                cwd=ROOT,
                timeout=RUN_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired:
            send_json(self, 504, {"error": "Scheduler execution timed out."})
            return
        except OSError as error:
            send_json(self, 500, {"error": "Could not start the scheduler: " + str(error)})
            return

        output = result.stdout
        if len(output.encode("utf-8")) > MAX_OUTPUT_BYTES:
            send_json(self, 502, {"error": "Scheduler output exceeded the size limit."})
            return
        if result.returncode != 0:
            error_output = result.stderr.strip() or "Scheduler exited with an error."
            send_json(self, 500, {"error": error_output})
            return

        try:
            simulation = parse_scheduler_output(output, len(processes))
        except ValueError as error:
            send_json(self, 500, {"error": str(error)})
            return

        send_json(self, 200, simulation)

    def log_message(self, format_string, *args):
        print("{} - {}".format(self.address_string(), format_string % args))


def main():
    build_directory = None
    try:
        build_directory, binary_path = build_scheduler()
        material_bundle = build_frontend(build_directory)
    except RuntimeError as error:
        if build_directory is not None:
            build_directory.cleanup()
        raise SystemExit(str(error))

    host = "127.0.0.1"
    try:
        port = int(os.environ.get("PORT", "8000"))
        server = ThreadingHTTPServer((host, port), SchedulerHandler)
    except (ValueError, OSError) as error:
        build_directory.cleanup()
        raise SystemExit("Could not start the web server: " + str(error))

    server.scheduler_binary = binary_path
    server.material_bundle = material_bundle
    print("CPU Process Scheduler is running at http://{}:{}".format(host, port))
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping server.")
    finally:
        server.server_close()
        build_directory.cleanup()


if __name__ == "__main__":
    main()
