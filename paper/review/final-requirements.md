# Final paper requirements (PPC project statement 2026/27, as given by the professor)

This replaces `template-requirements.md`, which described the proposal/progress format (with Background, a chronological plan and a self-assessment). Those parts are not required in the final paper.

## Format
- Short double-column conference format (course LaTeX template), **at most 5 pages plus up to 2 pages of references** in the statement. **Confirmed on Moodle: 8 pages of content + 2 of references (10-page PDF), due Tue 8 Dec 2026, 23:59.**
- Share a git repository with the paper (source + PDF), the source code and the data. A public repository is enough if its link is in the report. The delivery commit must carry the tag `submitted` and be made before the deadline. The project must be runnable and the results reproducible from what is submitted.
- AI use must be disclosed, and the author must be able to explain every part.

## Required sections (at least)
1. **Introduction**: context of the problem, with
   - Motivation: why the question matters (one paragraph);
   - Research Questions.
2. **Related work**: at least 6 sources; what is known and what this study adds.
3. **Methodology**: what was built or modified, **what was varied (independent variables), what was held constant**.
   - Experimental setup: hardware, OS, runtime/compiler versions, **number of repetitions (justified)**, **warm-up strategy**; everything needed to reproduce.
4. **Results**: plots (boxplots/scalability curves), **the statistical test and why**, **effect size**, **p-value**; tables in specific cases.
5. **Analysis / Discussion**: what the reader learns from the data.
6. **Threats to validity**: single machine, noise, small N, generality.
7. **Conclusion**: answer the research questions explicitly, with **Future Work**.

## Grading (paper, out of 20)
| Criterion | Points | Asks for |
|---|---|---|
| Motivation | 1.5 | Clear, specific, falsifiable question |
| Related work | 1.5 | Awareness of existing knowledge |
| Methodology | 3 | Right variables isolated, right thing measured |
| Experimental rigor | 4 | Enough repetitions, warm-up handled, environment controlled and reported |
| Results | 4.5 | Correct test for the data shape, effect size, plots that support the claim |
| Analysis | 3 | Deep discussion of the impact of the results |
| Threats to validity | 1 | Honest, specific |
| Writing/reproducibility | 1.5 | Clear; code and data actually reproduce it |

Presentation: about 5–8 minutes plus about 3 minutes of questions, graded 0–1 as a **multiplier** on the paper grade.

## Dates in the statement
Final paper 02 Dec 2026; presentations 03–04 and 10–11 Dec 2026.
