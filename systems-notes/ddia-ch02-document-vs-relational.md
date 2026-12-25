# DDIA Ch 2 — Document vs Relational + Locality (Permanent Reference)

## The headline tradeoff

Document DBs model data as nested trees — one document holds all related data. Relational DBs model flat tables with relationships via foreign keys, resolved at query time via joins.

**Locality vs flexibility:** document DBs win for whole-document reads and schema evolution. Relational DBs win for joins, normalization, and query optimization. **Neither is universally faster** — the winner depends on the dominant access pattern, which is why modern DBs (Postgres JSONB, MongoDB with joins) increasingly blur the line.

## The impedance mismatch

Application code uses nested objects. Relational DBs use flat tuples. The translation layer between them is the **object-relational impedance mismatch** — term borrowed from electronics (signal reflection when circuit impedances don't match). ORMs (Hibernate, SQLAlchemy, ActiveRecord) exist to reduce this translation cost but can't fully hide the gap. Document DBs claim to reduce it by storing data in object-shaped form (JSON).

## Where documents win

- **Schema flexibility (schema-on-read).** No validation at write time. Application interprets structure at read time. Faster schema evolution; validation deferred to the app layer. Useful when data is heterogeneous or determined by external systems.
- **Locality for whole-document reads.** Stored contiguously as JSON/XML/BSON. One disk read, no joins. Big win when access pattern consistently touches the full document.
- **Match for object-structured code.** Document shape mirrors how objects live in app memory.

## Where documents struggle

- **Many-to-many relationships.** Documents are trees; many-to-many relationships are graphs. Documents fake graphs badly.
  *Example:* if LinkedIn stored company data inside each employee's document, changing Google's logo requires updating every Google employee. In relational, employees reference a shared company row — one update, every join picks it up.
- **Partial updates (write amplification).** Updating a nested field often rewrites the entire document, especially if encoded size changes. Write-heavy workloads suffer. Partial-update features (MongoDB WiredTiger) exist but are optimizations, not guarantees.
- **Nested field access.** Requires explicit path syntax (`user.education.0.institution`). Modern document DBs support projection, but updates and many-to-many filtering across embedded arrays remain hard.
- **Silent data quality issues.** No schema on write = bad data enters undetected and surfaces far from where introduced. For mission-critical data (payments, user accounts), rigid schema is a feature, not a bug.

## Many-to-one — relational's sweet spot

Store the human-meaningful value (city name, industry name) in ONE place via an ID reference, not duplicated everywhere. **5 advantages of normalized IDs over duplicated strings:**

1. Consistent style and spelling
2. Avoids ambiguity (multiple cities with same name)
3. Easy to update (change in one place, propagates via joins)
4. Localization support (translate once)
5. Better search (encode region hierarchies — "Seattle is in Washington")

**The deeper insight:** data has a tendency to become more interconnected as features are added. A model that starts as a tree (document) often becomes a graph (relational/graph DB) over time. Design for where the data is going, not just where it starts.

## Query languages: declarative wins

Relational uses **declarative** queries — you declare the shape of output you want, the query optimizer decides HOW. CODASYL and hierarchical DBs used **imperative** queries — you manually walked access paths through the data.

**The key insight:** you only need to build a query optimizer ONCE, and every application benefits. Handcoded access paths are faster for a specific query but lose to the general-purpose optimizer in the long run — and they make schema changes painful (rewrite all query code).

## Locality — the deeper insight

**Locality is a physical storage concern, not a property of the data model.** The "documents have locality" argument confuses logical structure with physical layout. Relational databases can achieve locality too:

- **Google Spanner** supports interleaved tables — rows from different tables physically stored next to each other. Relational schema with document-like locality.
- **Bigtable and Cassandra** use a wide-column model — related columns stored together in column families. A single row can have thousands of columns, grouped for locality.
- **Postgres with JSONB** is often the balanced choice in 2026: relational maturity + document-shaped columns where locality matters. Query planner + joins when needed, nested documents when the access pattern calls for it.

**Takeaway:** modern systems decouple logical model (relational / document / graph) from physical storage layout. Choosing a "document database" because you want locality is often a mistake — you can get locality in a relational DB by choosing the right physical schema.

## Key terminology

- **Impedance mismatch** — gap between relational tables and object-structured app code
- **Shredding** — splitting a document-like structure across multiple relational tables
- **Schema-on-read vs schema-on-write** — when structure is validated (runtime vs write-time)
- **Locality** — related data physically stored together on disk
- **Write amplification** — small logical updates causing large physical writes
- **Normalization** — eliminating duplication by storing each fact in one place
- **Denormalization** — intentionally duplicating for read performance
- **Wide-column** — Bigtable/Cassandra model with column families grouped for locality
- **Access path** — pre-defined traversal route through data (CODASYL legacy)
- **Polyglot persistence** — using multiple DB types alongside each other
- **BSON** — MongoDB's binary JSON encoding, faster to parse than text JSON
- **Declarative vs imperative queries** — specify WHAT vs specify HOW

## My DE/AI lens

- **Bronze layer** = document-shaped (raw JSON events ingested without schema enforcement)
- **Silver/gold layers** = relational (normalized for analytics joins and BI tools)
- **Vector DBs** (Chroma, Qdrant, Weaviate) = document-shaped under the hood — each embedding is a vector plus nested metadata
- **Lakehouse formats** (Delta, Iceberg) = per-column choice, not per-database — nested structures inside Parquet columns when access pattern calls for it

## One-sentence takeaway

**Document vs relational is a per-table, per-column, per-access-pattern decision — not a database-level one.**