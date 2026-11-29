#include "scheduler.h"

using namespace std;

void runSjf(vector<Process>& processes) {
    runNonPreemptive(processes, SchedulingPolicy::Sjf, "SJF");
}
