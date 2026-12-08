
# CPU Saturation Runbook

## Overview

CPU saturation occurs when a service experiences
high demand for processing resources relative to
its available CPU capacity.

This can increase request latency, reduce throughput,
and affect dependent microservices.

## Common Symptoms

- Sustained increase in CPU utilization.
- Increased response latency.
- Reduced request throughput.
- Increased request timeouts.
- CPU throttling.
- Increased error rates.

## Possible Causes

- Unexpected increase in request traffic.
- Inefficient application code.
- Computationally expensive operations.
- Insufficient CPU resource allocation.
- Excessive background processing.
- Resource contention.

## Investigation Steps

1. Compare current CPU utilization against the
   historical normal baseline.
2. Identify the services showing sustained CPU
   anomalies.
3. Examine associated latency and error metrics.
4. Check whether CPU anomalies appear before
   downstream service symptoms, when timing
   evidence is available.
5. Investigate request traffic, CPU limits,
   throttling, and application performance
   when these measurements are available.
6. Distinguish the suspected root cause from
   secondary affected services.

## Recommended Actions

- Review application performance and resource usage.
- Investigate expensive operations.
- Review CPU requests and limits.
- Consider scaling if insufficient capacity
  is confirmed.
- Review recent application or configuration changes.

All production changes require human approval.

## Limitations

High CPU utilization alone does not establish
the root cause of an incident.

A service may experience high CPU usage because
of increased workload or failures elsewhere.

Additional evidence may be required to confirm
the underlying cause.
