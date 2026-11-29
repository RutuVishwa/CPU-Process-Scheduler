#ifndef SCHEDULER_H
#define SCHEDULER_H

#include "process.h"

#include <string>
#include <vector>

using namespace std;

enum SchedulingPolicy {
    Priority,
    Fcfs,
    Sjf,
    RoundRobin
};

bool priorityOrder(const Process* left, const Process* right);
bool sjfOrder(const Process* left, const Process* right);
void pushBack(Process*& head, Process*& tail, Process* process);
void insertSorted(Process*& head, Process*& tail, Process* process,
                  bool (*comesBefore)(const Process*, const Process*));
Process* popFront(Process*& head, Process*& tail);
void printReadyQueue(const Process* head);
void enqueueProcess(Process*& head, Process*& tail, Process* process,
                    SchedulingPolicy policy);
vector<Process*> makeArrivalOrder(vector<Process>& processes);
void addArrivals(Process*& head, Process*& tail, const vector<Process*>& arrivals,
                 size_t& nextArrival, int throughTime, SchedulingPolicy policy);
void printResults(const vector<Process>& processes);
void runNonPreemptive(vector<Process>& processes, SchedulingPolicy policy,
                      const string& policyName);

void runPriority(vector<Process>& processes);
void runFcfs(vector<Process>& processes);
void runSjf(vector<Process>& processes);
void runRoundRobin(vector<Process>& processes, int quantum);

#endif
