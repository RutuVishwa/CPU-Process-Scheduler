# CPU Process Scheduler

A C++17 console micro-project that simulates CPU scheduling using a linked-list ready queue.

## Scheduling policies

- **Priority (default):** non-preemptive; lower priority number runs first.
- **FCFS:** non-preemptive, ordered by arrival time.
- **SJF:** non-preemptive, shortest burst among processes that have arrived.
- **Round Robin:** preemptive, with a user-supplied time quantum.

The ready queue is printed after every CPU run or Round Robin time slice. Processes arriving while the CPU is busy join the ready queue at the end of that run. The program also reports completion, turnaround, and waiting times.

## Build and run

```powershell
g++ -std=c++17 -Wall -Wextra -pedantic src/main.cpp src/scheduler_common.cpp src/priority.cpp src/fcfs.cpp src/sjf.cpp src/round_robin.cpp -o scheduler.exe
.\scheduler.exe
```

Enter the process count, then each process's arrival time, burst time, and priority. Choose a scheduling policy (press Enter to use the default priority policy); enter a time quantum when using Round Robin.

All C++ source and header files are stored in `src/`. Scheduling policies and shared linked-list queue functions are separated into their own source files. The process definition is in `src/process.h`; scheduling function declarations are in `src/scheduler.h`.

## Web frontend

The browser frontend uses Google's [Material Web](https://material-web.dev/) Material 3 components and runs the same C++ scheduler through a small Python standard-library backend. It visualizes each CPU dispatch as a process block on a timeline and lists the ready queue after each iteration. Install Python 3, Node.js/npm, and ensure `g++` is available on `PATH`. Install the frontend dependencies once:

```powershell
npm install
```

Start the app from the project directory:

```powershell
python server.py
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). The backend compiles the C++ sources and bundles Material Web locally when it starts, then runs each simulation with validated form data. The local server binds only to `127.0.0.1`.
