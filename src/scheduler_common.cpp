#include "scheduler.h"

#include <algorithm>
#include <iomanip>
#include <iostream>

using namespace std;

bool priorityOrder(const Process* left, const Process* right) {
    if (left->priority != right->priority) {
        return left->priority < right->priority;
    }
    if (left->arrival_time != right->arrival_time) {
        return left->arrival_time < right->arrival_time;
    }
    return left->proc_id < right->proc_id;
}

bool sjfOrder(const Process* left, const Process* right) {
    if (left->burst_time != right->burst_time) {
        return left->burst_time < right->burst_time;
    }
    if (left->arrival_time != right->arrival_time) {
        return left->arrival_time < right->arrival_time;
    }
    return left->proc_id < right->proc_id;
}

void pushBack(Process*& head, Process*& tail, Process* process) {
    process->next = nullptr;
    if (tail == nullptr) {
        head = tail = process;
    } else {
        tail->next = process;
        tail = process;
    }
}

void insertSorted(Process*& head, Process*& tail, Process* process,
                  bool (*comesBefore)(const Process*, const Process*)) {
    process->next = nullptr;
    if (head == nullptr || comesBefore(process, head)) {
        process->next = head;
        head = process;
        if (tail == nullptr) {
            tail = process;
        }
        return;
    }

    Process* current = head;
    while (current->next != nullptr &&
           !comesBefore(process, current->next)) {
        current = current->next;
    }
    process->next = current->next;
    current->next = process;
    if (process->next == nullptr) {
        tail = process;
    }
}

Process* popFront(Process*& head, Process*& tail) {
    if (head == nullptr) {
        return nullptr;
    }

    Process* process = head;
    head = process->next;
    process->next = nullptr;
    if (head == nullptr) {
        tail = nullptr;
    }
    return process;
}

void printReadyQueue(const Process* head) {
    cout << "Ready queue: ";
    if (head == nullptr) {
        cout << "(empty)";
    } else {
        for (const Process* current = head; current != nullptr; current = current->next) {
            cout << "P" << current->proc_id
                 << "[remaining=" << current->remaining_time
                 << ", priority=" << current->priority << "]";
            if (current->next != nullptr) {
                cout << " -> ";
            }
        }
    }
    cout << '\n';
}

void enqueueProcess(Process*& head, Process*& tail, Process* process,
                    SchedulingPolicy policy) {
    if (policy == SchedulingPolicy::Priority) {
        insertSorted(head, tail, process, priorityOrder);
    } else if (policy == SchedulingPolicy::Sjf) {
        insertSorted(head, tail, process, sjfOrder);
    } else {
        pushBack(head, tail, process);
    }
}

vector<Process*> makeArrivalOrder(vector<Process>& processes) {
    vector<Process*> arrivals;
    arrivals.reserve(processes.size());
    for (Process& process : processes) {
        arrivals.push_back(&process);
    }
    sort(arrivals.begin(), arrivals.end(), [](const Process* left, const Process* right) {
        if (left->arrival_time != right->arrival_time) {
            return left->arrival_time < right->arrival_time;
        }
        return left->proc_id < right->proc_id;
    });
    return arrivals;
}

void addArrivals(Process*& head, Process*& tail, const vector<Process*>& arrivals,
                 size_t& nextArrival, int throughTime, SchedulingPolicy policy) {
    while (nextArrival < arrivals.size() &&
           arrivals[nextArrival]->arrival_time <= throughTime) {
        enqueueProcess(head, tail, arrivals[nextArrival], policy);
        ++nextArrival;
    }
}

void printResults(const vector<Process>& processes) {
    double totalTurnaround = 0.0;
    double totalWaiting = 0.0;
    cout << "\n--- Results ---\n"
         << left << setw(10) << "Process"
         << setw(14) << "Completion"
         << setw(14) << "Turnaround"
         << "Waiting\n";
    for (const Process& process : processes) {
        int turnaround = process.completion_time - process.arrival_time;
        int waiting = turnaround - process.burst_time;
        totalTurnaround += turnaround;
        totalWaiting += waiting;
        cout << left << setw(10) << ("P" + to_string(process.proc_id))
             << setw(14) << process.completion_time
             << setw(14) << turnaround
             << waiting << '\n';
    }
    cout << fixed << setprecision(2)
         << "Average turnaround time: " << totalTurnaround / processes.size() << '\n'
         << "Average waiting time: " << totalWaiting / processes.size() << '\n';
}

void runNonPreemptive(vector<Process>& processes, SchedulingPolicy policy,
                      const string& policyName) {
    cout << "\n--- " << policyName << " scheduling ---\n";
    vector<Process*> arrivals = makeArrivalOrder(processes);
    size_t nextArrival = 0;
    int currentTime = 0;
    int iteration = 0;
    Process* head = nullptr;
    Process* tail = nullptr;

    while (nextArrival < arrivals.size() || head != nullptr) {
        addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);
        if (head == nullptr) {
            int nextTime = arrivals[nextArrival]->arrival_time;
            cout << "CPU idle from time " << currentTime << " to " << nextTime << ".\n";
            currentTime = nextTime;
            addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);
        }

        Process* process = popFront(head, tail);
        int startTime = currentTime;
        currentTime += process->remaining_time;
        process->remaining_time = 0;
        process->completion_time = currentTime;
        addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);

        ++iteration;
        cout << "\nIteration " << iteration << ": P" << process->proc_id
             << " runs from " << startTime << " to " << currentTime
             << " (" << currentTime - startTime << " units).\n"
             << "P" << process->proc_id << " completed.\n";
        printReadyQueue(head);
    }

    printResults(processes);
}
