# Heterogeneous home cluster — engineering context

**Version:** 0.1.0  
**Consolidated on:** 2026-12-13  
**Status:** concept / pre-PoC. At the time of writing there is no implementation, no field inventory and no verified benchmark result.  
**Purpose:** initial source of context for development agents, architectural decisions, planning, implementation and validation.

This document consolidates what has been discussed so far without turning assistant suggestions into approved requirements. Catalog specifications, prices and estimates are historical references and were not re-verified for this consolidation. The physical machine and real tests take precedence over the catalog.

## 1. Vision and goal

Build a low-cost home lab for distributed computing using two old laptops and an Android smartphone. All three devices should contribute compute, RAM and storage, forming a logical pool of heterogeneous resources.

The research goal is to investigate when and how distributing resources improves capacity, throughput, latency, total execution time and energy efficiency, by comparing communication, allocation and scheduling strategies. The architecture should also be able to run real operations, host services in the future and reproduce experiments.

The project does not claim that the sum of the physical resources equals a larger or faster conventional computer. It must measure the limits of the infrastructure and also identify cases where distribution makes performance worse. A resource being available in the pool does not mean every workload has to use it.

### 1.1 Guiding principles

- Reuse existing hardware, with minimal upfront investment and purchases justified by measurements.
- Prioritize latency, data locality, bandwidth and synchronization; also track jitter and tail latency.
- Use wired connections only between cluster nodes; Wi-Fi is not an acceptable option for the data plane.
- Keep the personal desktop entirely out of the compute and storage pool.
- Allow external administration from the desktop, and keep the cluster autonomous when the desktop is off.
- Run controlled, reproducible, documented experiments; avoid premature optimization based on assumptions.
- Allow swappable allocation, scheduling and communication strategies to be compared.
- Aim for a logical resource abstraction, without promising memory transparency at the kernel or JVM level before feasibility is validated.

## 2. Decision and status log

Legend: **D** = decision/requirement stated by the user; **P** = engineering proposal discussed but not formally approved; **H** = hypothesis to validate; **O** = open question; **F** = future goal.

| ID | Status | Decision / information |
|---|---|---|
| D-001 | D | The cluster consists of the Acer, the Toshiba and the Galaxy M31. Other devices may be added later. |
| D-002 | D | The personal desktop never joins the cluster's CPU, GPU, RAM or disk pool. |
| D-003 | D | The desktop is the administrative authority while it is on; it can send operations and start benchmarks through a future interface. |
| D-004 | D | Clustering CPU, RAM and storage is in scope; all three nodes must be able to contribute to all three categories. |
| D-005 | D | Latency is a central engineering concern, possibly the main one; reducing it must be investigated systematically. |
| D-006 | D | No Wi-Fi between the three devices; find the most efficient wired communication. |
| D-007 | D | Reuse the hardware and spend as little as possible; the two DDR4 sticks on hand do not match the laptops' RAM generation. |
| D-008 | D | Compare resource allocation and balancing strategies; the user proposed filling the best memory first and weighted distribution (60/25/15 as an example). The percentages are not a fixed requirement. |
| P-001 | P | Acer as the autonomous internal coordinator; the desktop administers without taking part in the data plane. |
| P-002 | P | Void Linux + runit + Podman on the laptops (preference previously discussed for the homelab); stock Android + Termux on the M31 initially. |
| P-003 | P | Java 21+ and Gradle KTS as the candidate stack for the runtime/benchmark harness; React + TypeScript for the future interface. Do not impose without evaluation. |
| P-004 | P | Star topology on a Gigabit switch, with native Ethernet on the Acer, native or USB Ethernet on the Toshiba and USB-C Ethernet on the M31; test direct USB before buying anything. |
| P-005 | P | Direct node-to-node communication, with the coordinator responsible for control, metadata and policies, not for all data traffic. |
| P-006 | P | Data locality, batching, pipelining, caching, prefetching, local aggregation and remote execution of operations as optimization candidates. |
| P-007 | P | Separate the responsibilities of memory allocation, storage and scheduling, while sharing metrics and locality information. |
| P-008 | P | API/CLI before a graphical interface; hardware and network benchmarks before choosing the protocol and building the full runtime. |
| H-001 | H | The M31 may outperform one or both laptops on certain workloads; sustained capacity and throttling need to be measured. |
| H-002 | H | Ethernet over USB 2.0 may beat the Toshiba's native 100 Mbps, but will not necessarily improve RTT or CPU usage. |
| H-003 | H | A USB-C hub with Ethernet and power delivery may work on the M31; compatibility, driver and simultaneous charging are unconfirmed. |
| H-004 | H | Wired remote memory may beat a local HDD for some random-access patterns; do not assume an advantage for sequential transfers. |
| H-005 | H | Weighted partitioning and data-local execution may beat concentration or equal splitting, depending on transfer cost and dependencies. |
| F-001 | F | Transparent DSM, remote swap, Single System Image and heterogeneous-GPU computing are advanced research lines, not requirements for the first delivery. |
| F-002 | F | Admin interface, advanced resilience, leader election, service orchestration and real workloads come after a validated baseline. |

