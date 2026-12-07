// Work-split control added for the core-placement study. NOT part of NPB.
//
// Two ways to split a parallel loop between threads, chosen at run time:
//
//  1. NPB_WEIGHTS="w0,w1,...,w7"  (one weight per CPU number, e.g. measured relative speed)
//     Weighted split: each thread gets a contiguous share of the iterations proportional
//     to the weight of the CPU it runs on. Threads must be pinned (OMP_PROC_BIND=true,
//     OMP_PLACES=threads) so that a thread's CPU does not change during the run.
//
//  2. NPB_WEIGHTS not set: the loop uses schedule(runtime), so OMP_SCHEDULE decides.
//     OMP_SCHEDULE unset => static, i.e. the same equal split as unmodified NPB.
//     OMP_SCHEDULE=dynamic,<chunk> => threads take chunks as they finish (self-balancing).
//
// NPB_SPLIT_DEBUG=1 prints each thread's CPU, weight and iteration range.
#pragma once
#include <omp.h>
#include <sched.h>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <vector>

static inline bool npb_split_weighted() {
	static const bool weighted = std::getenv("NPB_WEIGHTS") != nullptr;
	return weighted;
}

static std::vector<double> npb_cpu_weights() {
	std::vector<double> w;
	const char* s = std::getenv("NPB_WEIGHTS");
	if (!s) return w;
	char* end;
	while (*s) {
		w.push_back(std::strtod(s, &end));
		if (end == s) break;
		s = (*end == ',') ? end + 1 : end;
	}
	return w;
}

// Called by every thread of the team, inside the parallel region.
// Returns this thread's share [*my_lo, *my_hi) of [lo, hi).
static void npb_split_range(long lo, long hi, long* my_lo, long* my_hi) {
	static double thread_weight[256];
	static const std::vector<double> cpu_weight = npb_cpu_weights();
	const int T = omp_get_num_threads(), t = omp_get_thread_num();
	const int cpu = sched_getcpu();
	if (std::getenv("OMP_PROC_BIND") == nullptr) {
		std::fprintf(stderr, "npb_split: NPB_WEIGHTS needs pinned threads (OMP_PROC_BIND=true)\n");
		std::exit(1);
	}
	if (cpu < 0 || cpu >= (int)cpu_weight.size() || cpu_weight[cpu] <= 0.0) {
		std::fprintf(stderr, "npb_split: no positive weight for cpu %d\n", cpu);
		std::exit(1);
	}
	thread_weight[t] = cpu_weight[cpu];
	#pragma omp barrier
	double total = 0.0, before = 0.0;
	for (int i = 0; i < T; i++) {
		total += thread_weight[i];
		if (i < t) before += thread_weight[i];
	}
	const long n = hi - lo;
	*my_lo = lo + std::llround(n * before / total);
	*my_hi = lo + std::llround(n * (before + thread_weight[t]) / total);
	if (std::getenv("NPB_SPLIT_DEBUG"))
		std::printf(" npb_split: thread %d cpu %d weight %.3f iterations [%ld, %ld) = %ld\n",
		            t, cpu, thread_weight[t], *my_lo, *my_hi, *my_hi - *my_lo);
	#pragma omp barrier  // all threads have read thread_weight before it can be reused
}
