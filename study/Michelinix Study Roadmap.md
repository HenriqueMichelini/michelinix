# Michelinix study roadmap

Start with **benchmark design and wired networking**. The first question I want to answer is whether adding a node saves enough compute time to pay for moving data, coordinating work, and waiting for the slowest partition.

## 1. Benchmark design

- Study equivalent workloads, output verification, warmup, repeated trials, cold and warm caches, and median, p95, and p99 latency.
- **Decision I want to make.** Is a change repeatably faster? Does the cluster beat the fastest eligible single node on the same work? Track completion time, throughput, and usable capacity as separate outcomes.
- **Practice.** Run `EXP-001` and compare persistent TCP with reconnecting for each echo. Look at the median, p99, and spread across runs. The experiment is in `docs/experiments/EXP-001.md`.
- **Read.** [The Tail at Scale](https://research.google/pubs/the-tail-at-scale/)

## 2. Wired networking and TCP

- Study Ethernet link negotiation, IP routing, USB tethering, TCP connection reuse, round-trip time, useful throughput, and queueing under load.
- **Decision I want to make.** Can the Galaxy M31 use the intended wired path? Would a different adapter improve the workload enough to justify buying it?
- **Practice.** Read `docs/experiments/EXP-002.md` and list what would prove that traffic took the intended route. Compare connection reuse and reconnecting on the same path before comparing different links.

## 3. Operating systems and hardware performance

- Study CPU scheduling, memory pressure, paging, sequential and random I/O, and thermal throttling. For the M31, study Android's rules for background processes.
- **Decision I want to make.** How much CPU, RAM, and storage can each device reliably contribute during a sustained job?
- **Read.** [Operating Systems: Three Easy Pieces](https://pages.cs.wisc.edu/~remzi/OSTEP/). Start with CPU Scheduling, Swapping, Hard Disk Drives, and Flash-based SSDs. Use `docs/hardware/inventory.md` to connect these topics to the actual devices.

## 4. Partitioning, scheduling, and data locality

- Study independent tasks, local aggregation, equal and weighted splits, workers pulling more tasks as they finish, and stragglers.
- **Decision I want to make.** Should I move the data or run the work where the data already lives? When does assigning work to a slower node make the whole job finish later?
- **Practice.** After the wired baseline, run the same deterministic partitioned workload on a single node, a pair, and all three. Verify the result in each case. Compare my 60/25/15 example with an equal split and weights based on measured throughput. See `tasks/ENG-004.md`.
- **Read.** [MIT's MapReduce lab](https://pdos.csail.mit.edu/6.824/labs/lab-mr.html)

## 5. Distributed memory, storage, and failure recovery

- Study explicit RAM partitions, quotas, eviction, storage placement, replication, checksums, and retries that can safely repeat an operation. Identify which data can be recomputed and which data needs durable storage and a tested restore.
- **Decision I want to make.** What happens to data and in-flight work when the phone disconnects? What state needs to live on the cluster so jobs keep running with the desktop off?
- **Practice.** Pick a workload and write down where its inputs, intermediate results, and final outputs live. For each, describe what happens if its node goes offline. The resource-management sections of `docs/PROJECT_CONTEXT.md` outline the options.

## Later topics

Revisit Kubernetes, consensus, and transparent remote RAM after the baseline and first distributed workload provide concrete problems to solve.
