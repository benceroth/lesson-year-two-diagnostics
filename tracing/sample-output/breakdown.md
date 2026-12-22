# Request-wide breakdown (measured on one local run)

Numbers are wall-clock timings from this run, not benchmarks. 6 concurrent invoice requests share one single-worker export queue in Reporting.

## WITHOUT trace-context propagation

Requests: 6 | median 432 ms | max 667 ms | spans in traces that never join a request: 48

| Request (slowest first) | Total ms | Wait ms (queue/backoff) | Opaque wait ms | Services visible |
|---|---|---|---|---|
| #1 | 667 | 30 | 604 | billing |
| #2 | 552 | 30 | 489 | billing |
| #3 | 473 | 30 | 408 | billing |
| #4 | 391 | 30 | 328 | billing |
| #5 | 319 | 30 | 256 | billing |
| #6 | 230 | 30 | 166 | billing |

### Slowest request (667 ms)

```text
billing: POST /invoices  667 ms
  billing: HTTP GET identity/authorize  54 ms
  billing: invoice.compute  31 ms
  billing: HTTP POST reporting/exports  493 ms
  billing: HTTP POST notifications/notify  3 ms
  billing: notify.retry_backoff  30 ms   <-- WAIT
  billing: HTTP POST notifications/notify  54 ms
```

| Service | Category | ms | % of request | |
|---|---|---|---|---|
| billing | opaque wait (no remote spans) | 604 | 91% | ####################### |
| billing | work | 33 | 5% | # |
| billing | wait (queue/backoff) | 30 | 5% | # |

> 604 ms of this request is spent waiting on services that emitted no spans into this trace. Without shared trace context the cause is invisible.

## WITH W3C traceparent propagation

Requests: 6 | median 446 ms | max 642 ms | spans in traces that never join a request: 0

| Request (slowest first) | Total ms | Wait ms (queue/backoff) | Opaque wait ms | Services visible |
|---|---|---|---|---|
| #1 | 642 | 422 | 0 | billing, identity, notifications, reporting |
| #2 | 556 | 350 | 0 | billing, identity, notifications, reporting |
| #3 | 494 | 269 | 0 | billing, identity, notifications, reporting |
| #4 | 398 | 189 | 0 | billing, identity, notifications, reporting |
| #5 | 316 | 108 | 0 | billing, identity, notifications, reporting |
| #6 | 236 | 30 | 0 | billing, identity, notifications, reporting |

### Slowest request (642 ms)

```text
billing: POST /invoices  642 ms
  billing: HTTP GET identity/authorize  29 ms
    identity: GET /authorize  23 ms
      identity: authz.check  20 ms
  billing: invoice.compute  31 ms
  billing: HTTP POST reporting/exports  490 ms
    reporting: POST /exports  473 ms
      reporting: queue.wait  392 ms   <-- WAIT
      reporting: export.build  80 ms
  billing: HTTP POST notifications/notify  3 ms
    notifications: POST /notify  0 ms
  billing: notify.retry_backoff  30 ms   <-- WAIT
  billing: HTTP POST notifications/notify  55 ms
    notifications: POST /notify  51 ms
      notifications: notify.send  50 ms
```

| Service | Category | ms | % of request | |
|---|---|---|---|---|
| reporting | wait (queue/backoff) | 392 | 61% | ############### |
| reporting | work | 81 | 13% | ### |
| notifications | work | 51 | 8% | ## |
| billing | work | 35 | 5% | # |
| billing | wait (queue/backoff) | 30 | 5% | # |
| billing | network + unattributed | 30 | 5% | # |
| identity | work | 23 | 4% | # |

> 422 ms is queue/backoff wait - time no service would call 'work' and no CPU chart shows.
