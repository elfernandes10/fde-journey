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

### The interview question this prepares me to answer
"Your clickstream pipeline handles 10K events/sec normally. During a viral 
event, load spikes to 1M events/sec. Walk me through what breaks first, 
how you'd detect it, and how you'd design to survive."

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