
# Disk I/O Bottleneck Runbook

## Overview

A disk I/O bottleneck occurs when storage read
and write operations cannot keep up with the
demands of an application.

This can increase request latency, reduce
throughput, and degrade service performance.

## Common Symptoms

- Increased disk read or write latency.
- High disk utilization.
- Increased I/O wait time.
- Growing disk request queues.
- Increased application response latency.
- Reduced request throughput.
- Increased request timeouts.

## Possible Causes

- Excessive disk read or write operations.
- Inefficient database queries.
- Excessive application logging.
- Insufficient storage performance.
- Concurrent storage-intensive workloads.
- Storage resource contention.
- Background backup or maintenance operations.

## Investigation Steps

1. Compare current disk-related metrics against
   their historical normal baseline.
2. Identify services showing unusual storage
   activity or increased response latency.
3. Examine disk throughput, utilization,
   I/O wait, and queue length when available.
4. Compare disk-related anomalies with CPU,
   memory, latency, and error metrics.
5. Investigate database operations, logging,
   and background tasks when relevant
   information is available.
6. Examine whether storage-related anomalies
   precede symptoms in dependent services,
   when timing evidence is available.
7. Distinguish the suspected root cause from
   secondary affected services.

## Recommended Actions

- Review inefficient database queries.
- Investigate excessive storage operations.
- Review application logging frequency.
- Optimize storage-intensive workloads.
- Review available storage capacity and
  performance limits.
- Consider improving storage performance
  if a bottleneck is confirmed.

All production changes require human approval.

## Limitations

Increased application latency alone does not
establish a disk I/O bottleneck.

Similar symptoms may result from CPU saturation,
memory pressure, or network problems.

If direct disk metrics are unavailable,
disk-related causes must remain unconfirmed
hypotheses until additional evidence is collected.
