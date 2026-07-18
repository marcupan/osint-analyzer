# Architecture Evolution

The [architecture doc](architecture.md) and [ADRs](adr/) describe the system as it is:
a single FastAPI process, an in-memory `networkx` graph, a local ChromaDB file, and no
tenancy or auth concept anywhere. That is the right shape for a portfolio MVP — it is
fast to build, cheap to run, and every seam (`VectorStore`, `ReportLLM`) was already cut
with a future swap in mind (see [ADR 0001](adr/0001-vector-store-protocol-seam.md) and
[ADR 0003](adr/0003-spacy-cooccurrence-graph.md)).

This document is the next step: for three forcing functions a real deployment would
eventually hit, it names **what breaks first** (the actual module and the actual
mechanism, not a generic "it won't scale"), a **migration path**, the **trade-offs** of
that path, and **what I would measure** to know the fix actually worked. Each claim below
is grounded in the code as it exists today — file and line references are to
`backend/app/` at the current `main`.

Scope note up front: none of this has been built. It is the plan I would execute, in the
order I would execute it, if a real forcing function showed up — written so the reasoning
is checkable against the code, not asserted from memory.

1. [10× ingest + query throughput](#scenario-1-10-ingest--query-throughput)
2. [Multi-tenant SaaS](#scenario-2-multi-tenant-saas)
3. [SOC2-track enterprise customer](#scenario-3-soc2-track-enterprise-customer)
4. [If I had to sequence all three](#if-i-had-to-sequence-all-three)

---

## Baseline: what today's design assumes

Worth stating explicitly, because every scenario below is a violation of one of these
assumptions:

- **One process.** `docker-compose.yml` runs exactly one `backend` container. There is no
  load balancer, no second replica, nothing to route around a slow or crashed instance.
- **One writer, trusted.** Every route accepts requests from anyone who can reach port
  8000 (CORS is the only boundary — `app/main.py:29-35` — and CORS is a browser-enforced
  policy, not server-side authentication). There is no concept of "whose data this is."
- **State lives in process memory or a local file.** `KnowledgeGraph` is a module-level
  singleton (`app/graph/knowledge_graph.py:69`) and ChromaDB is a
  `PersistentClient` pointed at a local directory (`app/search/vector_store.py:42`,
  default `./.chroma` from `app/core/config.py:8`). Kill the process, lose the graph;
  scale to a second process, get two different graphs.

Everything else follows from those three sentences.

---

## Scenario 1: 10× ingest + query throughput

### What breaks first

**The `KnowledgeGraph` singleton's single `threading.Lock`, not spaCy's speed.**
`app/graph/knowledge_graph.py:29` takes one lock for the whole graph, and every write —
`add_entities`, `add_relations` — holds it for the full mutation
(`app/graph/knowledge_graph.py:31-56`). `to_json` (used by both `GET /graph` and
`GET /graph/timeline`, `app/api/routes/graph.py:16-23`) also takes the same lock to get a
consistent read. At 10× traffic this lock is not an optimization opportunity — it is a
**hard ceiling on ingest concurrency independent of CPU or replica count**, because the
graph is one Python object in one process's heap. Running 10 FastAPI replicas behind a
load balancer does not help: each replica gets its *own* `KnowledgeGraph`, so the graph
silently fragments (replica A's ingested entities never appear in replica B's `/graph`
response) — the fix for one problem (throughput) breaks something else (a single
consistent corpus view) that the current design gives you for free.

Second, real but secondary: `_process_all` (`app/api/routes/ingest.py:64-78`) runs
`process_document` — which does the spaCy parse (`app/pipeline.py:21`, CPU-bound,
single-threaded per call) and the Chroma `upsert` (`app/pipeline.py:34`) — via
`run_in_threadpool`. FastAPI's threadpool is AnyIO's default worker pool, capped at **40
threads** (verified in the installed dependency:
`anyio/_backends/_asyncio.py:3038`, `CapacityLimiter(40)`). Those threads help only
because spaCy briefly releases the GIL during some C-level tokenization/matching work;
the Python-level NER postprocessing (`entities_from_doc`,
`app/extraction/ner_extractor.py:28-59`; `relations_from_doc`,
`app/extraction/relation_extractor.py:17-52`) still serializes on the GIL. Ten times the
concurrent ingest requests does **not** give ten times the parse throughput — it gives
roughly one core's worth of NER throughput plus scheduling overhead across 40 threads
fighting for the GIL.

Third: `ChromaVectorStore` is one `PersistentClient` (`app/search/vector_store.py:41-46`)
reading/writing local files. Chroma's own docs are explicit that `PersistentClient` is
meant for single-process use; it is not a concurrent multi-writer server. Scaling
`backend` horizontally (the obvious first move for a stateless-looking FastAPI app) means
N processes independently opening the same on-disk Chroma directory — undefined behavior
under concurrent writes, not a supported scaling path.

### Migration path

1. **Move the knowledge graph out of process.** Replace the `networkx` singleton with a
   real graph store the API talks to over the network — Neo4j/Memgraph for a genuine
   graph query surface, or (cheaper first step) Postgres with an `entities` /
   `relations` table and `INSERT ... ON CONFLICT DO UPDATE` for the accumulate-salience
   behavior `add_entities` currently does in Python. Either way, N stateless FastAPI
   replicas now share one source of truth instead of N divergent in-memory graphs.
2. **Move Chroma to client-server mode, or swap via the existing seam.** Chroma supports
   a server mode (`chromadb.HttpClient`) built for concurrent multi-process access; that
   is a same-day change because `ChromaVectorStore` already sits behind the `VectorStore`
   Protocol (`app/search/vector_store.py:28-35`) — exactly the seam ADR 0001 was written
   for. If read latency at scale matters more than staying on Chroma, pgvector on managed
   Postgres is the next class behind the same Protocol, no caller changes.
3. **Take spaCy parsing off the request path entirely.** Turn `/ingest` into
   enqueue-and-return-202: the route validates and pushes a job onto a queue (Celery /
   RQ / arq with Redis, or SQS if going cloud-native), and a separate pool of **worker
   processes** (not threads — processes, to get real multi-core parallelism past the
   GIL) drains it. This also fixes a correctness gap the threadpool approach has today:
   if the process crashes mid-ingest, that document's work is silently lost with no
   retry; a queue gives at-least-once processing and a visible backlog.
4. **Scale FastAPI horizontally behind a load balancer** once (1)–(3) make it actually
   stateless.

### Trade-offs

- This turns a `git clone && uv run uvicorn` demo into a distributed system: a queue, a
  worker fleet, and a networked graph store are three new things to deploy, monitor, and
  pay for. For a portfolio project or an early-stage product below real load, this would
  be over-engineering — the honest trigger for doing this is "measured ingest latency or
  queue backlog is actually hurting users," not "10× is a round number."
- Moving the graph out of process trades Python-object read speed (nanoseconds) for
  network calls (milliseconds) on every `/graph` and `/graph/timeline` request. If the
  UI polls the graph frequently, that needs a cache layer, which is another invalidation
  problem.
- A queue introduces at-least-once delivery, so `process_document` needs to stay
  idempotent under retries. It already mostly is — Chroma `upsert` on a stable
  `f"{doc.id}:{i}"` chunk id (`app/pipeline.py:28`) is naturally idempotent — but
  `KnowledgeGraph.add_entities` currently *accumulates* salience
  (`app/graph/knowledge_graph.py:38-39`) rather than upserting it, so a retried job would
  double-count that document's entities. That accumulation logic would need to become
  idempotent (e.g. track `(document_id, entity_key)` and skip if already applied) before
  a queue is safe.

### What I would measure

- **Ingest throughput (documents/sec) vs. concurrent requests**, before and after —
  the whole point of this scenario is that today's number plateaus early because of the
  lock and the GIL, not because of infrastructure; a load test (locust/k6) against
  `POST /ingest` should show that plateau directly.
- **Time spent waiting on `KnowledgeGraph._lock`** — instrument the `with self._lock`
  blocks; if lock-wait time grows with concurrent ingest load, that's the ceiling made
  visible, not theoretical.
- **Queue depth and oldest-job age** once a queue exists — the two numbers that actually
  tell you whether the worker fleet is keeping up (this is also a backend.md /
  leadership.md rubric item: "queue depth / oldest-job-age observable + alerting").
- **p50/p95/p99 for `/search` and `/reports`** separately from `/ingest` — they hit
  Chroma and the LLM, not the graph lock, so they should scale independently; if they
  don't, that's a second bottleneck this analysis missed.

---

## Scenario 2: Multi-tenant SaaS

### What breaks first

**There is no tenant concept anywhere in the data model, and that's a data-leak, not
just a missing feature.** Two concrete leak paths exist today:

1. **The graph.** `KnowledgeGraph` keys nodes by normalized entity label alone
   (`app/graph/knowledge_graph.py:35`, `self._id_to_label[str(entity.id)] = label`,
   and `app/graph/knowledge_graph.py:41`, `add_node(label, ...)`). If Tenant A and Tenant B both ingest a document mentioning
   "Ukraine," they land on the **same graph node** — Tenant B's `GET /graph` would show a
   node whose salience and edges were partly built from Tenant A's private documents.
   This isn't a scaling problem, it's cross-tenant information disclosure by design.
2. **The vector store.** `ChromaVectorStore` writes every chunk into one collection,
   `_COLLECTION = "documents"` (`app/search/vector_store.py:15,46`), with metadata
   limited to `document_id` / `source_uri` / `title` (`app/pipeline.py:29-33`) — no
   `tenant_id` field exists, and `query()` (`app/search/vector_store.py:56-71`) has no
   filter parameter at all. `POST /search` for Tenant B would retrieve **Tenant A's
   ingested content** if it's semantically close to Tenant B's query. This is the same
   class of bug as (1), just in the other datastore.

Underlying both: dependency injection today always resolves to the *one* global instance
— `get_knowledge_graph` returns the module singleton
(`app/api/deps.py:32-38`), `get_vector_store` returns a lazy module singleton
(`app/api/deps.py:23-29`, `app/search/vector_store.py:75-84`) — there is no per-request
tenant resolution to scope either one against, and no auth layer to establish "who is
asking" in the first place (`app/main.py` has no auth dependency on any router,
`app/main.py:37-40`).

### Migration path

1. **Establish tenant identity first**, before touching storage: an auth dependency
   (API key or JWT) that resolves a `tenant_id` from every request and is required on
   every router (`ingest`, `search`, `graph`, `reports`). No storage fix matters if a
   request can arrive with no tenant at all.
2. **Partition the graph physically, not by convention.** The safest version: one
   `KnowledgeGraph` instance per tenant, held in a `dict[tenant_id, KnowledgeGraph]`
   registry (or, once Scenario 1's migration to a real graph store has happened, a
   `tenant_id` column/label enforced at the storage layer, not filtered in application
   code). `add_entities`/`add_relations`/`to_json` all become tenant-scoped calls instead
   of touching the one global graph.
3. **Partition Chroma the same way.** Either a Chroma collection per tenant
   (`client.get_or_create_collection(f"documents_{tenant_id}")`) or a shared collection
   with a mandatory `where={"tenant_id": tenant_id}` filter injected by the `VectorStore`
   implementation itself — not left to callers to remember. Per-tenant collections are
   the safer default (see trade-offs).
4. **Write the isolation test before writing the fix.** The single most valuable test
   this migration produces is: ingest as Tenant A, query as Tenant B, assert zero
   results reference Tenant A's `document_id`. That test doesn't exist today because
   tenancy doesn't exist today — it should be the acceptance criterion for "done," not an
   afterthought.

### Trade-offs

- **Per-tenant Chroma collections** give physical isolation (a bug in one query can't
  leak across a collection boundary) at the cost of operational surface — collection
  creation/lifecycle management now scales with tenant count, and Chroma's own
  documented guidance is that very large numbers of collections has overhead. **A shared
  collection with a metadata filter** scales better operationally but makes isolation a
  function of every code path remembering the filter — one missed `where` clause in one
  future PR is a real data leak, not a bug report. Given this system's actual risk
  profile (OSINT/intelligence data, plausibly sensitive to whoever's using it), I'd take
  the operational cost and go per-tenant-collection by default, and only merge to a
  shared collection with enforced filtering if tenant count made per-tenant collections
  actually infeasible.
- **Per-tenant in-memory graphs** multiply Scenario 1's problem: memory now scales
  linearly with tenant count, *and* every tenant's graph is still lost on restart
  independently. This is the strongest argument for doing Scenario 1's "move the graph
  out of process" migration *before* or *alongside* multi-tenancy, not after — building
  per-tenant partitioning on top of the in-memory design just multiplies today's
  weakest point.
- **Noisy neighbors.** Because ingestion still shares the same FastAPI threadpool and
  (pre-Scenario-1-fix) the same process, one tenant uploading a large RSS batch can
  starve another tenant's `/search` latency. Multi-tenancy without at least basic
  per-tenant rate limiting or fair-queueing turns a security problem into a QoS problem
  the moment two tenants are both active at once.

### What I would measure

- **Cross-tenant isolation test pass rate** — this is the one metric that matters most
  and is currently unmeasured because the concept doesn't exist; it should run in CI on
  every PR that touches `graph/`, `search/`, or `api/deps.py`.
- **Per-tenant memory footprint of the graph** (or per-tenant storage size once moved to
  a real store) — to catch the "one tenant's graph grows unbounded and starves the
  others" failure mode before a customer does.
- **Authz-failure rate and audit completeness** — every request that resolves to "wrong
  tenant" or "no tenant" should be logged and alertable, not silently 403'd with no
  trace.
- **p95 latency per tenant, not just globally** — a global p95 can look healthy while one
  tenant is starved by another; per-tenant breakdown is what actually catches noisy
  neighbors.

---

## Scenario 3: SOC2-track enterprise customer

### What breaks first

SOC2 is fundamentally about access control, auditability, and change management being
*provable*, not just present. Today essentially none of the prerequisites exist, and it's
worth separating "missing" from "actively wrong":

- **No authentication or authorization anywhere.** Confirmed by reading `app/main.py`
  top to bottom (`app/main.py:1-45`) — the only middleware registered is CORS
  (`app/main.py:29-35`), which restricts *browser origins*, not *identities*. Every
  route is reachable by anyone who can send an HTTP request to the port. This alone
  fails SOC2's access-control criteria before anything else is even evaluated.
- **No audit trail.** Nothing in the codebase writes a structured "who did what, when"
  record for ingest, search, or report generation — there's whatever uvicorn's default
  access log captures and nothing else. SOC2 needs traceability of data access, not just
  server uptime logs.
- **The SSRF guard is real but has a known, specific bypass.** `ensure_http_url`
  (`app/ingestion/_http.py:29-57`) correctly rejects non-http(s) schemes and blocks
  literal private/loopback/link-local IPs — but the function's own docstring names the
  gap: it is a **literal-IP check performed at validation time**, and the actual
  connection happens later, separately, when `client.get(url)` resolves the hostname
  itself (`app/ingestion/url_scraper.py:25`). A hostname that resolves to a public IP at
  validation time and to `169.254.169.254` (or an internal address) at connect time —
  classic DNS rebinding — sails through unblocked. `/ingest` accepting arbitrary
  server-fetched URLs with this gap is a genuine SSRF vector a SOC2 penetration test
  would flag, not a theoretical one.
- **Secrets are a plaintext `.env` file.** `Settings` (`app/core/config.py:4-27`) loads
  `openai_api_key` from `env_file=".env"` with no rotation mechanism, no secrets
  manager, no access logging on who read it. Fine for local dev; a control gap for any
  compliance framework that requires secrets rotation and least-privilege access to
  credentials.
- **No data lifecycle.** There is no delete endpoint anywhere in `app/api/routes/` — once
  a document is ingested, its entities live in the graph and its chunks live in Chroma
  forever, with no API to remove a specific tenant's or document's data. SOC2
  (and most real privacy obligations a customer would ask about) needs a provable
  "delete this customer's data on request" path; today that would require manually
  editing on-disk files.
- **No rate limiting**, which compounds the SSRF issue: `/ingest` will keep fetching
  attacker-supplied URLs as fast as it's asked to, with no per-caller cap.

### Migration path

1. **Auth + RBAC on every route**, non-negotiable and first: OAuth2/OIDC or signed API
   keys, enforced by a FastAPI dependency applied to all four routers, with roles scoped
   at minimum to read vs. write per tenant (this also becomes the identity Scenario 2's
   tenant resolution hangs off of — the two migrations share a foundation).
2. **Structured audit logging** on every mutating request and every read of another
   tenant's data attempt: actor, action, resource, timestamp, source IP, request id,
   shipped to a sink that's append-only from the application's perspective (not just
   local stdout that anyone with server access can edit).
3. **Fix the SSRF guard properly**: resolve-then-pin — resolve the hostname once via
   DNS, validate *that* IP against the existing private/loopback/link-local checks, then
   connect directly to the validated IP (setting the `Host` header manually) instead of
   letting `httpx` re-resolve the hostname at connect time. This closes the exact gap
   the current docstring already documents as a known follow-up
   (`app/ingestion/_http.py:36`).
4. **Real secrets management**: move `openai_api_key` (and any future provider keys) out
   of `.env` into a managed secrets store (Vault / AWS Secrets Manager / equivalent)
   with rotation, and add a CI secret-scan so a real key can never land in git history in
   the first place.
5. **A deletion API + documented retention policy**: `DELETE /documents/{id}` that
   removes the document's chunks from Chroma and its contribution from the graph (harder
   than it sounds — `add_entities` currently *accumulates* salience per label
   (`app/graph/knowledge_graph.py:38-39`) with no record of which document contributed
   how much, so deletion needs per-document contribution tracking added first, not just
   a delete endpoint bolted on).
6. **Rate limiting** at the gateway or app layer (e.g. `slowapi`) per API key, closing
   the resource-exhaustion amplification of the SSRF gap.
7. **Encryption at rest** for the Chroma persistence directory and whatever replaces
   `KnowledgeGraph` (an encrypted volume, or a managed Postgres/pgvector instance with
   encryption enabled by default) — currently `./.chroma` is plain files on local disk
   with no encryption story at all.

### Trade-offs

SOC2 itself is a business decision, not just an engineering one, and the honest framing
matters here: this is a heavy, ongoing process cost (access reviews, vendor risk
assessments, a real penetration test, continuous control-evidence collection) that is
not worth taking on below a certain revenue or enterprise-customer-trust threshold. The
engineering value of this section isn't "implement SOC2 for a portfolio project" — it's
demonstrating that I can name the concrete gap list and a defensible closing order when
an enterprise customer's security questionnaire actually asks. Two gaps above (SSRF
DNS-rebinding, no audit trail) are worth closing regardless of SOC2 specifically, because
they're real security/observability gaps today, not compliance theater — the rest (formal
retention policy, secrets rotation cadence, access reviews) genuinely is compliance
overhead that should wait for a real trigger.

### What I would measure

- **% of routes behind auth** (target 100%, currently 0%) — a single grep-able CI check
  once auth exists.
- **Audit log coverage**: does every mutating endpoint and every cross-tenant-denied
  request emit an audit event (target 100%, currently 0%).
- **SSRF guard test coverage against a DNS-rebinding proof-of-concept** — a test that
  actually simulates resolve-time-vs-connect-time IP mismatch, not just the existing
  literal-IP unit tests.
- **Time-to-revoke a compromised API key** — measured end-to-end (revoke call →
  first rejected request), not just "the endpoint exists."
- **Backup/restore drill success** for the vector store and whatever graph store
  Scenario 1 lands on — SOC2 availability criteria care about recoverability being
  tested, not just backups existing.
- **Secret-scan clean CI runs** — zero live credentials ever committed, checked on every
  push, not just at audit time.

---

## If I had to sequence all three

They are not independent, and doing them in the wrong order means redoing work:

1. **Scenario 1's "move the graph and vector store out of process"** is a prerequisite
   for Scenario 2's per-tenant partitioning — partitioning an in-memory singleton just
   multiplies its weaknesses (memory growth, restart loss) across N tenants instead of
   fixing them.
2. **Scenario 3's auth layer** is a prerequisite for Scenario 2's tenant resolution —
   there's no such thing as "which tenant is this" without an identity to resolve it
   from, so the auth work has to land before or alongside multi-tenancy, not after.
3. **The SSRF fix and audit logging** (Scenario 3) are worth doing regardless of which
   scaling/tenancy scenario comes first — they're real gaps today at single-tenant,
   single-process scale, not artifacts of growth.

So the realistic order for this specific codebase is: **auth + audit logging + SSRF fix
first** (they're cheap, isolated, and valuable at any scale) → **move graph + vector
store out of process** (unblocks both horizontal scaling and safe multi-tenancy) →
**tenant partitioning on top of that** → **the remaining SOC2 process/compliance
overhead** (retention policy, secrets rotation, formal access reviews) only once there's
an actual enterprise customer asking for it.
