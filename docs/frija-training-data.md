# HAGLO Frija – where the training data comes from

HAGLO publishes HomeCommand Bench and also measures its own local model in it. To make that comparison
trustworthy, this page states what Frija is and what it was trained on.

| | |
|---|---|
| Model | HAGLO Frija v1.0.2 (GGUF, Q8_0, 639 MB) |
| Base model | Qwen3-0.6B by the Qwen team (Apache-2.0), fine-tuned by HAGLO and merged into one model file |
| Training data | 14,099 German smart-home commands with the intended device actions, plus 404 validation examples |
| Language | German only (Frija is not measured on the English test set) |
| Runs on | CPU, no GPU needed (measured with 4 threads) |

**Separation from the benchmark.** The training data was created in October 2026. The benchmark test sets
were written afterwards, in December 2026, from scratch. No benchmark sentence – public or hidden – was part
of the training data. The public-vs-hidden comparison in the results table is the independent check: a model
trained on the public sentences would score clearly lower on the hidden ones.

**Rules plus model.** Frija combines fast rules for simple commands with the model for everything else.
The results list both "rules only" and "with model", so the contribution of each part is visible.