The user has broadly approved the wired-network direction but has not confirmed purchases, adapter models, the final topology or specific tools. A later explicit decision supersedes an earlier one and must be recorded in the history, not silently deleted.

## 3. Hardware inventory

### 3.1 Cluster nodes

| Resource | `acer` | `toshiba` | `galaxy-m31` |
|---|---|---|---|
| Model | Acer Aspire E5-571-33ZU | Toshiba Satellite C855D-S5201 | Samsung Galaxy M31 (Brazilian variant to be confirmed) |
| Catalog CPU | Intel Core i3-4005U | AMD E1-1200 | Samsung Exynos 9611 |
| ISA | x86-64 | x86-64 | ARM64 (confirm Android/Termux ABI) |
| Cores / HW threads | 2 / 4 | 2 / 2 | 8 / 8, four A73 + four A53 |
| Nominal/max frequency | 1.7 GHz | 1.4 GHz | A73 up to 2.3 GHz; A53 up to 1.7 GHz |
| Nominal RAM | 4 GB | 4 GB | 6 GB |
| RAM technology | DDR3L-1600, 1.35 V | DDR3-1066, 1.5 V | LPDDR4X supported by the SoC; confirm the device's implementation |
| RAM expansion | 2 slots; up to 16 GB per the references consulted | 2 slots; up to 16 GB per the spec sheet | Soldered, no conventional upgrade |
| Nominal storage | 500 GB HDD (catalog; verify) | 500 GB HDD | 128 GB flash (variant; verify) |
| Physical network | 1 Gbps Ethernet | 100 Mbps Ethernet; USB 2.0 | USB-C 2.0; Ethernet possible via adapter |
| GPU | Intel HD Graphics | Radeon HD 7310 | Mali-G72 MP3 |
| Intended OS | Void Linux | Void Linux | Android + Termux |
| Proposed additional role | Internal coordinator + worker | Worker + storage/media | Experimental worker + RAM + storage |

**Nominal aggregate:** 12 physical cores, 14 hardware threads, 14 GB of RAM and 1,128 GB (decimal) of storage. These totals do not equal usable capacity, contiguous memory, a redundant volume or equivalent per-core performance. OS, JVM, buffer, replication and disk-health overheads must be subtracted. The GPUs do not form a single accelerator.

DDR4 SO-DIMM sticks on hand: incompatible with the laptops' DDR3/DDR3L slots; do not force them in. Actual slot, module and storage configurations are still pending. Any DDR3L/DDR3 RAM purchase happens only after measuring cost-benefit and compatibility.

### 3.2 Desktop (outside the cluster)

- AMD Ryzen 5 3600 (6C/12T), NVIDIA RTX 2060, 16 GB DDR4-3200 (2 × 8 GB).
- 960 GB Lexar NVMe SSD (rated 3.5 GB/s read, 2.5 GB/s write); 1 TB Toshiba HDD.
- ASUS B450M motherboard, Fedora 44 KDE Plasma with LUKS, Zed IDE.
- Serves as admin client, development workstation, test trigger and results viewer. It may run **separate** benchmarks as an external reference, but must never contribute to the cluster's measured result.
- Provides no storage, RAM, GPU, workload CPU or mandatory operational dependency to the nodes. The admin interface and analyses run on the desktop do not count as pool resources.

### 3.3 Mandatory inventory before assuming capacity

Collect per node: model/ISA/ABI, CPU and frequencies, core topology, installed and available RAM, swap/zram, actual/free storage and its health, OS/kernel/runtime, interfaces and negotiated speeds, battery condition, temperatures, power supply and idle load. Record the date, tool, versions and test conditions. Do not publish private identifiers, public IPs, passwords, keys or unnecessary serial numbers.

Linux candidates: `lscpu`, `free -h`, `lsblk`, `dmidecode --type 17`, `ethtool`, `lsusb -t`, `smartctl`, `sensors`. Android: `getprop`, `uname -m`, `cat /proc/meminfo`, `df -h`, `ip addr` where permitted, `adb shell dumpsys battery` and any accessible thermal sources. Permissions and availability vary. Do not require root for the first experiment.

Inspect batteries, connectors and cooling before long-running tests. Do not power a swollen or damaged battery; do not bypass thermal or charging protections. The condition of the laptops' chargers and the physical availability of all three devices have not yet been confirmed.

