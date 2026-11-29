#ifndef PROCESS_H
#define PROCESS_H

using namespace std;

struct Process {
    int proc_id;
    int arrival_time;
    int burst_time;
    int priority;
    int remaining_time;
    int completion_time = 0;
    Process* next = nullptr;
};

#endif
