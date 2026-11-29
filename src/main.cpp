#include "scheduler.h"
#include <iostream>
#include <limits>
#include <sstream>

using namespace std;

bool readInteger(const string& prompt, int& value) {
    cout << prompt;
    if (cin >> value) {
        return true;
    }
    cerr << "Invalid input. Please enter an integer.\n";
    return false;
}

int main() {
    int processCount;
    if (!readInteger("Enter number of processes: ", processCount) || processCount <= 0) {
        cerr << "Process count must be greater than zero.\n";
        return 1;
    }

    vector<Process> processes;
    processes.reserve(static_cast<size_t>(processCount));
    for (int i = 0; i < processCount; ++i) {
        Process process{};
        process.proc_id = i + 1;
        cout << "\nProcess P" << process.proc_id << '\n';
        if (!readInteger("  Arrival time (>= 0): ", process.arrival_time) ||
            !readInteger("  Burst time (> 0): ", process.burst_time) ||
            !readInteger("  Priority (lower number = higher priority): ", process.priority)) {
            return 1;
        }
        if (process.arrival_time < 0 || process.burst_time <= 0) {
            cerr << "Arrival time cannot be negative and burst time must be positive.\n";
            return 1;
        }
        process.remaining_time = process.burst_time;
        processes.push_back(process);
    }

    int choice = 1;
    cout << "\nScheduling policy:\n"
         << "  1. Priority (default)\n"
         << "  2. First Come First Served (FCFS)\n"
         << "  3. Shortest Job First (SJF)\n"
         << "  4. Round Robin\n"
         << "Choose policy [1-4, press Enter for priority]: ";
    cin.ignore(numeric_limits<streamsize>::max(), '\n');
    string choiceInput;
    if (!getline(cin, choiceInput)) {
        cerr << "Could not read the scheduling policy.\n";
        return 1;
    }
    if (!choiceInput.empty()) {
        istringstream parser(choiceInput);
        string extraInput;
        if (!(parser >> choice) || (parser >> extraInput)) {
            cerr << "Choose a scheduling policy from 1 to 4.\n";
            return 1;
        }
    }
    if (choice < 1 || choice > 4) {
        cerr << "Choose a scheduling policy from 1 to 4.\n";
        return 1;
    }

    switch (choice) {
        case 1:
            runPriority(processes);
            break;
        case 2:
            runFcfs(processes);
            break;
        case 3:
            runSjf(processes);
            break;
        case 4: {
            int quantum;
            if (!readInteger("Enter time quantum (> 0): ", quantum) || quantum <= 0) {
                cerr << "Time quantum must be greater than zero.\n";
                return 1;
            }
            runRoundRobin(processes, quantum);
            break;
        }
    }
    return 0;
}