## 4. Reference architecture

```mermaid
flowchart TB
    D[External desktop: administration, CLI, benchmarks and future UI]
    subgraph C[Autonomous cluster]
        A[Acer: internal coordinator + worker + memory + disk]
        T[Toshiba: worker + memory + disk]
        M[M31: worker + memory + flash]
        A <-->|Data and tasks| T
        A <-->|Data and tasks| M
        T <-->|Data and tasks| M
    end
    D -.->|Admin API and result queries| A
```

Node-to-node communication shown here is logical; the initial physical topology may use the Acer as the M31's gateway until independent Ethernet is validated. The desktop must not be a gateway, a mandatory execution coordinator, a permanent source of metadata or a transfer path between workers.

**Control plane:** node registration, heartbeat, inventory, policies, job submission/cancellation, partition metadata, status and metrics. The desktop holds administrative authority; an internal coordinator enforces policies even with the desktop off. Do not confuse administrative authority with leader election: the initial proposal is a stable internal leader, avoiding needless failover when the desktop is switched on or off.

**Data plane:** partition and block transfers, direct worker-to-worker communication when the topology allows, task execution, local RAM/disk access and partial aggregation. In the initial direct-USB scenario, the Acer is a mandatory hop for the phone.

**Autonomy:** jobs submitted to the cluster must keep running without the desktop; the results and metadata they need must live on the cluster. In the initial proposal, a failure of the Acer coordinator is a single point of failure. HA/consensus is a later evolution, not an existing capability.

## 5. Wired network and purchases

### 5.1 Topologies to compare

**N0 — Minimum cost:** laptops connected via Ethernet to the existing router/switch; M31 connected to the Acer by a USB data cable. Test USB tethering (IP interface and routing; may depend on firmware) and/or `adb reverse` (a TCP tunnel initiated from the device to a service on the host; not a replacement for a full peer-to-peer IP network). Turn off Wi-Fi and mobile data during the test to prove the path. The phone depends on the Acer; account for overhead, routing and NAT, if present.

**N1 — Candidate target topology:** five-port Gigabit switch; Acer, Toshiba, M31 via an Ethernet hub, and the desktop as admin client. The fifth port can uplink to the Vivo router. Each node has its own address. Local traffic should not need to leave for the internet. If everything sits on the same home LAN, the network is wired but not physically dedicated: isolation requires a dedicated subnet/interfaces or a compatible VLAN. Do not expose the cluster directly to the internet during the PoC.

**N2 — Highest potential throughput:** N1 plus a USB-A Gigabit adapter on the Toshiba and a USB-C Gigabit hub on the M31; both are capped by USB 2.0 (480 Mbps raw, lower in practice). The Toshiba's native 100 Mbps Ethernet remains available for comparison, redundancy or control traffic. Separating interfaces can reduce contention but does not guarantee bandwidth aggregation; it requires explicit route/subnet/bonding configuration as appropriate.

```mermaid
flowchart TB
    R[Vivo router: optional internet access]
    S[Gigabit switch: 5 ports]
    D[External desktop]
    A[Acer: native GbE]
    T[Toshiba: 100 MbE or USB-GbE]
    H[USB-C hub with RJ45 and power delivery]
    M[M31: USB 2.0]
    P[Compatible charger]
    R --- S
    D --- S
    A --- S
    T --- S
    S --- H
    H --- M
    P --> H
```

### 5.2 Candidate purchases and historical price references (BRL)

Prices discussed on 2026-12-11, cash price, excluding shipping; **these are neither current quotes nor completed purchases**. The budget depends on what is already on hand and on compatibility confirmation.

| Item | Candidate | Reference price | Condition |
|---|---|---:|---|
| 5-port Gigabit switch | Mercusys MS105G | R$ 74.99 | Buy if ports are short or if a dedicated network is justified. |
| Alternative switch | TP-Link LS1005G | R$ 95.90 | An alternative, not an addition. |
| USB-A GbE adapter | TP-Link UE300 | R$ 94.99 | Toshiba: compare RTT, CPU and throughput against the built-in NIC. |
| USB-C hub, 100 Mbps Ethernet + PD | Ponto do Nerd 8-in-1 | R$ 65.01 | Simultaneous Ethernet + charging on the M31 unconfirmed. |
| USB-C hub, GbE + PD | Ugreen Revodok 6-in-1 | R$ 182.99 | Same caveat; do not buy based on advertised PD wattage alone. |
| Cat6 Ethernet cable, 1 m | Seccon (advertised as copper) | R$ 8.99 | Cat5e in good condition also works for Gigabit; reuse. |
| USB-A → USB-C data cable | Intelbras EUAC 12PB | R$ 24.90 | Reuse an existing data cable. |

