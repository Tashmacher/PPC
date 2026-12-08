# Gap analysis: paper (826cac9) against the final project statement

## 1. Length: the biggest gap
The paper has about 6,100 words of prose plus 11 tables and figures (two of them full width). That is roughly 9–10 pages; the limit is **5 pages plus 2 of references**. A 5-page sigplan paper holds about 3,000–3,300 words with 5–6 floats, so about half the text must go.

Words per section today:

| Section | Words | Fate in a 5-page version |
|---|---|---|
| Abstract | 197 | Cut to about 120 |
| Introduction | 666 | About 350: context, motivation (one paragraph), RQs |
| Background | 722 | Not required: keep about 200 of essential terms, folded into Methodology |
| Related Work | 558 | About 350 (it needs 6 or more sources; we have about 25) |
| Setup and Method | 968 | About 650, plus an explicit variables paragraph (see 2) |
| Profile ("where each program wants to run") | 481 | About 250: becomes the derivation of B inside Methodology |
| Experiments I–III | 1,476 | About 900 in Results, about 300 in Discussion |
| Lessons | 324 | About 100: merge into Threats/Discussion |
| Forthcoming Work and Conclusions | 675 | About 250: answer RQ1/RQ2 explicitly, plus Future Work. The plan table, self-assessment and difficulties go (they were for the progress report) |

Floats: keep Table 1 (platform), the Exp I figure, the hour figure and the heat-control figure; merge Tables 2 and 3; cut or merge Tables 4–6. The **full-width architecture figure costs about half a page**. Either shrink it to one column (a simplified version) or keep it at full width and cut more text.

## 2. Required content that is missing or weak

| Rubric item (points) | Status | What to add |
|---|---|---|
| Methodology (3): independent variables, what is held constant | Implicit | A short paragraph or table. Varied: placement/strategy (A, B, C, G), program (EP, CG), thermal state (cool against sustained). Held constant: phone, build, NPB class per experiment, thread count per strategy, USB power, screen off, cooldown rules, barrier setting |
| Experimental rigor (4): justified repetitions, warm-up strategy | Repetitions not justified; warm-up not named | Why 30 runs (for example, Mann–Whitney power at this effect size, and stable CIs) and why 120-run and one-hour blocks. Warm-up: say there is none by design: every run is a fresh process after a cooldown to a fixed temperature, and NPB times only its timed section |
| Results (4.5): test and why, effect size, p-value | Done for Exp I | For Exp II/III there is no test, by design. Say so in Results, with the reason (one block per strategy). Optionally add within-block tests that are valid (for example, C's moved against unmoved runs), reported as within-block only |
| Threats to validity (1) | Scattered over "Limitations" paragraphs and Lessons | One dedicated section: single phone, single block per sustained strategy, room temperature not logged, vendor policy unreadable, 0.01 s timer, two programs, thermal readings every 8–10 s |
| Analysis (3) | Discussion paragraphs exist per experiment | One Analysis/Discussion section that pulls the three experiments together (why placement beats heat avoidance here; when it would not) |
| Conclusion | Exists | Answer RQ1 and RQ2 explicitly ("RQ1: …", "RQ2: …") |
| Writing/reproducibility (1.5) | The paper says "a public repository is being prepared" | Put the public repo link in the paper. The repo must hold code, data, paper source **and PDF**, with the tag `submitted` |
| AI disclosure | Present | Keep |

## 3. Repository and submission

- `github.com/Tashmacher/PPC` is public (the GitHub API returns 200).
- The paper lives only on the local branch `feature/paper`. The data, scripts and README are on `feature/predictive-guard`, and `main` is behind both.
- Submission needs one commit that holds code, data, paper source and the compiled PDF, tagged `submitted` and pushed. Overleaf has to produce the PDF; there is no LaTeX here.
- **Deadline:** the statement gives 02 Dec 2026 for the final paper, and today is 08 Dec 2026. Check whether you have an extension or a later date.

## 4. Presentation

5–8 minutes plus about 3 minutes of questions, graded 0–1 as a multiplier on the paper grade. `presentation-guide.md` assumed 15 minutes, so it needs a 6–7 slide version.
