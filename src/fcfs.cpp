#include "scheduler.h"

using namespace std;

void runFcfs(vector<Process>& processes) {
    runNonPreemptive(processes, SchedulingPolicy::Fcfs, "FCFS");
}