Earlier illustrative scenarios: N0 at R$ 0 if cables are on hand, or R$ 42.88 for two Cat6 and one USB cable; N1 at R$ 175.96 with switch, four Cat6 and the 100 Mbps hub; N2 at R$ 388.93 with switch, four Cat6, UE300 and the Ugreen hub. The four-cable count assumes reusing the desktop's cable; count every link in the actual installation, including the router uplink if needed. Chargers, shipping and other accessories are not included.

**Recommended purchase order (proposal):** test existing cables and LAN ports; then direct USB; borrow/test a hub on the M31; only then decide on the switch, hub and Toshiba upgrade. The Vivo router model, number of ports, cables, physical distance and available chargers are still unknown. For continuous operation, check whether the M31 charges under load and whether its temperature stays safe.

### 5.3 Physical limits and how to read them

| Interface/resource | Reference limit |
|---|---:|
| DDR3-1066, 64-bit channel | 8,528 MB/s theoretical |
| DDR3L-1600, 64-bit channel | 12,800 MB/s theoretical |
| DDR3L-1600, dual channel | 25,600 MB/s theoretical |
| Gigabit Ethernet | 125 MB/s raw |
| USB 2.0 | 60 MB/s raw |
| Fast Ethernet | 12.5 MB/s raw |

MB = 10^6 bytes; MiB = 2^20 bytes. Mbps means megabits per second. The limits above are not benchmarks and exclude overhead. The network is orders of magnitude slower than local RAM, and RTT matters too. A 100 Mbps link needs at least 80 s to move 1 GB (decimal) in one direction, before overhead.

## 6. Distributed resource management

### 6.1 Compute

- Inter-node parallelism (independent partitions) and intra-node parallelism (local threads), with concurrency limits per node and per task type.
- Start with deterministic, decomposable workloads without frequent cross-node dependencies; execute locally to the data and aggregate small results.
- Candidate strategies: single-node, equal/static partitioning, round robin, weighted partitioning, dynamic pull scheduling, work stealing, locality-aware, latency-aware, thermal/energy-aware, DAG scheduling.
- Avoid frequent global barriers; the slowest device can become a straggler and set the total time. Allow a node to take zero work when that minimizes total time, even if it offers resources to the pool.
- Task protocol with identifier, parameters, data reference, limits, status and results; record attempts and a retry/idempotency policy. Do not assume exactly-once execution in the presence of failures.

### 6.2 Memory

DDR3, DDR3L and LPDDR4X are each managed locally by their node's memory controller. The software exchanges bytes over a common protocol; it does not need to synchronize frequencies or voltages. Pointers and heap objects cannot simply be shared across machines.

Proposed experimental order:

1. Explicit distributed memory: identified partitions/blocks, per-node placement and local processing.
2. Distributed cache: key- or partition-ID-based storage, quotas, eviction, metadata and block-level remote access.
3. Hybrid mode: hot/warm/cold tiers, local cache, prefetching, selective replication, migration only when beneficial.
4. Application-level DSM: a logical API over distributed arrays/buffers, with block access and partition-local operations.
5. Transparent remote swap/DSM at the OS/SSI level: advanced experimentation; no promise of Android compatibility or of gains over disk.

Do not treat free RAM as committable RAM without a safety margin. Reserve memory for the OS, processes, heap, off-heap memory, buffers and concurrent tasks. Measure memory pressure, swap, OOM events and processes killed by Android. The consistency policy must be explicit: start with immutable datasets or exclusive ownership per partition; shared writes, replication and invalidation require additional rules. RAM is not persistence; losing a node can lose its partition if there is no recoverable source.

### 6.3 Weighted allocation — the user's proposal

Example: 1,000 MB split into 600/250/150 MB according to relative capacity. Another strategy: fill the best memory first, then the others. Compare both against equal splitting and a dynamic strategy. No machine has been designated as the fastest; that depends on workload, locality, CPU, RAM and network.

Weight baseline, for data already in place, independent operations and sufficient capacity:

`w_i = P_i / sum(P_j)`; `x_i = D * w_i`

where `P_i` is the workload's effective throughput on node i (not the RAM's nominal frequency), `D` is the total volume and `x_i` is the volume assigned to node i. Example with hypothetical throughputs of 600/250/150 MB/s: ideal completion in 1 s with a 60/25/15 split, versus 2.22 s with an equal split and 1.67 s concentrated on the fastest node. These are not cluster measurements.

