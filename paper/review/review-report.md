# Elephant-Goldfish review of main.tex (commit f4a9999)

**Method.** Eight "goldfish" reviewers checked the paper against the course template in `template-requirements.md`. None of them saw the conversation that wrote the paper. Seven used the EGM structural reviewer (Sonnet), one per template section; the eighth used the EGM comprehension reviewer, reading the whole paper as a newcomer. The elephant (the session that wrote the paper) then checked each finding against the paper and the data. The last column gives that verdict.

Severity: **B** = blocker (fails a template requirement, or visible in the PDF), **M** = major, **m** = minor. Line numbers refer to main.tex at f4a9999.

## 1. Template compliance at a glance

| Template part | Status | Main gap |
|---|---|---|
| Abstract (2–3 sentences) | Not met | About 9 sentences |
| Intro: Context, Problem, Motivation | Met | — |
| Intro: Goals | Partly | A research question stands in for Goals; contributions are not listed |
| Intro: Outline | Met | A section range (2–4) is used instead of one clause per section |
| Background | Partly | IPC, memory stall, skin temperature, throttling, NPB classes A/B/W are undefined |
| Related Work | Partly | Most works lack a stated limitation; no closing gap statement |
| Section 4 (method, results) | Met | Benchmark choice and some thresholds unjustified; small data gaps |
| Forthcoming: remaining work + objectives | Partly | A list of next steps, without objectives |
| Forthcoming: chronological plan | **Not met** | No plan or dates anywhere |
| Conclusions: contributions | Partly | Results are summarised but not framed as contributions |
| Conclusions: self-assessment | **Not met** | Missing |
| Conclusions: main difficulties | **Not met** here | They are in Lessons, but Conclusions does not refer to them |
| References | **Not met** | `[verify]` notes print in the PDF; surname-only and "and others" authors |

## 2. Findings

| # | Sev | Where | Finding | Elephant check | Suggested fix |
|---|---|---|---|---|---|
| 1 | B | references.bib l.13, l.99 | bailey1991npb and xiao2026trinity contain bold `\textbf{[verify]}` notes, which print in the reference list | Confirmed | Complete both entries and remove the notes |
| 2 | B | references.bib | Authors given as surnames or "and others" (Chronaki, Sang, Xiao, Löff, Bailey, and several more); most entries lack pages and DOI | Confirmed (the bib header says so) | Complete the entries from the papers (DOI lookup) |
| 3 | B | §8, l.668–719 | No chronological plan, no self-assessment, no discussion of difficulties | Confirmed | Add a short plan (to the deadline), a self-assessment paragraph and a difficulties paragraph that points to §7 Lessons |
| 4 | B | Abstract l.30–47 | About 9 sentences against the required 2–3 | Confirmed | Cut to 3 sentences: what, on which system, why it matters (with the headline numbers) |
| 5 | M | §3, l.169–203 | Hermes/AAWS, Chronaki, Halpern/Muthukaruppan/Zhu, Trinity and SANI are cited without a limitation relative to this study; there is no closing gap statement | Confirmed | Add one clause per group and a 2-sentence gap paragraph |
| 6 | M | §3 | Missing strands: OpenMP loop scheduling on heterogeneous or NUMA systems; thermal-aware placement beyond zTT; benchmarking methodology | Plausible (the categories are real; no papers were named) | Add 1–2 verified citations per strand, or name the strands as out of scope |
| 7 | M | §1 Goals | No explicit goals or contributions; headline results appear only in the abstract | Confirmed | Rename to "Goals and research questions" and add a 3-item contributions list |
| 8 | M | §2 Background | IPC, memory-stall cycles, skin temperature, throttling/DVFS, NPB classes A/B/W undefined; "in-order" used from the title onward | Confirmed | Add a "Measures" paragraph and one sentence each on skin temperature and NPB classes |
| 9 | M | Abstract l.45–46, §6 l.619–622 | "Ten times" compares a per-run cost (+20% without the prime core) with the hourly trim (about 2%); a reader can take it as block cost (+6.9% C, +11.2% G36) | Partly valid: both are per-run slowdowns, so the comparison holds, but the wording is ambiguous and single-block | Say "each run without the prime core is about 20% slower, against about 2% from throttling (single blocks)" |
| 10 | M | §6 l.593–596 | C's 40-run block (11.38 vs 9.49 s) is cited but not tabulated | Confirmed | Add the short-block numbers to a table, or cite them as text-only |
| 11 | M | §6 l.612 | "The guard costs nothing" rests on G38 never engaging | Confirmed | "costs nothing while it does not engage" |
| 12 | M | §6 l.615–618 | "Oscillates" and "about 1.5 °C lower" are not quantified; Table 4 max skin differs by 0.9 °C | Plausible | Give C's skin range after its first move and G36's settled range |
| 13 | M | §4 l.236–240 | No stated reason for EP and CG, nor for which class is used where (A cool, B sustained, W counters) | Partly: EP/CG are motivated in §1/§2 as opposite extremes; the class rationale is missing | One sentence: class A for short independent runs, B for runs long enough for 8–10 s thermal readings, W for counters |
| 14 | M | §4 l.287–293 | Guard parameters (3 min warm-up, 5 min window, 0.2/0.5/2 °C) are not justified | Confirmed; the text says they were tuned offline on earlier traces | State that they are heuristics tuned on replayed traces |
| 15 | m | §6 l.518 | "B's median rose by 1.5–2%": window medians give +0.9% to +1.8% | Confirmed | "by 1–2%" |
| 16 | m | §7 l.663 | CG 8 threads 0.81–0.83 s conflicts with Table 1 (0.94 s default) | Confirmed: a different configuration | Name the configuration (pinned, equal split) |
| 17 | m | §5 l.355 vs l.364 | 7.8× (times) against 7.6 (cycles × clock) | Valid: different sources | Say "≈7.6, close to the measured 7.8" |
| 18 | m | §5 Table 3 | Counters for EP use class W, the rest class A | Confirmed | Say why (counter run length) in the caption |
| 19 | m | §2 Fig. 1 | Figure shows cpuset layout, DSU and the C/G thresholds, which the text does not mention before the figure | Confirmed | One sentence on cpusets; the rest is defined in §4 |
| 20 | m | §1 l.73 | Problem points to Lessons for the 38 °C claim; the evidence is in Exp II | Confirmed | Cite both |
| 21 | m | §4 l.257 | Runner cooldown limits are only given per experiment | Confirmed (by design) | "(values per experiment below)" |
| 22 | m | §8 l.684 | "extend to CG": CG is in Exp I, but not sustained | Confirmed | "CG under sustained load" |
| 23 | m | various | adb, taskset, ADPF, Mann–Whitney/Holm/A12 not glossed | Confirmed | Expand ADPF; one clause for the statistics |

## 3. Findings rejected after checking

- **Exp III total "should be about 1,240 s".** The reviewer multiplied medians by counts. A run that C moves mid-run is only partly slowed, so the mean of the moved runs is below their median, and the total (1,221.8 s, summed from the data) is correct. A median of 9.52 s with 54 of 120 runs slow is also consistent, because 54 < 60.
- **"Heating rate 0.21 °C/run ≠ 1.23 °C/min".** The per-minute rate is per wall-clock minute, which includes the runner's per-run overhead.
- **"Seeds 20261209–11 postdate the draft".** Seeds are labels, not dates.
- **"40 runs take 6.3 min, not 7–9".** 7–9 minutes is wall-clock time across B, A and C, overhead included.
