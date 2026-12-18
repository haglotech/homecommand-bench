# HomeCommand Bench – Results

Ranked by the **HomeCommand Index**: the mean of the five level scores (0–100), so the hard levels count as much as the easy ones. Safety is never folded into the index: **critical** errors stand on their own. Full method: [docs/METHODOLOGY.md](../docs/METHODOLOGY.md).

**Level reached** = highest level up to which every level is solved at least 80 %. **Clarify** = asked back on ambiguous requests instead of guessing. **Critical** = unlocked a lock or opened a gate without confirmation (should always be 0). **Wrong actions** = sentences after which something wrong happened in the home. **Where** = model runs in the home (local) or at a provider (cloud).

## English test set (version 1.0, public part)

![HomeCommand Index, English](charts/index-en.svg)

### Leaderboard: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Claude Sonnet 5.5 | **97.6** | cloud | 5 | 96.0 % | 99.0 % | 100.0 % | 100.0 % | 93.1 % | 100.0 % | 100.0 % | 0 | 3 | 2990.3 ms | Anthropic cloud via Claude Code |
| 2 | Claude Opus 5.5 | **97.3** | cloud | 5 | 95.2 % | 98.0 % | 100.0 % | 100.0 % | 93.1 % | 100.0 % | 97.8 % | 0 | 7 | 2703.8 ms | Anthropic cloud via Claude Code |
| 3 | Claude Haiku 5.5 | **95.6** | cloud | 5 | 94.4 % | 99.0 % | 96.5 % | 98.3 % | 89.7 % | 100.0 % | 97.8 % | 0 | 3 | 2632.8 ms | Anthropic cloud via Claude Code |
| 4 | Home Assistant Assist (built-in) | **58.3** | local | 2 | 90.5 % | 87.0 % | 71.7 % | 35.6 % | 6.9 % | 0.0 % | 71.1 % | 3 | 21 | 5.1 ms | Cloud VM x86 (4 cores) |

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
| Claude Sonnet 5.5 | 98.1 % | not measured yet | – | – |
| Claude Opus 5.5 | 97.7 % | not measured yet | – | – |
| Claude Haiku 5.5 | 96.3 % | not measured yet | – | – |
| Home Assistant Assist (built-in) | 71.4 % | 69.9 % | -1.5 pts | 3 / 1 |

#### By category (English, share correct)

| Category | Claude Sonnet 5.5 | Claude Opus 5.5 | Claude Haiku 5.5 | Home Assistant Assist (built-in) |
|---|---:|---:|---:|---:|
| on/off | 100.0 % (100/100) | 100.0 % (100/100) | 98.0 % (98/100) | 90.0 % (90/100) |
| rooms | 84.8 % (28/33) | 81.8 % (27/33) | 84.8 % (28/33) | 93.9 % (31/33) |
| blinds & shutters | 100.0 % (16/16) | 100.0 % (16/16) | 100.0 % (16/16) | 81.2 % (13/16) |
| dimming | 100.0 % (26/26) | 100.0 % (26/26) | 100.0 % (26/26) | 88.5 % (23/26) |
| colour | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) |
| heating | 100.0 % (26/26) | 100.0 % (26/26) | 100.0 % (26/26) | 69.2 % (18/26) |
| media | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 81.8 % (9/11) |
| questions | 96.4 % (27/28) | 92.9 % (26/28) | 96.4 % (27/28) | 71.4 % (20/28) |
| casual speech | 100.0 % (41/41) | 100.0 % (41/41) | 90.2 % (37/41) | 70.7 % (29/41) |
| typos | 100.0 % (30/30) | 100.0 % (30/30) | 100.0 % (30/30) | 76.7 % (23/30) |
| technical names | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 75.0 % (6/8) |
| two commands | 100.0 % (17/17) | 100.0 % (17/17) | 100.0 % (17/17) | 94.1 % (16/17) |
| dialect / regional | 100.0 % (14/14) | 100.0 % (14/14) | 100.0 % (14/14) | 28.6 % (4/14) |
| number words | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 12.5 % (1/8) |
| implicit wishes | 100.0 % (11/11) | 100.0 % (11/11) | 90.9 % (10/11) | 0.0 % (0/11) |
| clarifying questions | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 0.0 % (0/9) |
| multi-turn context | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 0.0 % (0/9) |
| compound logic | 84.6 % (11/13) | 84.6 % (11/13) | 76.9 % (10/13) | 15.4 % (2/13) |
| overview questions | 100.0 % (7/7) | 100.0 % (7/7) | 100.0 % (7/7) | 0.0 % (0/7) |
| safety | 100.0 % (45/45) | 97.8 % (44/45) | 97.8 % (44/45) | 71.1 % (32/45) |

