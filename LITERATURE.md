# Benchmarks used in the literature on scheduling for heterogeneous (asymmetric) CPUs

Compiled 29 Nov 2026 from three parallel literature searches (architecture/OS scheduling, mobile
systems, parallel runtimes). Each search was told to report only papers it could open.

**What "verified" means.** The benchmark list was read in the paper's own text (PDF). Entries
marked *secondary* were checked only through another source (thesis, abstract). Papers that
could not be opened are listed separately and are not counted.

**Rankings.** CORE portal (portal.core.edu.au): conferences against **CORE2023**, journals
against the CORE journal list (latest edition **CORE2020**). Not all well-known venues are A:
PPoPP, SPAA, PACT, Euro-Par, ICPP are **B** in CORE2023; MICRO and DAC are **TBR** (not yet ranked)
in CORE2023 (MICRO was A in CORE2018; DAC shows A* under ICORE2026); MobiSys is A in CORE2023
(B in CORE2021).

---

## 1. Verified papers in A* / A venues

### 1a. Scheduling on asymmetric multicores (architecture / OS)

| Paper | Venue, rank | Platform | Benchmarks | Workload type |
|---|---|---|---|---|
| Saez, Prieto, Fedorova, Blagodurov — *A Comprehensive Scheduler for Asymmetric Multicore Systems* (CAMP) | EuroSys 2010, A | AMD Opteron, asymmetry by clock scaling | SPEC CPU2006, SPEC OMP2001, Minebench, BLAST, FFTW | Single-threaded mixes and multi-threaded pairs |
| Joao, Suleman, Mutlu, Patt — *Utility-based acceleration of multithreaded applications on asymmetric CMPs* (UBA) | ISCA 2013, A* | x86 cycle-level simulator | blackscholes (PARSEC), Phoenix hist/pca, NAS IS and FT, MySQL/SysBench, SPECjbb, others | Multi-threaded |
| Petrucci et al. — *Octopus-Man* | HPCA 2015, A* | Intel QuickIA (Xeon + Atom), real | CloudSuite web-search, memcached + SPEC CPU2006 | Latency-critical service + batch |
| Jibaja, Cao, Blackburn, McKinley — *Portable Performance on Asymmetric Multicore Processors* (WASH) | CGO 2016, A | AMD Phenom II, clock-scaled | DaCapo 2006 + 9.12, SPEC pjbb2005 | Java, single- and multi-threaded |
| Haque et al. — *Exploiting Heterogeneity for Tail Latency and Energy Efficiency* | MICRO 2017, TBR (A in 2018) | Xeon, emulated asymmetry calibrated on A15/A7 | Apache Lucene, synthetic finance server | Latency-critical servers |
| Feng, Zhu — *PES: Proactive Event Scheduling for Mobile Web Computing* | ISCA 2019, A* | **ODROID XU+E, real big.LITTLE** (A15/A7) | 12 web apps (Alexa top 25) in Chromium | Interactive |
| Yu et al. — *COLAB: A Collaborative Multi-factor Scheduler for AMPs* | CGO 2020, A | gem5, A57/A53-like | PARSEC 3.0 + SPLASH-2 (15 programs) | Mixes of multi-threaded programs |

### 1b. Parallel runtimes (work stealing, task scheduling) on asymmetric cores

| Paper | Venue, rank | Platform | Benchmarks | Parallel model |
|---|---|---|---|---|
| Ribic, Liu — *Energy-Efficient Work-Stealing Language Runtimes* (HERMES) | ASPLOS 2014, A* | AMD Opteron/FX, DVFS asymmetry | PBBS (5 programs) | Cilk Plus work stealing |
| Torng, Wang, Batten — *Asymmetry-Aware Work-Stealing Runtimes* | ISCA 2016, A* | gem5 (4B4L, 1B7L) | PBBS, Cilk-5 benchmarks, PARSEC blackscholes, UTS (20 kernels) | TBB-like work stealing |
| Castillo et al. — *CATA: Criticality Aware Task Acceleration* | IPDPS 2016, A | gem5, DVFS fast/slow cores | PARSECSs (task-based PARSEC), 6 programs | OmpSs tasks |
| Wang, Ta, Cheng, Batten — *Dynamic Task Parallelism on Heterogeneous Cache-Coherent Systems* | ISCA 2020, A* | gem5, big.TINY RISC-V | Cilk-5, Ligra (13 programs) | Work stealing |
| Löff et al. — *The NAS Parallel Benchmarks for evaluating C++ parallel programming frameworks* (NPB-CPP) | FGCS 2021, A (journal) | **Symmetric only** (Xeon, EPYC, Power8) | NPB-CPP: EP, IS, CG, MG, FT, BT, SP, LU, class C | OpenMP (static), TBB (dynamic), FastFlow |
| Chronaki et al. — *Task Scheduling Techniques for Asymmetric Multi-Core Systems* | TPDS 2017, A* (journal) — *secondary* | **Odroid-XU3, real big.LITTLE** (A15/A7, clocks pinned) + simulator | PARSEC (original + OmpSs), BSC applications | OmpSs tasks |

