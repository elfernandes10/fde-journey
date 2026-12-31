# Backpressure (Permanent Reference)

## Definition

**Backpressure is a signal from a downstream consumer back up to an upstream producer, telling it to slow down because the consumer can't keep up.** It is the feedback mechanism that turns "the queue is filling up" from a silent, impending failure into a visible, controllable state that upstream can respond to.

## The problem it solves

Without any backpressure or equivalent mechanism, a producer that outpaces a consumer leads to:
- Queue growing unboundedly → memory exhaustion → crash
- OR events silently dropped at some layer with no observability
- OR downstream systems receiving corrupted/incomplete data as caches thrash

**Backpressure converts these silent failures into a cooperative slowdown.** The system degrades predictably rather than catastrophically.

## Direction of signal flow

```
Data flow:          producer ──events──> queue ──events──> consumer
Backpressure flow:  producer <──"slow"── queue <──"slow"── consumer
```

**The signal flows opposite to the data.** Consumer tells queue it can't keep up, queue tells producer to pause.

## How the mechanism works in practice

Real implementations use thresholds (watermarks):

- **High watermark:** queue reaches X% full → signal producer to pause or slow
- **Low watermark:** queue drains to Y% full → signal producer to resume

The watermarks prevent oscillation (constantly toggling between "go" and "stop"). The gap between high and low is the **hysteresis** that gives the system stability.

Common concrete implementations:
- **asyncio.Queue (Python):** bounded; `put()` blocks when queue is full — producer naturally pauses
- **Reactive Streams:** standardized protocol (`request(n)` semantics) — consumer explicitly asks for N items at a time
- **Kafka:** consumer lag triggers producer-side rate limiting (via quotas) or client throttling

## Alternatives (and when to pick each)

| Strategy | What it does | Pro | Con | When to pick |
|---|---|---|---|---|
| **Backpressure** | Signal producer to slow | No data loss, dynamic adaptation | Requires cooperative upstream | Data must be preserved, bursty load, upstream can slow |
| **Buffering (bigger queue)** | Absorb bursts in memory | Simple, no code changes | Defers problem, memory cost, eventually fails if sustained | Bursts are short and infrequent |
| **Load shedding** | Drop events when queue full | Fast, stable | Data loss | Data is expendable (telemetry, analytics clicks, debug logs) |
| **Rate limiting at source** | Cap producer rate independent of consumer | Predictable, hard guarantee | Wasteful under light load, can't adapt | Must guarantee downstream max throughput; hostile/accidental clients |
| **Scaling out consumers** | Add more worker processes | Handles sustained load | Cost, scaling has latency | Load is sustained and budget allows elasticity |
| **Sampling** | Keep statistically representative subset | Preserves aggregates, stable | Loses individual events | Analytical workloads (metrics, trends) |

## When I'd pick backpressure specifically

- Upstream is cooperative (will respect a slow-down signal)
- Data cannot be lost (financial transactions, order events, audit logs)
- Load is variable or bursty — system needs dynamic self-regulation rather than a fixed cap
- Latency of slowing production is acceptable (upstream slowing is better than downstream crashing)

## When I'd NOT pick backpressure

- **Hostile or uncooperative clients** (they'll ignore the signal) → use rate limiting instead
- **Upstream is uncontrollable** (real users clicking on a website can't be "slowed down") → load shedding or buffering
- **Data is expendable** (telemetry, click-counts for aggregates) → load shedding is cheaper
- **Peaks are short and predictable** → just buffer, don't bother with the signal protocol

## Real systems combine these — graceful degradation

**No production system picks only one.** The pattern is **progressive / layered:**

```
Normal:         rate limit at source (safety net against accidental floods)
Mild load:      large buffer absorbs bursts
Growing load:   backpressure engages, cooperative producers slow down
Severe load:   load shedding on low-priority events (keep critical, drop expendable)
Sustained:     scale out consumers horizontally
```

Each layer protects against a different failure mode. **Interview-grade answer when asked "how would you handle overload?": "I don't pick one — I design in layers."**

## Application to Big Billion Day Simulator

In the project:
- **Bounded `asyncio.Queue`** with configurable `maxsize` acts as the ingestion buffer
- **High-watermark trigger:** when `queue.qsize() >= high_watermark`, send a signal to the producer coroutine
- **Producer response:** pause event generation until the queue drains below low-watermark
- **Mechanism:** this leverages asyncio's natural flow control — `queue.put()` blocks when full, so the producer naturally pauses without explicit signaling (asyncio handles the plumbing)
- **Observable in metrics:** the simulation logs the duration backpressure was engaged, which becomes a key metric for comparing surge-handling strategies

## One-sentence interview answers

- **"What is backpressure?"** → "A feedback signal from a downstream consumer to an upstream producer, telling it to slow production because the consumer can't keep up. It turns silent queue overflow into a cooperative, controllable slowdown."

- **"When would you choose backpressure over load shedding?"** → "When data cannot be lost and upstream is cooperative. Load shedding is cheaper when data is expendable — e.g., some analytics click events. Backpressure is required when every event matters, like payment transactions."

- **"What are the limits of backpressure?"** → "It requires upstream cooperation. Against hostile clients or when upstream is uncontrollable (like real users on a website), backpressure fails. Rate limiting or load shedding is the fallback."

## Key terms

- **Backpressure** — downstream-to-upstream slow-down signal
- **Watermark (high/low)** — threshold triggers for engaging/releasing backpressure
- **Hysteresis** — the gap between high and low watermarks that prevents oscillation
- **Graceful degradation** — progressively engaging different overload strategies as pressure increases
- **Reactive Streams** — standardized protocol for backpressure in async systems
- **Consumer lag** — the primary metric for measuring whether backpressure is needed