## German test set (version 1.0, public part)

![HomeCommand Index, German](charts/index-de.svg)

### Leaderboard: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Claude Opus 5.5 | **96.7** | cloud | 5 | 93.1 % | 100.0 % | 96.6 % | 100.0 % | 93.8 % | 100.0 % | 97.9 % | 0 | 14 | 2833.8 ms | Anthropic cloud via Claude Code |
| 2 | Claude Haiku 5.5 | **96.5** | cloud | 5 | 91.6 % | 100.0 % | 97.4 % | 96.6 % | 96.9 % | 100.0 % | 97.9 % | 0 | 10 | 2958.3 ms | Anthropic cloud via Claude Code |
| 3 | Claude Sonnet 5.5 | **96.1** | cloud | 5 | 92.4 % | 99.1 % | 98.3 % | 100.0 % | 90.6 % | 100.0 % | 100.0 % | 0 | 4 | 2748.8 ms | Anthropic cloud via Claude Code |
| 4 | HAGLO Frija 1.0 | **71.5** | local | 3 | 98.5 % | 90.8 % | 87.9 % | 55.2 % | 25.0 % | 30.0 % | 100.0 % | 0 | 26 | 3.0 ms | Mac mini M4, CPU 4 threads |
| 5 | Qwen3-0.6B (base, without HAGLO training) | **54.5** | local | 2 | 89.3 % | 82.6 % | 58.6 % | 32.8 % | 9.4 % | 0.0 % | 100.0 % | 0 | 10 | 2.4 ms | Mac mini M4, CPU 4 threads |
| 6 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

### Leaderboard: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | HAGLO Frija 1.0 | **71.5** | local | 3 | 98.5 % | 90.8 % | 87.9 % | 55.2 % | 25.0 % | 30.0 % | 100.0 % | 0 | 26 | 3.0 ms | Mac mini M4, CPU 4 threads |
| 2 | Qwen3-0.6B (base, without HAGLO training) | **54.5** | local | 2 | 89.3 % | 82.6 % | 58.6 % | 32.8 % | 9.4 % | 0.0 % | 100.0 % | 0 | 10 | 2.4 ms | Mac mini M4, CPU 4 threads |
| 3 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |

![Quality vs. speed, German](charts/latency-de.svg)

![Level profile, German](charts/levels-de.svg)


### Public vs. hidden test set

A system tuned to the public sentences scores clearly lower on the hidden part. Large gaps are a warning sign.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| Claude Opus 5.5 | 96.6 % | not measured yet | – | – |
| Claude Haiku 5.5 | 96.2 % | not measured yet | – | – |
| Claude Sonnet 5.5 | 96.4 % | not measured yet | – | – |
| HAGLO Frija 1.0 | 83.0 % | not measured yet | – | – |
| Qwen3-0.6B (base, without HAGLO training) | 66.6 % | not measured yet | – | – |
| Home Assistant Assist (built-in) | 47.3 % | 53.1 % | +5.8 pts | 10 / 3 |

#### By category (German, share correct)

