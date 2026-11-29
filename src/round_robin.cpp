#include "scheduler.h"

#include <algorithm>
#include <iostream>

using namespace std;

void runRoundRobin(vector<Process>& processes, int quantum) {
    cout << "\n--- Round Robin scheduling ---\n"
         << "Time quantum: " << quantum << '\n';

    vector<Process*> arrivals = makeArrivalOrder(processes);
    size_t nextArrival = 0;
    int currentTime = 0;
    int iteration = 0;
    Process* head = nullptr;
    Process* tail = nullptr;
    SchedulingPolicy policy = SchedulingPolicy::RoundRobin;

    while (nextArrival < arrivals.size() || head != nullptr) {
        addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);
        if (head == nullptr) {
            int nextTime = arrivals[nextArrival]->arrival_time;
            cout << "CPU idle from time " << currentTime << " to " << nextTime << ".\n";
            currentTime = nextTime;
            addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);
        }

        Process* process = popFront(head, tail);
        int runTime = min(quantum, process->remaining_time);
        int startTime = currentTime;
        currentTime += runTime;
        process->remaining_time -= runTime;
        addArrivals(head, tail, arrivals, nextArrival, currentTime, policy);

        ++iteration;
        cout << "\nIteration " << iteration << ": P" << process->proc_id
             << " runs from " << startTime << " to " << currentTime
             << " (" << runTime << " unit" << (runTime == 1 ? "" : "s") << ").\n";
        if (process->remaining_time == 0) {
            process->completion_time = currentTime;
            cout << "P" << process->proc_id << " completed.\n";
        } else {
            pushBack(head, tail, process);
            cout << "P" << process->proc_id << " has " << process->remaining_time
                 << " unit" << (process->remaining_time == 1 ? "" : "s")
                 << " remaining and returns to the ready queue.\n";
        }
        printReadyQueue(head);
    }

    printResults(processes);
}