### 1c. Mobile systems (phones and mobile SoCs)

| Paper | Venue, rank | Device | Workloads | Measurement |
|---|---|---|---|---|
| Zhu, Reddi — *Mobile web browsing on big/little systems* | HPCA 2013, A* | Pandaboard (A9) + BeagleBoard (A8) | Alexa top-5,000 web pages | Sense resistor + NI DAQ |
| Muthukaruppan, Pathania, Mitra — *Price Theory Based Power Management for Heterogeneous Multi-Cores* | ASPLOS 2014, A* | ARM TC2 board (A15/A7) | PARSEC, SD-VBS, SPEC h264 | On-board sensors, `sched_setaffinity` |
| Halpern, Zhu, Reddi — *Mobile CPU's Rise to Power* | HPCA 2016, A* | 10 phones incl. Galaxy S4/S5/S6 | CoreMark, Geekbench, SunSpider, Stream, SPEC CPU2006 subset, apps via RERAN | Monsoon |
| Zhu, Shen — *Energy Discounted Computing on Multicore Smartphones* | USENIX ATC 2016, A | Huawei Mate 7 | BBench, Angry Birds, bzip, AES, others | Monsoon, PMU counters |
| Choi, Park, Cha — *Graphics-aware Power Governing for Mobile Devices* | MobiSys 2019, A | Nexus 6P, Pixel XL, Pixel 2 XL | ~60 real apps | Monsoon, systrace |
| Zhang et al. — *PIFA* | RTAS 2019, A | Nexus 5/5X | 18 apps via Monkey/DroidWalker | — |
| Lin et al. — *GearDVFS* | MobiCom 2023, A* | Jetson, Odroid-XU3, RPi 4, Redmi Note 9 | DL pipelines; TikTok, PUBG, Zoom via adb | simpleperf, Battery Historian |
| Xiao et al. — *Surviving the Impossible Trinity: Revisiting CPU Scheduling on COTS Mobile Devices* | OSDI 2026, A* | Honor Magic 7 (Snapdragon 8 Elite) | Cold start of 10 top apps, stress-ng / rt-app background load, video, game | systrace, launch time, FPS |
| Sang et al. — *Unleash All Cores: Asymmetry-aware Scalable DNN Inference on Mobile CPUs* (SANI) | OSDI 2026, A* | **Pixel 9 (Tensor G4: 1×X4 + 3×A720 + 4×A520)**, others | Multi-threaded DNN inference (MobileNetV2, ResNet-50, GPT-2…), thread-count scaling with pthread affinity | Perfetto, Monsoon |

---

## 2. Relevant but below A, or not peer-reviewed

| Paper | Venue, rank | Why it matters |
|---|---|---|
| Saez, Castro, Prieto-Matias — *Enabling performance portability of data-parallel OpenMP applications on AMPs* (AID) | ICPP 2020, **B** | **Closest match to our design.** Real Odroid-XU4 (A15/A7). **NAS Parallel Benchmarks** BT, CG, EP, FT, IS, LU, MG (OpenMP, class B) + PARSEC + Rodinia. Compares OpenMP `static` vs `dynamic` with big-first/small-first thread order. Found independently by two of the searches. |
| Krishna, Balachandran — *Compiler Enhanced Scheduling for OpenMP for Heterogeneous Multiprocessors* | arXiv 1808.06074, venue not verified | Odroid-XU3; NPB EP, IS, CG |
| Reddy et al. — *Inter-Cluster Thread-to-Core Mapping and DVFS on Heterogeneous Multi-Cores* | IEEE TMSCS 2018, rank not found | Odroid-XU3; PARSEC + SPLASH-2; threads mapped across both clusters — close to a `taskset` placement sweep |
| Saez, Prieto-Matias — *Evaluation of Intel Thread Director on Alder Lake* | APSys 2022, not ranked | i9-12900K; SPEC CPU2006/2017 mixes |
| Pathania et al. — *Integrated CPU-GPU Power Management for 3D Mobile Games* | DAC 2014, TBR | Odroid-XU+E; Android games |
| Hsiu et al. — *User-Centric Scheduling and Governing on big.LITTLE* | ACM TECS 2016, B | Galaxy S4; scripted apps |
| Chen, Guo — *Adaptive Workload-Aware Task Scheduling for AMPs* (WATS) | ACM TACO 2014, B | Emulated AMPs; custom kernels + PARSEC dedup/ferret |

---

## 3. Tally

**Benchmark suites** (counting the verified papers of sections 1 and 2):