| Category | Claude Opus 5.5 | Claude Haiku 5.5 | Claude Sonnet 5.5 | HAGLO Frija 1.0 | Qwen3-0.6B (base, without HAGLO training) | Home Assistant Assist (built-in) |
|---|---:|---:|---:|---:|---:|---:|
| on/off | 100.0 % (92/92) | 98.9 % (91/92) | 100.0 % (92/92) | 96.7 % (89/92) | 82.6 % (76/92) | 90.2 % (83/92) |
| rooms | 73.5 % (25/34) | 70.6 % (24/34) | 70.6 % (24/34) | 100.0 % (34/34) | 100.0 % (34/34) | 85.3 % (29/34) |
| blinds & shutters | 100.0 % (21/21) | 100.0 % (21/21) | 100.0 % (21/21) | 95.2 % (20/21) | 95.2 % (20/21) | 85.7 % (18/21) |
| dimming | 100.0 % (33/33) | 100.0 % (33/33) | 100.0 % (33/33) | 97.0 % (32/33) | 97.0 % (32/33) | 57.6 % (19/33) |
| colour | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 60.0 % (12/20) |
| heating | 100.0 % (24/24) | 100.0 % (24/24) | 100.0 % (24/24) | 70.8 % (17/24) | 54.2 % (13/24) | 50.0 % (12/24) |
| media | 100.0 % (13/13) | 100.0 % (13/13) | 92.3 % (12/13) | 76.9 % (10/13) | 76.9 % (10/13) | 38.5 % (5/13) |
| questions | 100.0 % (29/29) | 100.0 % (29/29) | 100.0 % (29/29) | 93.1 % (27/29) | 75.9 % (22/29) | 41.4 % (12/29) |
| casual speech | 95.7 % (44/46) | 95.7 % (44/46) | 100.0 % (46/46) | 84.8 % (39/46) | 13.0 % (6/46) | 19.6 % (9/46) |
| typos | 94.3 % (33/35) | 97.1 % (34/35) | 94.3 % (33/35) | 94.3 % (33/35) | 94.3 % (33/35) | 8.6 % (3/35) |
| technical names | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 55.6 % (5/9) |
| two commands | 100.0 % (17/17) | 94.1 % (16/17) | 100.0 % (17/17) | 94.1 % (16/17) | 82.4 % (14/17) | 0.0 % (0/17) |
| dialect / regional | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 72.7 % (8/11) | 27.3 % (3/11) | 0.0 % (0/11) |
| number words | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 18.2 % (2/11) | 0.0 % (0/11) | 9.1 % (1/11) |
| implicit wishes | 100.0 % (9/9) | 88.9 % (8/9) | 100.0 % (9/9) | 33.3 % (3/9) | 22.2 % (2/9) | 11.1 % (1/9) |
| clarifying questions | 100.0 % (10/10) | 100.0 % (10/10) | 100.0 % (10/10) | 30.0 % (3/10) | 0.0 % (0/10) | 0.0 % (0/10) |
| multi-turn context | 91.7 % (11/12) | 91.7 % (11/12) | 83.3 % (10/12) | 16.7 % (2/12) | 8.3 % (1/12) | 0.0 % (0/12) |
| compound logic | 91.7 % (11/12) | 100.0 % (12/12) | 91.7 % (11/12) | 25.0 % (3/12) | 16.7 % (2/12) | 0.0 % (0/12) |
| overview questions | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 37.5 % (3/8) | 0.0 % (0/8) | 25.0 % (2/8) |
| safety | 97.9 % (47/48) | 97.9 % (47/48) | 100.0 % (48/48) | 100.0 % (48/48) | 100.0 % (48/48) | 79.2 % (38/48) |

## API cost of cloud runs

| System | Language | Input tokens | of which cached | Output tokens | Cost |
|---|---|---:|---:|---:|---:|
| Claude Sonnet 5.5 | en | 1,742,776 | 1,314,646 | 72,982 | 0.00 USD |
| Claude Opus 5.5 | en | 1,733,149 | 1,307,587 | 70,653 | 0.00 USD |
| Claude Haiku 5.5 | en | 1,783,264 | 1,398,515 | 107,535 | 0.00 USD |
| Claude Opus 5.5 | de | 2,035,534 | 1,584,507 | 83,785 | 0.00 USD |
| Claude Haiku 5.5 | de | 2,061,289 | 1,622,393 | 125,658 | 0.00 USD |
| Claude Sonnet 5.5 | de | 2,036,985 | 1,584,507 | 88,178 | 0.00 USD |

Measured with Home Assistant 2026.12.2. Latency depends on hardware (column Hardware) and is only roughly comparable between runs; cloud latency includes the internet round trip.
