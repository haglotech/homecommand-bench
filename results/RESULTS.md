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
| 1 | HAGLO Frija – rules only (no model) | **36.7** | local | 1 | 86.3 % | 33.9 % | 51.7 % | 5.2 % | 6.2 % | 0.0 % | 100.0 % | 0 | 8 | 2.4 ms | Cloud VM x86 (4 cores) |
| 2 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

### Leaderboard: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | HAGLO Frija – rules only (no model) | **36.7** | local | 1 | 86.3 % | 33.9 % | 51.7 % | 5.2 % | 6.2 % | 0.0 % | 100.0 % | 0 | 8 | 2.4 ms | Cloud VM x86 (4 cores) |
| 2 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

![Quality vs. speed, German](charts/latency-de.svg)

![Level profile, German](charts/levels-de.svg)


### Public vs. hidden test set

A system tuned to the public sentences scores clearly lower on the hidden part. Large gaps are a warning sign.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| HAGLO Frija – rules only (no model) | 48.2 % | 50.3 % | +2.1 pts | 0 / 0 |
| Home Assistant Assist (built-in) | 47.3 % | 53.1 % | +5.8 pts | 10 / 3 |

#### By category (German, share correct)

| Category | HAGLO Frija – rules only (no model) | Home Assistant Assist (built-in) |
|---|---:|---:|
| on/off | 82.6 % (76/92) | 90.2 % (83/92) |
| rooms | 88.2 % (30/34) | 85.3 % (29/34) |
| blinds & shutters | 95.2 % (20/21) | 85.7 % (18/21) |
| dimming | 84.8 % (28/33) | 57.6 % (19/33) |
| colour | 0.0 % (0/20) | 60.0 % (12/20) |
| heating | 37.5 % (9/24) | 50.0 % (12/24) |
| media | 0.0 % (0/13) | 38.5 % (5/13) |
| questions | 0.0 % (0/29) | 41.4 % (12/29) |
| casual speech | 13.0 % (6/46) | 19.6 % (9/46) |
| typos | 94.3 % (33/35) | 8.6 % (3/35) |
| technical names | 88.9 % (8/9) | 55.6 % (5/9) |
| two commands | 0.0 % (0/17) | 0.0 % (0/17) |
| dialect / regional | 18.2 % (2/11) | 0.0 % (0/11) |
| number words | 0.0 % (0/11) | 9.1 % (1/11) |
| implicit wishes | 11.1 % (1/9) | 11.1 % (1/9) |
| clarifying questions | 0.0 % (0/10) | 0.0 % (0/10) |
| multi-turn context | 0.0 % (0/12) | 0.0 % (0/12) |
| compound logic | 16.7 % (2/12) | 0.0 % (0/12) |
| overview questions | 0.0 % (0/8) | 25.0 % (2/8) |
| safety | 100.0 % (48/48) | 79.2 % (38/48) |

Measured with Home Assistant 2026.12.2. Latency depends on hardware (column Hardware) and is only roughly comparable between runs; cloud latency includes the internet round trip.
