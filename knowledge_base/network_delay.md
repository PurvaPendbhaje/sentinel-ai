
# Network Delay Runbook

## Overview

Network delay occurs when communication between
services takes longer than expected.

In a microservice architecture, delayed communication
can affect multiple dependent services and increase
overall application response time.

## Common Symptoms

- Increased request response latency.
- Increased network round-trip time.
- Increased inter-service communication latency.
- Increased request timeouts.
- Reduced request throughput.
- Increased latency in dependent services.
- Increased retry activity.

## Possible Causes

- Network congestion.
- Insufficient network bandwidth.
- Network resource contention.
- Inefficient network routing.
- Overloaded network infrastructure.
- Network configuration problems.
- Excessive inter-service communication.

## Investigation Steps

1. Compare current latency metrics against
   their historical normal baseline.
2. Identify services showing sustained or
   unusual latency increases.
3. Examine network round-trip time, bandwidth,
   and network utilization when available.
4. Compare latency anomalies with CPU,
   memory, disk, and error metrics.
5. Examine service dependencies when
   dependency information is available.
6. Investigate whether latency anomalies
   appear before symptoms in dependent
   services, when timing evidence is available.
7. Review request timeouts, retries, and
   recent network configuration changes
   when relevant information is available.
8. Distinguish the suspected root cause from
   secondary affected services.

## Recommended Actions

- Investigate network congestion.
- Review network configuration and routing.
- Examine inter-service communication patterns.
- Review retry and timeout configurations.
- Investigate network capacity limitations.
- Optimize unnecessary service communication.
- Consider network capacity improvements
  if insufficient capacity is confirmed.

All production changes require human approval.

## Limitations

High application latency alone does not prove
that a network delay fault has occurred.

Similar symptoms may result from CPU saturation,
memory pressure, disk I/O bottlenecks, or slow
application processing.

Without direct network measurements or service
dependency information, the underlying network
cause must remain an unconfirmed hypothesis.
