## Problem

A product goes viral on the platform. Our clickstream ingestion pipeline — 
normally handling ~10K events/sec — receives ~1M events/sec during the surge, 
a 100x spike. The pipeline can't keep up. Events back up, consumers lag, 
downstream systems receive stale or incomplete data.

### Downstream impact when the DE layer fails
- Recommendation engine serves stale data → irrelevant suggestions → conversion loss
- Real-time dashboards lag → merchants can't make inventory decisions
- Fraud detection misses patterns → increased losses during the exact window where risk is highest
- Surge pricing / feature store data goes stale → ML predictions degrade

### Why this project
I've worked as a DE for 3 years but mostly at AB-InBev-scale batch workloads. 
I don't yet have intuition for streaming systems under extreme load — the 
exact profile that senior DE interviews at Databricks, Uber, JPMC, etc. test. 
This project is designed to close that gap through hands-on simulation.

### Core concepts this project teaches

- Backpressure (signal mechanism, watermarks, hysteresis)
- Bounded queue mechanics and blocking behavior
- Load shedding (alternatives, when to pick)
- Consumer lag as the primary overload metric
- Graceful degradation (layered overload strategies)
- asyncio producer/consumer patterns
- Metrics design for streaming systems

Each concept has detailed treatment in sections below. See also 
`systems-notes/backpressure.md` for the concept reference.

-Backpressure- Is a signal sent from the consumer to the queue from there to the producer as part of the active state feedback mechanism. This is done when producer produces more than the consumer can consume.Back pressure is Ideal when there cannot be loss of data, when the data load keeps fluctuating and the upstream clients are cooperative.

-Load Shedding can be used as an alternative or as a combination with back pressure. The concept revolves around the deleting newer records that are outside the queue or older events.Can be used when data loss is not a issue. for example analysing user click stream.

-how the entire signalling works is that the queue has a upper watermark(x) and a lower watermark(y) when the queue goes above X a signal is sent to producer to slow down and if it goes below Y then a signal is sent to start the producer again. The gap between high watermark (X) and low watermark (Y) is called hysteresis. It prevents the system from oscillating rapidly between 'pause' and 'resume' when the queue hovers near a single threshold."

The main signal or the metric that is used to start backpressure revolves around consumer lag. as soon as this is detected a backpressure signal is generated.

graceful degradation is LAYERED strategies that engage progressively as pressure increases. It's not a single technique — it's the pattern of combining multiple techniques in stages

### Bounded queue mechanics
asyncio.Queue has a `maxsize` parameter. When the queue hits maxsize, any producer 
calling `put()` blocks until space opens — this blocking IS the implicit backpressure 
mechanism. No explicit signal protocol is needed; the queue's own behavior slows 
down fast producers naturally.

### asyncio producer/consumer pattern
Both producer and consumer are coroutines running on the same event loop. Producer 
calls `await queue.put()`; consumer calls `await queue.get()`. The event loop 
schedules whichever coroutine can make progress. Single-threaded, no locks needed. 
Thousands of concurrent producers/consumers are cheap because coroutines cost near-zero 
compared to threads. This is the right concurrency model for I/O-bound workloads 
like clickstream ingestion — CPU-bound work would need multiprocessing instead.



### V1 — in scope
- Programmable traffic generator: configurable baseline (events/sec) + surge multiplier (e.g., 100x or 500x)
- In-memory queue (`asyncio.Queue`) — bounded capacity to allow backpressure testing
- Single-worker consumer with configurable processing speed (to simulate a slow downstream)
- Metrics emitted to stdout and a local file:
- Throughput (events/sec in, events/sec out)
- Queue depth over time
- Consumer lag (seconds between event timestamp and processing time)
- Dropped event count
- Backpressure engagement duration
- Two overload-handling strategies, selectable at runtime:
- Backpressure: when queue hits high watermark, signal producer to slow down
- Load shedding: when queue is full, drop oldest events (or lowest-priority if we add priority)
### V1 — out of scope (deferred to future versions)
  - Kafka / Redis Streams (v2 — teaches persistence + replay)
  - Multiple consumer processes / consumer groups (v2 — teaches parallelism)
  - Partitioning strategies (v2 — teaches sharding)
  - Observability dashboards (v3 — teaches operational DE)
  - Autoscaling consumers based on lag (v3)
  - Multi-stage pipeline (ingest → transform → load) (v4)
  - Downstream analytics / ML / recommendation layer (not this project's concern)



```mermaid
graph TD
    A[Simulated Users<br/>programmable load generator] -->|events| B[Bounded FIFO Queue<br/>asyncio.Queue, max_size=N]
    B -->|events| C[Consumer Worker<br/>configurable processing rate]
    C -->|processed events| D[Sink<br/>counter / stdout / log file]
    
    B -->|queue_depth| M[Metrics Collector]
    C -->|lag, throughput| M
    A -->|produced_count| M
    M -->|periodic snapshots| F[Metrics File<br/>JSON lines]
    
    B -.->|high_watermark signal| A
    
    style A fill:#e1f5ff
    style B fill:#fff3cd
    style C fill:#e1f5ff
    style M fill:#f8d7da
```

### Tech stack — V1

- **Language: Python 3.11** — mature asyncio support, type hints are solid, and it's the language I already have fluency in. Rust would be faster but adds learning curve I don't need for a simulation project.
- **Load generator: asyncio with a producer coroutine** — lets me generate thousands of events/sec from a single process without threading complexity. Can tune rate dynamically to simulate surge patterns.
- **Queue: `asyncio.Queue` (bounded)** — in-process, zero external dependencies, built-in backpressure via `maxsize` parameter. Trade-off: single-process only, no persistence — but both are explicitly deferred to v2 (Kafka).
- **Worker: asyncio consumer** — same event loop as producer, easy to simulate slow processing with `await asyncio.sleep()`. Single worker for v1; concurrent workers deferred to v2.
- **Metrics: manual counters flushed to JSONL file** — write one JSON object per second with `{timestamp, queue_depth, lag, throughput, dropped}`. Easy to parse later with pandas for analysis / plotting. No Prometheus for v1 — overkill.
- **No database** — events are transient for simulation purposes. Adding a DB would require schema decisions that are out of scope for Q1.

### What I'm NOT using (and why)

- **Kafka** — v2. Adds Zookeeper/KRaft, broker config, consumer group complexity. Teaches persistence + replay but doesn't change the core lesson of v1 (ingestion under surge).
- **Redis Streams** — v2 alternative to Kafka. Simpler ops, similar lessons.
- **Prometheus / Grafana** — v3. Nice for observability but JSONL + pandas analysis is enough for v1.
- **Threading or multiprocessing** — asyncio is the right concurrency model for I/O-bound work (which clickstream ingestion is). Threading adds GIL complications; multiprocessing adds IPC overhead.
- **Rust / Go** — faster runtimes, but the bottleneck I'm simulating is the queue + consumer design, not language performance. Python is sufficient to demonstrate failure modes.

### Graceful degradation (v2 scope)
V1 implements backpressure and load shedding as independent, switchable strategies 
for A/B comparison. V2 would combine them in a layered sequence that engages 
progressively as pressure increases:

- Normal load: baseline rate limit as a safety net
- Mild burst: bounded queue absorbs it
- Growing load: backpressure signals producer to slow
- Severe overload: load shedding drops low-priority events
- Sustained load: scale out consumers horizontally

Real production systems use this layered approach — no single strategy is 
"graceful degradation"; the layering itself is.