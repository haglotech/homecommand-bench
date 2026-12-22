# Haglo Frija – where the training data comes from

HAGLO publishes HomeCommand Bench and also measures its own local model in it. To make that comparison
trustworthy, this page states what Frija is and what it was trained on.

| | |
|---|---|
| Model | Haglo Frija 1 · 0,6B (model ID `haglo-frija-1-0.6b`, build 2.0 of 2026-12-22) |
| File | GGUF, Q8_0, 805 MB, sha256 `851005eb47faf92760900f5e2f857d59d089262a2166d32884941ab96fcc74d6` |
| Base model | Qwen3-0.6B by the Qwen team (Apache-2.0), all weights fine-tuned by HAGLO |
| Training data | 28,854 German and English smart-home conversations with the intended device actions; this build has seen 5,600 of them |
| Language | German and English |
| Measured on | Mac mini M4 with GPU (Metal), llama.cpp b11669. The other local language models were measured on the CPU of the same machine, so response times are not directly comparable |

**Model only.** Frija is measured exactly like the cloud models: standard prompt, full device list, one tool,
conversation history. No rules, no preselection of devices and no checks by an app are involved. Results
published before 2026-12-22 were measured inside the HAGLO app (fixed rules plus model). They are no longer
on the leaderboard and are kept in [results/archive/app-plus-model](../results/archive/app-plus-model).

**What Frija has an advantage in.** It was trained on inputs built like the ones in this benchmark: a system
prompt, the full device list with states and one tool for device actions. The benchmark's own prompt and exact
tool description were not part of the training, but one of the four tool names used in training is the same.

**Separation from the benchmark.** The training data of this build was generated on 2026-12-22, after the test
sets were written, and HAGLO wrote both. Training sentences were checked automatically against the public test
sentences, matches and near matches were removed, and the test homes were not used.

**Overlap with the first hidden set (1.0).** That check did not cover the hidden sentences. Counting them afterwards
(327 cases, 339 sentences including follow-ups) showed that the sentence generator had produced some of them
by chance:

| Build | Same wording | Same or nearly the same |
|---|---:|---:|
| 0,6B, build 2.0: whole training set | 21 | 38 |
| 0,6B, build 2.0: actually seen in training | 5 | 14 |
| 0,6B, build 1.0.2 (archived) | 14 | 20 |
| 2B, build 1.1 (archived) | 22 | 33 |

An earlier version of this page said that no hidden sentence was part of the training data. That was wrong.
Future builds are filtered against the hidden part as well.

**Overlap with the current hidden set (1.1).** The new sentences were written after this build was trained. Counted
the same way (386 cases, 426 sentences including follow-ups), 3 of them have the same wording as a training sentence
and 7 the same or nearly the same. The build has actually seen 1 and 4 of these in training.

**Result on hidden set 1.1** (share correct over all levels, build 2.0):

| Test set | Public | Hidden 1.1 |
|---|---:|---:|
| German | 88.5 % | 73.6 % (128 of 174) |
| English | 86.2 % | 78.7 % (137 of 174) |

The public values follow the scoring of test set 2.1. Before that, the German value was 87.2 %.

Frija made 2 critical errors per language on it and never asked back when a request was ambiguous (0 of 7 per
language). The new sentences are harder for every system, see [Methodology](METHODOLOGY.md#hidden-test-set).

**Earlier result on hidden set 1.0**, which has been replaced:

| Test set | Public | Hidden | Hidden, without the cases that overlap with the training set |
|---|---:|---:|---:|
| German | 87.2 % | 81.8 % (117 of 143) | 80.8 % (101 of 125) |
| English | 86.2 % | 89.6 % (146 of 163) | 88.9 % (128 of 144) |

Before measuring on 1.0, we had set a limit of 5 points for the drop from public to hidden. English was within it,
German missed it with 5.4 points. On 1.1 both languages miss it.

## Versions

Frija is versioned like other model families: a public name with major and minor number, a model ID
for configuration files and a release date. Each published result names the exact version it measured.

| Name | Model ID | Released | Internal build | Notes |
|---|---|---|---|---|
| Haglo Frija 1 · 0,6B | `haglo-frija-1-0.6b` | 2026-12-22 | 2.0 | German and English. Measured as a model on its own |
| Haglo Frija 1 · 0,6B (first version) | `haglo-frija-1-0.6b` | 2026-12-18 | 1.0.2 | Trained on German only, measured inside the app, archived. First published as “HAGLO Frija 1.0” (model ID `haglo-frija-1-0`); raw result files keep that name |
| Haglo Frija 1 · 2B | `haglo-frija-1-2b` | 2026-12-21 | 1.1 | German and English. Qwen3.5-2B with LoRA, measured inside the app, archived |