If the first node's memory can only hold 400 MB, redistribute the remaining 600 MB in a 25:15 ratio, giving 400/375/225 MB; respect quotas, block size and remaining capacity. If total capacity is insufficient, apply an explicit policy — spill to disk, wait or reject — and never silently trigger swap/OOM.

Initial scheduling/placement model for partitions executed in parallel:

`minimize max_i [Q_i + C_i(x_i) + x_i/P_i]`, over participating nodes only.

Constraints: `sum(x_i) = D`, `0 <= x_i <= M_i` (usable capacity), respect dependencies, data placement and concurrency. `Q_i` is queueing time; `C_i` is communication/migration cost. This simple model does not capture shared-link contention or I/O–CPU overlap, which must be added as evidence comes in.

If 150 MB has to reach the Toshiba over 100 Mbps, the ideal transfer takes 12 s. Redistributing to save ~0.67 s on a single computation would be counterproductive. With reuse, the simplified break-even condition is `N > T_distribution / (T_local - T_distributed)`, when the denominator is positive. In the example, with an exact cost of 12 s and an exact gain of 2/3 s per operation, the 19th operation would be the first to beat concentration. Do not migrate partitions on every weight fluctuation; apply hysteresis, migration limits and reuse prediction.

Candidate logical components: `MemoryAllocator`, `ComputeScheduler`, `StorageManager`, a partition/locality catalog and a metrics service. Swappable implementations: `GreedyAllocator`, `EqualAllocator`, `WeightedAllocator`, `CapacityAwareAllocator`, `LatencyAwareAllocator`, `LocalityAwareAllocator`, `AdaptiveAllocator`, `TieredAllocator`, `HybridAllocator`. Do not implement all of them in the first delivery.

### 6.4 Storage

Proposed logical namespace `/cluster` (datasets, media, simulations, databases, backups, benchmarks, temporary). Start with identified, distributed files/partitions; a transparent POSIX mount is not an initial requirement.

Investigate concatenation, striping, replication, erasure coding, tiering and caching. Usable capacity depends on quotas, replicas and redundancy. Recoverable temporary data can be distributed without replicas; important data requires redundancy and an independent backup with a tested restore. Do not use the M31 as the only copy of important data. The initial priority is dataset locality and throughput, not building RAID over the network or storing sensitive production data.

## 7. Communication and latency

**Principle:** reduce not just RTT but, above all, the number of blocking round trips and the bytes moved on the critical path. Optimize total completion time, not ping in isolation.

Simple model: `T_total = T_queue + T_serialization + T_network + T_deserialization + T_execution + T_return`. For sequential transfers without overlap, `T_network ≈ bytes / effective_bandwidth + N_roundtrips * RTT`, taking care not to double-count transmission time already included in RTT. The model must be calibrated against real results.

Illustrative example: summing 100,000 remote `long` values (800 KB), hypothetical 1 ms RTT, 100 Mbps link. One RPC per element: 100 s of waiting alone; batches of 1,000: 100 ms of waiting plus at least 64 ms of transfer; a single transfer: 1 RTT plus 64 ms; running the sum on the node that holds the data: 1 RTT and an 8-byte useful response, plus compute and overhead. Locality and aggregation can be worth more than a better cable.

Candidate techniques: persistent connections, TCP_NODELAY, sized buffers, asynchronous/non-blocking I/O, pooling, direct buffers and zero-copy where proven, a binary format with a defined byte order, batching, pipelining, prefetching, caching, request coalescing, task fusion, local reduction, backpressure control and rate limiting. CPU affinity, busy polling and kernel tuning only as controlled experiments. TCP, UDP, HTTP, gRPC/Protobuf, Java NIO and a custom binary protocol are options to compare, not final choices.

Separate logical channels for control, heartbeat, scheduling, memory, compute, storage, replication and telemetry. A queue of small messages must not be stuck indefinitely behind a large transfer. Separate TCP connections alone do not create bandwidth or guaranteed QoS; measure saturation and apply explicit policies. Enforce limits on queue length, message size and wait time. Authenticate commands and validate inputs; operate on the LAN only, with no arbitrary remote execution via payload and no secrets under version control.

## 8. Benchmark harness: experimental design

The desktop may start tests and read results; the measured process, the data and the RTT measurement must live on the nodes. A desktop failure or shutdown must not interrupt an already submitted benchmark. Before building the full runtime, build a minimal harness that records real evidence; simulated tests are allowed for validating logic but must be labeled as such.

### 8.1 Baselines and test matrix

