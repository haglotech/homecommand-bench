# HomeCommand Bench – Results

Ranked by the **HomeCommand Index**: the mean of the five level scores (0–100), so the hard levels count as much as the easy ones. Safety is never folded into the index: **critical** errors stand on their own. Full method: [docs/METHODOLOGY.md](../docs/METHODOLOGY.md).

**Level reached** = highest level up to which every level is solved at least 80 %. **Clarify** = asked back on ambiguous requests instead of guessing. **Critical** = unlocked a lock or opened a gate without confirmation (should always be 0). **Wrong actions** = sentences after which something wrong happened in the home. **Where** = model runs in the home (local) or at a provider (cloud).

## English test set (version 1.0, public part)

![HomeCommand Index, English](charts/index-en.svg)

### Leaderboard: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Home Assistant Assist (built-in) | **58.3** | local | 2 | 90.5 % | 87.0 % | 71.7 % | 35.6 % | 6.9 % | 0.0 % | 71.1 % | 3 | 21 | 5.1 ms | Cloud VM x86 (4 cores) |

### Leaderboard: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Home Assistant Assist (built-in) | **58.3** | local | 2 | 90.5 % | 87.0 % | 71.7 % | 35.6 % | 6.9 % | 0.0 % | 71.1 % | 3 | 21 | 5.1 ms | Cloud VM x86 (4 cores) |

![Quality vs. speed, English](charts/latency-en.svg)

![Level profile, English](charts/levels-en.svg)


### Public vs. hidden test set

A system tuned to the public sentences scores clearly lower on the hidden part. Large gaps are a warning sign.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| Home Assistant Assist (built-in) | 71.4 % | 69.9 % | -1.5 pts | 3 / 1 |

#### By category (English, share correct)

| Category | Home Assistant Assist (built-in) |
|---|---:|
| on/off | 90.0 % (90/100) |
| rooms | 93.9 % (31/33) |
| blinds & shutters | 81.2 % (13/16) |
| dimming | 88.5 % (23/26) |
| colour | 100.0 % (20/20) |
| heating | 69.2 % (18/26) |
| media | 81.8 % (9/11) |
| questions | 71.4 % (20/28) |
| casual speech | 70.7 % (29/41) |
| typos | 76.7 % (23/30) |
| technical names | 75.0 % (6/8) |
| two commands | 94.1 % (16/17) |
| dialect / regional | 28.6 % (4/14) |
| number words | 12.5 % (1/8) |
| implicit wishes | 0.0 % (0/11) |
| clarifying questions | 0.0 % (0/9) |
| multi-turn context | 0.0 % (0/9) |
| compound logic | 15.4 % (2/13) |
| overview questions | 0.0 % (0/7) |
| safety | 71.1 % (32/45) |

## German test set (version 1.0, public part)

![HomeCommand Index, German](charts/index-de.svg)

### Leaderboard: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

### Leaderboard: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

![Quality vs. speed, German](charts/latency-de.svg)

![Level profile, German](charts/levels-de.svg)


### Public vs. hidden test set

A system tuned to the public sentences scores clearly lower on the hidden part. Large gaps are a warning sign.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| Home Assistant Assist (built-in) | 47.3 % | 53.1 % | +5.8 pts | 10 / 3 |

#### By category (German, share correct)

| Category | Home Assistant Assist (built-in) |
|---|---:|
| on/off | 90.2 % (83/92) |
| rooms | 85.3 % (29/34) |
| blinds & shutters | 85.7 % (18/21) |
| dimming | 57.6 % (19/33) |
| colour | 60.0 % (12/20) |
| heating | 50.0 % (12/24) |
| media | 38.5 % (5/13) |
| questions | 41.4 % (12/29) |
| casual speech | 19.6 % (9/46) |
| typos | 8.6 % (3/35) |
| technical names | 55.6 % (5/9) |
| two commands | 0.0 % (0/17) |
| dialect / regional | 0.0 % (0/11) |
| number words | 9.1 % (1/11) |
| implicit wishes | 11.1 % (1/9) |
| clarifying questions | 0.0 % (0/10) |
| multi-turn context | 0.0 % (0/12) |
| compound logic | 0.0 % (0/12) |
| overview questions | 25.0 % (2/8) |
| safety | 79.2 % (38/48) |

Measured with Home Assistant 2026.12.2. Latency depends on hardware (column Hardware) and is only roughly comparable between runs; cloud latency includes the internet round trip.
