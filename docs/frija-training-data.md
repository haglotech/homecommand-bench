# Haglo Frija – where the training data comes from

HAGLO publishes HomeCommand Bench and also measures its own local model in it. To make that comparison
trustworthy, this page states what Frija is and what it was trained on.

| | |
|---|---|
| Model | Haglo Frija 1 · 0,6B (model ID `haglo-frija-1-0.6b`, released 2026-12-18; first published as “HAGLO Frija 1.0”) |
| File | GGUF, Q8_0, 639 MB, sha256 `94187aff…` (internal build 1.0.2) |
| Base model | Qwen3-0.6B by the Qwen team (Apache-2.0), fine-tuned by HAGLO and merged into one model file |
| Training data | 14,099 German smart-home commands with the intended device actions, plus 404 validation examples |
| Language | Trained on German only; measured on both test sets |
| Runs on | CPU, no GPU needed (measured with 4 threads) |

**Separation from the benchmark.** The training data was created in October 2026. The benchmark test sets
were written afterwards, in December 2026, from scratch. No benchmark sentence – public or hidden – was part
of the training data. The public-vs-hidden comparison in the results table is the independent check: a model
trained on the public sentences would score clearly lower on the hidden ones.

**Rules plus model.** Frija combines fast rules for simple commands with the model for everything else.
The leaderboard lists Frija as shipped, that is rules plus model.

## Versions

Frija is versioned like other model families: a public name with major and minor number, a model ID
for configuration files and a release date. Each published result names the exact version it measured.

| Name | Model ID | Released | Internal build | Notes |
|---|---|---|---|---|
| Haglo Frija 1 · 0,6B | `haglo-frija-1-0.6b` | 2026-12-18 | 1.0.2 | Trained on German only. First published as “HAGLO Frija 1.0” (model ID `haglo-frija-1-0`); raw result files keep that name |
| Haglo Frija 1 · 2B | `haglo-frija-1-2b` | 2026-12-21 | 1.1 | German and English. Qwen3.5-2B with LoRA on the bilingual Frija 1.1 data, measured as GGUF Q8_0 on CPU (4 threads) |
| Haglo Frija 1 · 0,8B / 4B | `haglo-frija-1-0.8b`, `-4b` | upcoming | – | German and English. Results are added when measured |