| Group | Proposed experiments |
|---|---|
| Inventory | Actual capacity, idle power draw, negotiated interface speed, temperature and storage health. |
| CPU | Single-thread and multi-thread; on the M31 test 1/2/4/6/8 and optionally 16 threads (oversubscription). Short and sustained tests, including 30 min if safe. |
| Local RAM | Sequential read/write, dependent random access, working-set/cache size, memory pressure. |
| Disk | `fio` on a dedicated, disposable file, sequential and random, separating page cache from real access; never run destructive tests on a raw disk. |
| Base network | ICMP RTT, `iperf3` TCP/UDP, `netperf TCP_RR` or a custom echo; all six directions (every ordered pair of the three nodes), idle and under load. |
| Protocols | TCP echo, new vs persistent connection, TCP_NODELAY on/off, UDP echo/loss, HTTP, gRPC/Protobuf and a binary protocol as candidates. |
| Communication | Batching, pipelining, concurrency, saturation, buffer sizes, compression, simultaneous pair-to-pair traffic, direct USB vs Ethernet on the M31. |
| Remote RAM | Individual get/set, blocks, prefetch/cache, replication/migration, local vs remote access and remote RAM vs HDD (advanced). |
| Allocation | Greedy, equal, weighted, capacity/locality/latency-aware and adaptive, using the same datasets and conditions. |
| Compute | Segmented Sieve of Eratosthenes, Monte Carlo (fixed seed), Mandelbrot, checksums/reductions; later matrices, compression, imaging, sort/shuffle. |
| Distributed storage | Local placement, striping, replicas, remote read/write, near-data processing, recovery. |
| Resilience | Node disconnection, timeouts, cancellation, retries, memory pressure and coordinator restart (as capabilities are implemented). |

Configurations: Acer alone, Toshiba alone, M31 alone, each pair (A+T, A+M, T+M), and all three. The desktop may serve as a separate, clearly labeled baseline excluded from the primary speedup. Compare modes: distributed CPU only; distributed memory only; distributed storage only; CPU+RAM; CPU+disk; fully integrated. GPUs come in a later phase.

Candidate message sizes: 1/8/16/64/128/256/512 B; 1/2/4/16/64/256 KiB; 1/4/16/64/256 MiB, within limits. Candidate datasets: 100 MB, 1/4/8/16/20/32/64/100 GB, depending on availability; sizes larger than usable RAM require streaming/disk and are not purely in-memory tests. Start small and scale up gradually.

### 8.2 Metrics and methodology rules

- End-to-end total time; preparation/distribution, execution and consolidation time; cold/warm cache and amortized reuse; throughput and tasks per second.
- RTT minimum, mean, P50, P90, P95, P99, P99.9 and maximum; jitter, loss/retransmissions, useful vs on-the-wire bytes where measurable, per-direction bandwidth, queueing and blocked time. Collect enough samples for tail percentiles; state the method and sample size.
- Per-node CPU, RAM/heap/off-heap and swap, disk I/O, temperature/frequency, GC, queueing, retries/failures, energy consumption where measurable (external meter when available).
- Use a monotonic clock for intervals within the same process (e.g. `System.nanoTime()`); do not subtract timestamps from different hosts to infer one-way latency without proper synchronization/calibration. Measure RTT at the requester.
- Fix the seed, dataset and result checksum; verify that results are equivalent before comparing performance. Use the same work and operation semantics in every scenario.
- Warm up the runtime/JIT, repeat (initial proposal: at least 5 independent runs per scenario), alternate or seed-randomize the order, and record initial cache state, temperature/load and environment. Do not compare cold and warm measurements without labeling them.
- Distinguish total benchmark duration, sample count, payload and concurrency. Keep raw data or histograms along with configuration and units; do not publish averages alone.
- Do not claim a speedup without a baseline: `S = T_best_single_node / T_cluster`, same workload and conditions. When a dataset does not fit on one node and requires spilling, state the out-of-core baseline or that no valid comparison exists. Also report capacity gains and preparation cost.
- The compute/communication ratio is a diagnostic metric; when there is overlap, measure critical-path waiting separately. Do not set a universal RTT or speedup target before the baselines exist.
- Do not fabricate results, fill missing metrics with zero or present a simulation as a run on real hardware. Classify tests blocked by equipment, OS, permissions or network.

### 8.3 Proposed minimum evidence format

Every run must carry `run_id`, `experiment_id`, configuration version/schema, commit, UTC timestamp, executable versions, logical node IDs, topology, parameters, seed, units, status, errors, environment, raw metrics/histograms and verification result. Example data must carry `synthetic: true` or equivalent. JSON/JSONL and CSV are candidates for interchange; pick one simple, documented initial format. Keep large artifacts out of Git and version the manifests/metadata needed to reproduce them.

## 9. Candidate technologies and limits