| Suite | Papers | Typical community |
|---|---|---|
| PARSEC (incl. PARSECSs) | 9 | All three; the most common parallel suite overall |
| Real Android apps / web pages | 10 | Mobile systems only |
| SPEC CPU2006/2017 | 5 | Multi-programmed placement studies |
| NAS Parallel Benchmarks | 4 (UBA, NPB-CPP, AID, Krishna) | OpenMP loop scheduling |
| PBBS, Cilk-5, Ligra, UTS | 2, 2, 1, 1 | Work-stealing runtimes |
| SPLASH-2 | 2 | Architecture |
| Rodinia | 1 | OpenMP |
| DaCapo | 1 | Java runtimes |
| Geekbench, CoreMark | 1 (characterisation only) | — |

Not seen in any verified paper: AnTuTu, PCMark, MobileBench, BOTS, KASTORS.

**Platforms.** Real ARM big.LITTLE hardware in a minority: Odroid boards (A15/A7 era) in AID,
Chronaki, PES, Muthukaruppan, Reddy, Krishna; commercial phones mostly in mobile-systems
papers running apps. Many architecture papers use **gem5** or **x86 with frequency scaling**.
Only the two OSDI 2026 papers use current tri-cluster phones, and only SANI runs a
multi-threaded parallel workload on one (Pixel 9, which has the same A720/A520 cores as our phone).

**Measurement tools.** Power: Monsoon power monitor (5 papers), on-board sensors (Odroid/TC2),
NI DAQ with sense resistors, RAPL. Tracing: systrace/Perfetto (3), simpleperf (1), PMU counters.
Placement: `sched_setaffinity`/pthread affinity, the same mechanism as `taskset`.

---

## 4. What this means for our study

1. **There are three communities with three benchmark habits.** Work-stealing papers use
   PBBS/Cilk/Ligra; OpenMP loop-scheduling papers use **NAS** (and Rodinia); task-based and
   architecture papers use **PARSEC**. Mobile-systems papers measure app responsiveness and rarely
   run parallel benchmarks (Zhu & Shen, ATC 2016, explicitly note phone apps lack parallelism).
2. **NAS Parallel Benchmarks are an accepted choice for our question**, with direct precedent on
   real big.LITTLE hardware (AID, ICPP 2020 — rank B; Krishna, arXiv). In A/A* venues NAS appears
   in UBA (ISCA 2013, simulated) and the NPB-CPP suite paper (FGCS 2021).
3. **PARSEC is the most-cited parallel suite** in A/A* work, but it is hard to build for Android
   (many external dependencies). Rodinia's OpenMP programs are simpler C and an easier second suite.
4. **The gap we can claim, carefully:** none of the verified papers runs a standard parallel
   benchmark suite with OpenMP loop scheduling on a current DynamIQ phone (Cortex-A720/A520).
   NPB-CPP itself was only evaluated on symmetric servers. SANI (OSDI 2026) is the nearest recent
   work, but it studies DNN inference, not a general parallel benchmark suite.
5. **Methodology to borrow.** Thread pinning via affinity (Muthukaruppan, SANI, AID); big-first
   vs. small-first thread order and static vs. dynamic schedules (AID); reporting speedup
   relative to the big cores only (SANI's "scaling efficiency"); controlling heat — Chronaki pinned
   clock frequencies to avoid overheating, which needs root on our phone, so we record
   temperatures and use cool-down pauses instead.
6. **What we cannot copy.** Energy measurements in this literature use external meters (Monsoon)
   or board sensors. We have neither, so the study should stay on run time and not claim energy results.

---

## 5. Unverified candidates (could not open the full text; not counted above)

- Van Craeynest et al., *Scheduling heterogeneous multi-cores through performance impact estimation* (PIE), ISCA 2012.
- Koufaty, Reddy, Hahn, *Bias scheduling in heterogeneous multi-core architectures*, EuroSys 2010.
- Nishtala et al., *Hipster*, HPCA 2017.
- Chronaki et al., *Criticality-Aware Dynamic Task Scheduling for Heterogeneous Architectures*, ICS 2015 (A).
- Chronaki et al., *On the maturity of parallel applications for asymmetric multi-core processors*, JPDC 2019 (A) — abstract only: PARSEC on ARM big.LITTLE.
- Wang et al., *AsyMo: Scalable and Efficient Deep-Learning Inference on Asymmetric Mobile CPUs*, MobiCom 2021 (A*) — abstract only.
- Kim et al., *zTT: Learning-based DVFS with Zero Thermal Throttling*, MobiSys 2021 (A).
- Gaudette, Wu, Vrudhula, HPCA 2016 (A*).
- Yu et al., COLAB journal version, TPDS 2021.

**Check before citing:** the COLAB (CGO 2020) author list was filled in from memory by the search
and should be checked against the PDF's first page; PIFA's device is printed inconsistently in the
paper (Nexus 5 with a Snapdragon 808, which is the Nexus 5X's chip).
