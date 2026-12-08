
# Memory Pressure Runbook

## Overview

Memory pressure occurs when a service's memory
requirements approach or exceed its available
memory capacity.

This can degrade application performance, increase
response latency, and cause service instability.

## Common Symptoms

- Sustained increase in memory usage.
- Gradually increasing memory consumption.
- Increased response latency.
- Increased garbage collection activity.
- Out-of-memory errors.
- Unexpected application or container restarts.
- Increased request failures.

## Possible Causes

- Memory leaks in application code.
- Excessive caching without eviction.
- Processing unusually large datasets.
- Increased concurrent requests.
- Insufficient memory allocation.
- Inefficient data structures.
- Objects retained longer than necessary.

## Investigation Steps

1. Compare current memory usage against the
   historical normal baseline.
2. Identify services with sustained or unusual
   increases in memory consumption.
3. Examine whether memory usage continues growing
   or stabilizes over time.
4. Compare memory anomalies with latency,
   CPU usage, and error metrics.
5. Examine heap usage, garbage collection,
   memory limits, and restart events when
   these measurements are available.
6. Investigate recent deployments and workload
   changes when relevant information is available.
7. Distinguish the suspected root cause from
   secondary affected services.

## Recommended Actions

- Investigate potential memory leaks.
- Review application memory allocation.
- Examine cache size and eviction policies.
- Optimize memory-intensive operations.
- Review container memory requests and limits.
- Consider scaling if capacity constraints
  are confirmed.

All production changes require human approval.

## Limitations

High memory usage alone does not prove that
a service has a memory leak.

Increased memory usage may result from legitimate
workload growth, caching, or failures elsewhere.

Additional evidence is required to confirm
the underlying cause.