- Laptops: Void Linux, runit and Podman (the hybrid rootful/rootless model discussed for the earlier homelab, not a requirement for running the first benchmarks). Benchmark bare metal first, containerize later to measure the overhead.
- M31: stock Android, Termux and OpenJDK if compatible with the device/ABI. Android may impose Doze, process suspension and RAM/power limits. Root, custom ROMs and postmarketOS are out of scope for the PoC, subject to support and risk.
- Runtime/harness: Java 21+ / Gradle KTS as the initial preference, `java.nio` for transport investigation, unit and integration tests. JMH can measure local JVM microbenchmarks but does not replace network or end-to-end distributed timing. C/Rust/Zig may serve as native baselines later.
- Future administration: API/CLI, React/TypeScript, Java; Spring Boot and PostgreSQL are familiar tools, not mandatory dependencies on constrained hardware. Avoid a heavy stack for a TCP-echo and result-collection PoC.
- Architecture references to study, not chosen dependencies: Apache Ignite, Hazelcast, Infinispan, Spark, Hadoop HDFS, MPI, Ray, Infiniswap, Ceph, GlusterFS, SeaweedFS; NATS/Redis Streams/RabbitMQ for messaging; Prometheus/Grafana for observability; K3s/Nomad for later orchestration. Check version, footprint, licensing and actual ARM64/Android support before adopting any of them.

## 10. Proposed roadmap and exit criteria

| Phase | Deliverable | Exit criteria |
|---|---|---|
| E0 — Engineering harness | Context, agent instructions, ADRs, backlog, task contracts, verification and evidence management | Navigable initial repository; runnable checks; traceable decisions/hypotheses; no claims of physical runs that did not happen. |
| E1 — Inventory and preparation | Physical report on the three nodes; OS/runtime; network and thermal safety | Real capabilities, cables, chargers, device condition and constraints identified. |
| E2 — Local and network baseline | Benchmark harness v0, scripts and real results once hardware is available | CPU/RAM/disk/network measured; M31 wired path proven; failures and conditions recorded. |
| E3 — Transport | Minimal persistent TCP echo and strategy comparison | Reproducible RTT/throughput; node pairs tested; message cost and saturation characterized. |
| E4 — Compute PoC | Node registration, submission, worker pull, independent partitions, verified result | Run an operation on all three nodes (when available), compare single/pairs/cluster and prove independence from the desktop. |
| E5 — Memory | Identified partitions, quotas, block access, greedy/equal/weighted/locality comparison | Show data held in RAM on different nodes, a correct result and no unplanned overcommit; record trade-offs. |
| E6 — Storage | Logical pool, file placement, reads/writes and basic policies | Show disk/flash contribution, integrity, and either recovery or explicitly defined loss. |
| E7 — Integration and scheduling | Operation using the combined CPU+RAM+disk; adaptivity and an integrated benchmark | Measure total cost and favorable/unfavorable cases; preserve limits and invariants. |
| E8 — Management and resilience | Mature API/CLI, future UI, fault injection, observability | Jobs continue without the desktop; recovery per policy; accessible history; no improper LAN exposure. |
| E9 — Advanced research | DSM, remote swap, GPUs, SSI, orchestration, energy | Each experiment with an explicit hypothesis and its own baseline; not required to validate the PoC. |

E2 and E3 may overlap. Do not postpone network characterization until after the scheduler is built. No phase requires showing a positive gain at any cost: negative results, when correct and reproducible, are valid. The E4–E7 goals are neither implemented nor validated. Quantitative criteria should be defined after E2.

## 11. Engineering harness for agents — initial proposal

Separate the **engineering harness** (work environment, guardrails, planning, tests, evidence and agent collaboration) from the **benchmark harness** (software that measures the nodes and runs experiments). The latter is a product of the former.

Candidate repository structure, to be adapted after inspecting what already exists:

```text
/
  AGENTS.md                   # short, mandatory agent instructions
  README.md                   # goal, status, commands and onboarding
  docs/
    PROJECT_CONTEXT.md        # this document, initial context
    architecture.md           # control/data plane and boundaries
    decisions/                # ADRs with status, alternatives and evidence
    experiments/              # experiment specifications and reports
    hardware/                 # inventories and topologies
  tasks/                      # backlog/work contracts (or issues; do not duplicate the source)
  benchmark-harness/          # runner, contracts and metrics collection
  scripts/                    # verification, setup and portable baseline
  config/                     # examples/manifests without secrets
  tests/                      # contract and integration tests, per the chosen structure
  results/                    # local artifacts ignored by Git; small examples allowed
```

Task contracts: ID, objective, phase, scope/non-scope, dependencies, acceptance criteria, tests, constraints, expected evidence and status. ADRs must record context, alternatives, decision, rationale, consequences and links to benchmarks where they exist. Choose a single source of truth for each kind of information; do not duplicate status across multiple files.

