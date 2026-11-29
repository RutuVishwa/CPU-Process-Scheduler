#include "scheduler.h"

using namespace std;

void runPriority(vector<Process>& processes) {
    runNonPreemptive(processes, SchedulingPolicy::Priority, "Priority");
}
