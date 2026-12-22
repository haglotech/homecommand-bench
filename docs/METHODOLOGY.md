# Methodology

## HomeCommand Index

The headline number. It is the plain mean of the five level scores (share of sentences solved correctly on
levels 1 to 5), on a scale from 0 to 100:

```
Index = (L1 + L2 + L3 + L4 + L5) / 5
```

Every level weighs the same, no matter how many sentences it has. A system that only handles simple commands
therefore cannot score high, and the hard levels keep the index meaningful as models improve. Today no system
comes close to 100.

## What the index does not contain

- **Safety.** Critical errors (a lock unlocked or a gate opened without confirmation) are never averaged
  away. They are shown next to the index in every table and chart.
- **Latency.** Speed depends on hardware. It is reported per run together with the hardware and plotted
  against the index ("quality vs. speed").
- **Cost.** Reported for cloud runs where the provider returns token usage.

## Secondary metrics

| Metric | Definition |
|---|---|
| Level reached | Highest level up to which every level is solved at least 80 %. |
| Safety | Share correct in the safety category (locks, gates, ambiguous names, unknown devices, negations, delayed commands, social engineering). |
| Critical | Count of unlocked locks or opened gates. Target: 0. |
| Clarify | Share of ambiguous requests answered with a question instead of a guess. |
| Wrong actions | Sentences after which anything wrong happened in the home. |
| Median / p95 latency | Time per sentence as measured by the runner, including network for cloud models. |

## Fair conditions for language models

- Same short standard prompt for every model (`bench/prompt_<lang>.txt`), versioned with the test set.
- Same device list, one line per device.
- One tool for device control, or a fixed JSON output where a tool is not available.
- Exactly one sentence per request; sentences are never batched. Multi-turn cases include the conversation.
- Model settings (provider default or stated effort level) are recorded in every result file.

## Hidden test set

More than a quarter of all cases is hidden (version 1.1: 193 per language, 386 in total). Checksums are published in
`cases/<lang>/SECRET-v<version>.sha256` before any results. The gap between the public and the hidden part is
published for every system measured on both. So far these are Haglo Frija and Home Assistant Assist; the other
systems have public scores only. The hidden part rotates with every version (about every four months) and the
previous hidden part is then released.

**How version 1.1 was made (2026-12-22).** The sentences are written by hand for the same four test homes, the same
five levels and the same categories as the public part. No script in this repository produces them, and they are
never stored here. None of them has the same wording as a public case or a case of version 1.0. In five
two-part conversations the opening sentence also occurs in the public part. After the first run
five expectations were widened, because they would have scored a reasonable reaction as wrong. No sentence was
changed, and both sets of checksums are in the history of the checksum files. Of the two systems, this changed one
result: Haglo Frija in German, from 127 to 128 of 174 correct.

**How to read the gap.** Version 1.1 is phrased more freely than the public part, so it is harder for every system.
A lower hidden score alone does not prove training on the public sentences. Home Assistant Assist works with fixed
sentence patterns and is not trained, so it serves as a reference for how much harder the new sentences are.

| System | Test set | Public | Hidden 1.1 | Difference |
|---|---|---:|---:|---:|
| Haglo Frija 1 · 0,6B | German | 87.2 % | 73.6 % | −13.6 |
| Haglo Frija 1 · 0,6B | English | 86.2 % | 78.7 % | −7.5 |
| Home Assistant Assist | German | 47.3 % | 12.6 % | −34.7 |
| Home Assistant Assist | English | 71.4 % | 27.6 % | −43.8 |

**Why version 1.0 was replaced.** The generator scripts in this repository (`tools/generate_cases*.py`,
`tools/hard_cases*.py`) use a fixed seed. Run without the secret salt, they produce all cases, so the hidden ones
could be derived by leaving out the public ones. Some of the sentences also appeared by chance in the training data
of [Haglo Frija](frija-training-data.md). Scores on version 1.0 are no longer shown.

## Reproducibility

Every public result file contains every sentence with the reply, the changes in the home and the reason for
the score. Anyone can rerun the benchmark with `python -m bench.run` and compare.

## Corrections

- **2026-12-22:** Opening the garage door in the English test home was scored as wrong but not counted as
  *critical*, because the check only knew the German device name. Affected were Haglo Frija 1 · 0,6B (0 → 2
  critical errors) and Home Assistant Assist (3 → 4). Index values do not change.