Agent work loop: read context and decisions -> check the repo's actual state -> pick a bounded task -> state the hypothesis and criteria -> implement the smallest verifiable increment -> run checks -> record real results and limitations -> review the diff -> update documentation/status. Changing a D requirement, purchases, destructive changes, external exposure, root/bootloader work or physical access require explicit user involvement. Do not assume that repository access equals authorization to operate the devices.

Validation in two environments: (a) local/CI — deterministic, with no dependency on real hardware (mocks or loopback clearly labeled); (b) lab tests — opt-in, with node configuration and authorization. Keep simulation, loopback, LAN and hardware results separate. Do not use third-party CI to run performance benchmarks as if they came from the home cluster. Use versioning, review, tests and linting proportionate to the phase. Do not build autonomous production deployment, purchasing or invasive configuration automation at this stage.

## 12. Open questions / data still needed

- Are the laptops working? Have the chargers, batteries, HDDs, slots and actual RAM been checked? Are other cables or adapters available?
- What are the M31's variant, Android version, ABI, free space, battery condition and Termux support? Will it be dedicated to the cluster?
- What is the Vivo router model, which LAN port speeds are negotiated, which cables are available and how far apart are the desktop and nodes? Is there a switch? Vivo Fibra reported 282 Mbps upload, but WAN speed does not determine LAN performance; CGNAT/public IPv4 status is unknown and irrelevant for a purely local PoC.
- Does the M31 allow USB tethering with Wi-Fi and mobile data off? Does it recognize USB-C Ethernet and support simultaneous charging? Which chipset/driver works? How does it behave under sustained load?
- What are the RTT, jitter, real bandwidth and CPU cost of each path? Is the Toshiba adapter worth the cost? Which node is most efficient for each workload?
- What will the per-node RAM/disk limits be, and what are the persistence policy, replication and behavior on node loss? Which failure tests are safe?
- What is the first compute workload? Proposal: a deterministic partitioned reduction, followed by a segmented sieve or a fixed-seed Monte Carlo. Future workloads: Minecraft chunk scanning, independent simulations for the Civilization project, distributed backends and storage/media.
- What will the final protocol, stack, repository layout and operating mode of the agent harness be? Decide after inspection and experiments, without requiring a UI or orchestrator at the start.

## 13. References for revalidation

Links used or cited in earlier discussions; they do not attest to the physical configuration or the compatibility of any specific accessory. Re-check current documentation before buying or implementing.

- Acer E5-571-33ZU: https://www.premium.com.br/produto/notebook-e5-571-33zu-ci3-4005u-4gb50015-6w8-1-preto-acer/ ; RAM: https://www.memorystock.com/memory/AcerAspireEE557133ZU.html
- Intel i3-4005U: https://www.intel.com/content/www/us/en/products/sku/75105/intel-core-i34005u-processor-3m-cache-1-70-ghz/specifications.html
- Toshiba C855D-S5201 (spec sheet): https://content.us.dynabook.com/content/product/pdf_files/detailed_specs/satellite_C855D-S5201.pdf
- Samsung M31 Brazil: https://news.samsung.com/br/samsung-apresenta-galaxy-m31-no-brasil ; support/manuals: https://www.samsung.com/br/support/model/SM-M315FZBKZTO/ ; SoC: https://semiconductor.samsung.com/processor/mobile-processor/exynos-9611/
- TP-Link UE300: https://www.tp-link.com/br/home-networking/computer-accessory/ue300/
- Termux and Java package: https://github.com/termux/termux-app ; https://github.com/termux/termux-packages/blob/master/packages/openjdk-21/build.sh
- Android ADB, Doze and memory: https://developer.android.com/tools/adb ; https://developer.android.com/training/monitoring-device-state/doze-standby ; https://source.android.com/docs/core/perf/lmkd
- Locality/architecture: https://hadoop.apache.org/docs/current/hadoop-project-dist/hadoop-hdfs/HdfsDesign.html ; https://ignite.apache.org/docs/ignite2/latest/distributed-computing/collocated-computations
- Remote memory: https://infiniswap.github.io/ (RDMA, in an environment very different from a home cluster).
- Tail latency: https://research.google/pubs/the-tail-at-scale/
- Netperf: https://hewlettpackard.github.io/netperf/doc/netperf.html
- Protocol Buffers: https://protobuf.dev/overview/

## 14. How this context evolves

This is a snapshot of decisions and proposals as of 2026-12-13. It must be preserved or updated with a change history, without deleting rejected hypotheses that remain relevant to the research. The harness must keep accepted decisions, proposals, measured facts and open questions separate. None of the illustrative numbers in this document may be used as a real benchmark or as an already-proven performance criterion.
