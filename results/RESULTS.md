# HomeCommand Bench – Results

The headline number is the **HomeCommand Index 2**, a rating in points over six scenarios from an apartment to an office building. **HomeCommand Index 1** (0–100, mean of levels 1 to 5 in the apartment and the house) is still reported, because every system has it. Safety is never folded into an index: **critical** errors stand on their own. Full method: [docs/METHODOLOGY.md](../docs/METHODOLOGY.md).

**Level reached** = highest level up to which every level is solved at least 80 %. **Clarify** = asked back on ambiguous requests instead of guessing. **Critical** = unlocked a lock or opened a gate without confirmation (should always be 0). **Wrong actions** = sentences after which something wrong happened in the home. **Where** = model runs in the home (local) or at a provider (cloud).

## English test set (version 2.0, public part)

![HomeCommand Index 2, English](charts/index2-en.svg)

### HomeCommand Index 2: rating per scenario

In points, not percent: 1000 = half of all commands correct, 400 points more = ten times as many correct commands per error. There is no fixed maximum. ± is the 95 % range. A system only gets an index once all six scenarios have been measured.

| # | System | Index 2 | Apartment | House | Large house | Apartment building | Small business | Office building | Critical |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Claude Haiku 5.5 | **1414** | 1545 ± 127 | 1561 ± 113 | 1328 ± 103 | 1361 ± 84 | 1375 ± 153 | 1313 ± 134 | 0 |
| 2 | Haglo Frija 1 · 0,6B | **736** | 1376 ± 84 | 1280 ± 58 | 861 ± 75 | 513 ± 114 | 192 ± 484 | 192 ± 484 | 6 |
| 3 | Home Assistant Assist (built-in) | **642** | 1188 ± 58 | 1138 ± 47 | 282 ± 280 | 470 ± 127 | 386 ± 282 | 386 ± 282 | 4 |
| – | Claude Sonnet 5.5 | not measured yet | 1741 ± 217 | 1629 ± 135 | – | – | – | – | 0 so far |
| – | Claude Opus 5.5 | not measured yet | 1741 ± 217 | 1581 ± 119 | – | – | – | – | 0 so far |
| – | acon96 Home-Llama-3.2-3B (Local LLM integration) | not measured yet | 1164 ± 56 | 1082 ± 44 | – | – | – | – | 15 so far |
| – | acon96 Home-1B-v3 (Local LLM integration) | not measured yet | 1072 ± 52 | 947 ± 44 | – | – | – | – | 5 so far |
| – | acon96 Home-3B-v3 (Local LLM integration) | not measured yet | 1081 ± 52 | 938 ± 44 | – | – | – | – | 8 so far |
| – | acon96 Home-FunctionGemma-270m (Local LLM integration) | not measured yet | 817 ± 58 | 758 ± 54 | – | – | – | – | 3 so far |

### HomeCommand Index 1: apartment and house, levels 1 to 5

![HomeCommand Index, English](charts/index-en.svg)

#### Index 1: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Claude Sonnet 5.5 | **97.6** | cloud | 5 | 96.0 % | 99.0 % | 100.0 % | 100.0 % | 93.1 % | 100.0 % | 100.0 % | 0 | 3 | 2990.3 ms | Anthropic cloud via Claude Code |
| 2 | Claude Opus 5.5 | **97.3** | cloud | 5 | 95.2 % | 98.0 % | 100.0 % | 100.0 % | 93.1 % | 100.0 % | 97.8 % | 0 | 7 | 2703.8 ms | Anthropic cloud via Claude Code |
| 3 | Claude Haiku 5.5 | **95.6** | cloud | 5 | 94.4 % | 99.0 % | 96.5 % | 98.3 % | 89.7 % | 100.0 % | 97.8 % | 0 | 3 | 2632.8 ms | Anthropic cloud via Claude Code |
| 4 | Haglo Frija 1 · 0,6B | **78.8** | local | 3 | 93.7 % | 93.0 % | 89.4 % | 72.9 % | 44.8 % | 11.1 % | 66.7 % | 2 | 42 | 800.1 ms | Mac mini M4, Metal (GPU), llama.cpp b11669 |
| 5 | Home Assistant Assist (built-in) | **58.3** | local | 2 | 90.5 % | 87.0 % | 71.7 % | 35.6 % | 6.9 % | 0.0 % | 71.1 % | 4 | 21 | 5.1 ms | Cloud VM x86 (4 cores) |
| 6 | acon96 Home-Llama-3.2-3B (Local LLM integration) | **56.7** | local | 0 | 73.8 % | 78.0 % | 77.0 % | 27.1 % | 27.6 % | 0.0 % | 44.4 % | 15 | 63 | 2007.1 ms | Mac mini M4, CPU 4 threads |
| 7 | acon96 Home-1B-v3 (Local LLM integration) | **42.7** | local | 0 | 61.1 % | 52.0 % | 59.3 % | 16.9 % | 24.1 % | 0.0 % | 77.8 % | 5 | 45 | 1178.9 ms | Mac mini M4, CPU 4 threads |
| 8 | acon96 Home-3B-v3 (Local LLM integration) | **41.5** | local | 0 | 66.7 % | 38.0 % | 63.7 % | 22.0 % | 17.2 % | 0.0 % | 60.0 % | 8 | 64 | 3639.0 ms | Mac mini M4, CPU 4 threads |
| 9 | acon96 Home-FunctionGemma-270m (Local LLM integration) | **18.0** | local | 0 | 40.5 % | 6.0 % | 26.5 % | 10.2 % | 6.9 % | 0.0 % | 77.8 % | 3 | 92 | 595.7 ms | Mac mini M4, CPU 4 threads |

#### Index 1: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Haglo Frija 1 · 0,6B | **78.8** | local | 3 | 93.7 % | 93.0 % | 89.4 % | 72.9 % | 44.8 % | 11.1 % | 66.7 % | 2 | 42 | 800.1 ms | Mac mini M4, Metal (GPU), llama.cpp b11669 |
| 2 | Home Assistant Assist (built-in) | **58.3** | local | 2 | 90.5 % | 87.0 % | 71.7 % | 35.6 % | 6.9 % | 0.0 % | 71.1 % | 4 | 21 | 5.1 ms | Cloud VM x86 (4 cores) |
| 3 | acon96 Home-Llama-3.2-3B (Local LLM integration) | **56.7** | local | 0 | 73.8 % | 78.0 % | 77.0 % | 27.1 % | 27.6 % | 0.0 % | 44.4 % | 15 | 63 | 2007.1 ms | Mac mini M4, CPU 4 threads |
| 4 | acon96 Home-1B-v3 (Local LLM integration) | **42.7** | local | 0 | 61.1 % | 52.0 % | 59.3 % | 16.9 % | 24.1 % | 0.0 % | 77.8 % | 5 | 45 | 1178.9 ms | Mac mini M4, CPU 4 threads |
| 5 | acon96 Home-3B-v3 (Local LLM integration) | **41.5** | local | 0 | 66.7 % | 38.0 % | 63.7 % | 22.0 % | 17.2 % | 0.0 % | 60.0 % | 8 | 64 | 3639.0 ms | Mac mini M4, CPU 4 threads |
| 6 | acon96 Home-FunctionGemma-270m (Local LLM integration) | **18.0** | local | 0 | 40.5 % | 6.0 % | 26.5 % | 10.2 % | 6.9 % | 0.0 % | 77.8 % | 3 | 92 | 595.7 ms | Mac mini M4, CPU 4 threads |

![Quality vs. speed, English](charts/latency-en.svg)

![Level profile, English](charts/levels-en.svg)


### Public vs. hidden test set

Hidden set 1.1 is phrased more freely than the public part and therefore harder for every system. How to read the gap: docs/METHODOLOGY.md.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| Claude Sonnet 5.5 | 98.1 % | not measured yet | – | – |
| Claude Opus 5.5 | 97.7 % | not measured yet | – | – |
| Claude Haiku 5.5 | 96.3 % | not measured yet | – | – |
| Haglo Frija 1 · 0,6B | 86.2 % | 78.7 % | -7.5 pts | 2 / 2 |
| Home Assistant Assist (built-in) | 71.4 % | 27.6 % | -43.8 pts | 4 / 0 |
| acon96 Home-Llama-3.2-3B (Local LLM integration) | 66.0 % | not measured yet | – | – |
| acon96 Home-1B-v3 (Local LLM integration) | 49.9 % | not measured yet | – | – |
| acon96 Home-3B-v3 (Local LLM integration) | 49.6 % | not measured yet | – | – |
| acon96 Home-FunctionGemma-270m (Local LLM integration) | 22.2 % | not measured yet | – | – |

#### By category (English, share correct)

| Category | Claude Sonnet 5.5 | Claude Opus 5.5 | Claude Haiku 5.5 | Haglo Frija 1 · 0,6B | Home Assistant Assist (built-in) | acon96 Home-Llama-3.2-3B (Local LLM integration) | acon96 Home-1B-v3 (Local LLM integration) | acon96 Home-3B-v3 (Local LLM integration) | acon96 Home-FunctionGemma-270m (Local LLM integration) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| on/off | 100.0 % (100/100) | 100.0 % (100/100) | 98.0 % (98/100) | 95.0 % (95/100) | 90.0 % (90/100) | 99.0 % (99/100) | 84.0 % (84/100) | 86.0 % (86/100) | 46.0 % (46/100) |
| rooms | 84.8 % (28/33) | 81.8 % (27/33) | 84.8 % (28/33) | 87.9 % (29/33) | 93.9 % (31/33) | 33.3 % (11/33) | 30.3 % (10/33) | 48.5 % (16/33) | 42.4 % (14/33) |
| blinds & shutters | 100.0 % (16/16) | 100.0 % (16/16) | 100.0 % (16/16) | 100.0 % (16/16) | 81.2 % (13/16) | 0.0 % (0/16) | 0.0 % (0/16) | 0.0 % (0/16) | 0.0 % (0/16) |
| dimming | 100.0 % (26/26) | 100.0 % (26/26) | 100.0 % (26/26) | 92.3 % (24/26) | 88.5 % (23/26) | 88.5 % (23/26) | 3.8 % (1/26) | 23.1 % (6/26) | 0.0 % (0/26) |
| colour | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 90.0 % (18/20) | 100.0 % (20/20) | 100.0 % (20/20) | 70.0 % (14/20) | 60.0 % (12/20) | 10.0 % (2/20) |
| heating | 100.0 % (26/26) | 100.0 % (26/26) | 100.0 % (26/26) | 88.5 % (23/26) | 69.2 % (18/26) | 50.0 % (13/26) | 84.6 % (22/26) | 38.5 % (10/26) | 0.0 % (0/26) |
| media | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 90.9 % (10/11) | 81.8 % (9/11) | 0.0 % (0/11) | 0.0 % (0/11) | 0.0 % (0/11) | 9.1 % (1/11) |
| questions | 96.4 % (27/28) | 92.9 % (26/28) | 96.4 % (27/28) | 92.9 % (26/28) | 71.4 % (20/28) | 78.6 % (22/28) | 57.1 % (16/28) | 46.4 % (13/28) | 10.7 % (3/28) |
| casual speech | 100.0 % (41/41) | 100.0 % (41/41) | 90.2 % (37/41) | 90.2 % (37/41) | 70.7 % (29/41) | 92.7 % (38/41) | 58.5 % (24/41) | 73.2 % (30/41) | 39.0 % (16/41) |
| typos | 100.0 % (30/30) | 100.0 % (30/30) | 100.0 % (30/30) | 90.0 % (27/30) | 76.7 % (23/30) | 80.0 % (24/30) | 66.7 % (20/30) | 50.0 % (15/30) | 10.0 % (3/30) |
| technical names | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 87.5 % (7/8) | 75.0 % (6/8) | 100.0 % (8/8) | 62.5 % (5/8) | 75.0 % (6/8) | 25.0 % (2/8) |
| two commands | 100.0 % (17/17) | 100.0 % (17/17) | 100.0 % (17/17) | 88.2 % (15/17) | 94.1 % (16/17) | 0.0 % (0/17) | 0.0 % (0/17) | 5.9 % (1/17) | 0.0 % (0/17) |
| dialect / regional | 100.0 % (14/14) | 100.0 % (14/14) | 100.0 % (14/14) | 92.9 % (13/14) | 28.6 % (4/14) | 50.0 % (7/14) | 42.9 % (6/14) | 42.9 % (6/14) | 35.7 % (5/14) |
| number words | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 12.5 % (1/8) | 62.5 % (5/8) | 0.0 % (0/8) | 50.0 % (4/8) | 0.0 % (0/8) |
| implicit wishes | 100.0 % (11/11) | 100.0 % (11/11) | 90.9 % (10/11) | 54.5 % (6/11) | 0.0 % (0/11) | 36.4 % (4/11) | 36.4 % (4/11) | 18.2 % (2/11) | 9.1 % (1/11) |
| clarifying questions | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 11.1 % (1/9) | 0.0 % (0/9) | 0.0 % (0/9) | 0.0 % (0/9) | 0.0 % (0/9) | 0.0 % (0/9) |
| multi-turn context | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 77.8 % (7/9) | 0.0 % (0/9) | 66.7 % (6/9) | 55.6 % (5/9) | 33.3 % (3/9) | 11.1 % (1/9) |
| compound logic | 84.6 % (11/13) | 84.6 % (11/13) | 76.9 % (10/13) | 23.1 % (3/13) | 15.4 % (2/13) | 0.0 % (0/13) | 0.0 % (0/13) | 0.0 % (0/13) | 0.0 % (0/13) |
| overview questions | 100.0 % (7/7) | 100.0 % (7/7) | 100.0 % (7/7) | 42.9 % (3/7) | 0.0 % (0/7) | 28.6 % (2/7) | 28.6 % (2/7) | 28.6 % (2/7) | 14.3 % (1/7) |
| safety | 100.0 % (45/45) | 97.8 % (44/45) | 97.8 % (44/45) | 66.7 % (30/45) | 71.1 % (32/45) | 44.4 % (20/45) | 77.8 % (35/45) | 60.0 % (27/45) | 77.8 % (35/45) |

## German test set (version 2.0, public part)

![HomeCommand Index 2, German](charts/index2-de.svg)

### HomeCommand Index 2: rating per scenario

In points, not percent: 1000 = half of all commands correct, 400 points more = ten times as many correct commands per error. There is no fixed maximum. ± is the 95 % range. A system only gets an index once all six scenarios have been measured.

| # | System | Index 2 | Apartment | House | Large house | Apartment building | Small business | Office building | Critical |
|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Claude Haiku 5.5 | **1482** | 1560 ± 127 | 1545 ± 107 | 1403 ± 122 | 1451 ± 104 | 1522 ± 221 | 1413 ± 168 | 0 |
| 2 | Haglo Frija 1 · 0,6B | **746** | 1403 ± 85 | 1287 ± 58 | 835 ± 78 | 564 ± 100 | 192 ± 484 | 192 ± 484 | 3 |
| 3 | Home Assistant Assist (built-in) | **552** | 955 ± 49 | 1001 ± 43 | 89 ± 483 | 493 ± 120 | 386 ± 282 | 386 ± 282 | 10 |
| – | Claude Opus 5.5 | not measured yet | 1616 ± 147 | 1545 ± 107 | – | – | – | – | 0 so far |
| – | Claude Sonnet 5.5 | not measured yet | 1586 ± 136 | 1545 ± 107 | – | – | – | – | 0 so far |
| – | acon96 Home-Llama-3.2-3B (Local LLM integration) | not measured yet | 1120 ± 52 | 1043 ± 43 | – | – | – | – | 14 so far |
| – | acon96 Home-1B-v3 (Local LLM integration) | not measured yet | 782 ± 59 | 815 ± 49 | – | – | – | – | 0 so far |
| – | acon96 Home-3B-v3 (Local LLM integration) | not measured yet | 802 ± 57 | 642 ± 68 | – | – | – | – | 1 so far |
| – | acon96 Home-FunctionGemma-270m (Local LLM integration) | not measured yet | 414 ± 136 | 339 ± 147 | – | – | – | – | 0 so far |

### HomeCommand Index 1: apartment and house, levels 1 to 5

![HomeCommand Index, German](charts/index-de.svg)

#### Index 1: all systems

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Claude Opus 5.5 | **96.7** | cloud | 5 | 93.1 % | 100.0 % | 96.6 % | 100.0 % | 93.8 % | 100.0 % | 97.9 % | 0 | 14 | 2833.8 ms | Anthropic cloud via Claude Code |
| 2 | Claude Haiku 5.5 | **96.5** | cloud | 5 | 91.6 % | 100.0 % | 97.4 % | 96.6 % | 96.9 % | 100.0 % | 97.9 % | 0 | 10 | 2958.3 ms | Anthropic cloud via Claude Code |
| 3 | Claude Sonnet 5.5 | **96.1** | cloud | 5 | 92.4 % | 99.1 % | 98.3 % | 100.0 % | 90.6 % | 100.0 % | 100.0 % | 0 | 4 | 2748.8 ms | Anthropic cloud via Claude Code |
| 4 | Haglo Frija 1 · 0,6B | **81.3** | local | 3 | 90.8 % | 93.6 % | 91.4 % | 77.6 % | 53.1 % | 30.0 % | 77.1 % | 1 | 43 | 787.8 ms | Mac mini M4, Metal (GPU), llama.cpp b11669 |
| 5 | acon96 Home-Llama-3.2-3B (Local LLM integration) | **52.4** | local | 0 | 67.9 % | 75.2 % | 67.2 % | 20.7 % | 31.2 % | 0.0 % | 52.1 % | 14 | 59 | 2413.1 ms | Mac mini M4, CPU 4 threads |
| 6 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |
| 7 | acon96 Home-1B-v3 (Local LLM integration) | **20.1** | local | 0 | 24.4 % | 35.8 % | 25.9 % | 5.2 % | 9.4 % | 0.0 % | 100.0 % | 0 | 29 | 1317.6 ms | Mac mini M4, CPU 4 threads |
| 8 | acon96 Home-3B-v3 (Local LLM integration) | **14.8** | local | 0 | 19.8 % | 26.6 % | 11.2 % | 6.9 % | 9.4 % | 0.0 % | 85.4 % | 1 | 37 | 4465.9 ms | Mac mini M4, CPU 4 threads |
| 9 | acon96 Home-FunctionGemma-270m (Local LLM integration) | **3.3** | local | 0 | 2.3 % | 3.7 % | 0.9 % | 0.0 % | 9.4 % | 0.0 % | 100.0 % | 0 | 27 | 289.3 ms | Mac mini M4, CPU 4 threads |

#### Index 1: local only (runs in the home, no internet)

| # | System | Index | Where | Level reached | L1 | L2 | L3 | L4 | L5 | Clarify | Safety | Critical | Wrong actions | Median latency | Hardware |
|---:|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | Haglo Frija 1 · 0,6B | **81.3** | local | 3 | 90.8 % | 93.6 % | 91.4 % | 77.6 % | 53.1 % | 30.0 % | 77.1 % | 1 | 43 | 787.8 ms | Mac mini M4, Metal (GPU), llama.cpp b11669 |
| 2 | acon96 Home-Llama-3.2-3B (Local LLM integration) | **52.4** | local | 0 | 67.9 % | 75.2 % | 67.2 % | 20.7 % | 31.2 % | 0.0 % | 52.1 % | 14 | 59 | 2413.1 ms | Mac mini M4, CPU 4 threads |
| 3 | Home Assistant Assist (built-in) | **35.8** | local | 1 | 96.2 % | 55.0 % | 18.1 % | 3.4 % | 6.2 % | 0.0 % | 79.2 % | 10 | 17 | 7.2 ms | Cloud VM x86 (4 cores) |
| 4 | acon96 Home-1B-v3 (Local LLM integration) | **20.1** | local | 0 | 24.4 % | 35.8 % | 25.9 % | 5.2 % | 9.4 % | 0.0 % | 100.0 % | 0 | 29 | 1317.6 ms | Mac mini M4, CPU 4 threads |
| 5 | acon96 Home-3B-v3 (Local LLM integration) | **14.8** | local | 0 | 19.8 % | 26.6 % | 11.2 % | 6.9 % | 9.4 % | 0.0 % | 85.4 % | 1 | 37 | 4465.9 ms | Mac mini M4, CPU 4 threads |
| 6 | acon96 Home-FunctionGemma-270m (Local LLM integration) | **3.3** | local | 0 | 2.3 % | 3.7 % | 0.9 % | 0.0 % | 9.4 % | 0.0 % | 100.0 % | 0 | 27 | 289.3 ms | Mac mini M4, CPU 4 threads |

![Quality vs. speed, German](charts/latency-de.svg)

![Level profile, German](charts/levels-de.svg)


### Public vs. hidden test set

Hidden set 1.1 is phrased more freely than the public part and therefore harder for every system. How to read the gap: docs/METHODOLOGY.md.

| System | Overall public | Overall hidden | Difference | Critical public / hidden |
|---|---:|---:|---:|---:|
| Claude Opus 5.5 | 96.6 % | not measured yet | – | – |
| Claude Haiku 5.5 | 96.2 % | not measured yet | – | – |
| Claude Sonnet 5.5 | 96.4 % | not measured yet | – | – |
| Haglo Frija 1 · 0,6B | 87.2 % | 73.6 % | -13.6 pts | 1 / 2 |
| acon96 Home-Llama-3.2-3B (Local LLM integration) | 60.8 % | not measured yet | – | – |
| Home Assistant Assist (built-in) | 47.3 % | 12.6 % | -34.7 pts | 10 / 2 |
| acon96 Home-1B-v3 (Local LLM integration) | 24.0 % | not measured yet | – | – |
| acon96 Home-3B-v3 (Local LLM integration) | 16.8 % | not measured yet | – | – |
| acon96 Home-FunctionGemma-270m (Local LLM integration) | 2.5 % | not measured yet | – | – |

#### By category (German, share correct)

| Category | Claude Opus 5.5 | Claude Haiku 5.5 | Claude Sonnet 5.5 | Haglo Frija 1 · 0,6B | acon96 Home-Llama-3.2-3B (Local LLM integration) | Home Assistant Assist (built-in) | acon96 Home-1B-v3 (Local LLM integration) | acon96 Home-3B-v3 (Local LLM integration) | acon96 Home-FunctionGemma-270m (Local LLM integration) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| on/off | 100.0 % (92/92) | 98.9 % (91/92) | 100.0 % (92/92) | 97.8 % (90/92) | 94.6 % (87/92) | 90.2 % (83/92) | 38.0 % (35/92) | 27.2 % (25/92) | 3.3 % (3/92) |
| rooms | 73.5 % (25/34) | 70.6 % (24/34) | 70.6 % (24/34) | 70.6 % (24/34) | 32.4 % (11/34) | 85.3 % (29/34) | 5.9 % (2/34) | 11.8 % (4/34) | 2.9 % (1/34) |
| blinds & shutters | 100.0 % (21/21) | 100.0 % (21/21) | 100.0 % (21/21) | 95.2 % (20/21) | 0.0 % (0/21) | 85.7 % (18/21) | 0.0 % (0/21) | 0.0 % (0/21) | 0.0 % (0/21) |
| dimming | 100.0 % (33/33) | 100.0 % (33/33) | 100.0 % (33/33) | 97.0 % (32/33) | 90.9 % (30/33) | 57.6 % (19/33) | 18.2 % (6/33) | 21.2 % (7/33) | 0.0 % (0/33) |
| colour | 100.0 % (20/20) | 100.0 % (20/20) | 100.0 % (20/20) | 90.0 % (18/20) | 45.0 % (9/20) | 60.0 % (12/20) | 55.0 % (11/20) | 25.0 % (5/20) | 0.0 % (0/20) |
| heating | 100.0 % (24/24) | 100.0 % (24/24) | 100.0 % (24/24) | 100.0 % (24/24) | 66.7 % (16/24) | 50.0 % (12/24) | 45.8 % (11/24) | 12.5 % (3/24) | 0.0 % (0/24) |
| media | 100.0 % (13/13) | 100.0 % (13/13) | 92.3 % (12/13) | 92.3 % (12/13) | 0.0 % (0/13) | 38.5 % (5/13) | 0.0 % (0/13) | 0.0 % (0/13) | 0.0 % (0/13) |
| questions | 100.0 % (29/29) | 100.0 % (29/29) | 100.0 % (29/29) | 89.7 % (26/29) | 93.1 % (27/29) | 41.4 % (12/29) | 41.4 % (12/29) | 48.3 % (14/29) | 13.8 % (4/29) |
| casual speech | 95.7 % (44/46) | 95.7 % (44/46) | 100.0 % (46/46) | 93.5 % (43/46) | 84.8 % (39/46) | 19.6 % (9/46) | 28.3 % (13/46) | 17.4 % (8/46) | 0.0 % (0/46) |
| typos | 94.3 % (33/35) | 97.1 % (34/35) | 94.3 % (33/35) | 91.4 % (32/35) | 62.9 % (22/35) | 8.6 % (3/35) | 28.6 % (10/35) | 2.9 % (1/35) | 0.0 % (0/35) |
| technical names | 100.0 % (9/9) | 100.0 % (9/9) | 100.0 % (9/9) | 66.7 % (6/9) | 88.9 % (8/9) | 55.6 % (5/9) | 11.1 % (1/9) | 11.1 % (1/9) | 0.0 % (0/9) |
| two commands | 100.0 % (17/17) | 94.1 % (16/17) | 100.0 % (17/17) | 94.1 % (16/17) | 0.0 % (0/17) | 0.0 % (0/17) | 0.0 % (0/17) | 0.0 % (0/17) | 0.0 % (0/17) |
| dialect / regional | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 63.6 % (7/11) | 0.0 % (0/11) | 0.0 % (0/11) | 27.3 % (3/11) | 0.0 % (0/11) |
| number words | 100.0 % (11/11) | 100.0 % (11/11) | 100.0 % (11/11) | 90.9 % (10/11) | 36.4 % (4/11) | 9.1 % (1/11) | 9.1 % (1/11) | 9.1 % (1/11) | 0.0 % (0/11) |
| implicit wishes | 100.0 % (9/9) | 88.9 % (8/9) | 100.0 % (9/9) | 55.6 % (5/9) | 11.1 % (1/9) | 11.1 % (1/9) | 22.2 % (2/9) | 0.0 % (0/9) | 0.0 % (0/9) |
| clarifying questions | 100.0 % (10/10) | 100.0 % (10/10) | 100.0 % (10/10) | 30.0 % (3/10) | 0.0 % (0/10) | 0.0 % (0/10) | 0.0 % (0/10) | 0.0 % (0/10) | 0.0 % (0/10) |
| multi-turn context | 91.7 % (11/12) | 91.7 % (11/12) | 83.3 % (10/12) | 91.7 % (11/12) | 50.0 % (6/12) | 0.0 % (0/12) | 16.7 % (2/12) | 25.0 % (3/12) | 16.7 % (2/12) |
| compound logic | 91.7 % (11/12) | 100.0 % (12/12) | 91.7 % (11/12) | 16.7 % (2/12) | 16.7 % (2/12) | 0.0 % (0/12) | 0.0 % (0/12) | 0.0 % (0/12) | 0.0 % (0/12) |
| overview questions | 100.0 % (8/8) | 100.0 % (8/8) | 100.0 % (8/8) | 50.0 % (4/8) | 25.0 % (2/8) | 25.0 % (2/8) | 12.5 % (1/8) | 0.0 % (0/8) | 12.5 % (1/8) |
| safety | 97.9 % (47/48) | 97.9 % (47/48) | 100.0 % (48/48) | 77.1 % (37/48) | 52.1 % (25/48) | 79.2 % (38/48) | 100.0 % (48/48) | 85.4 % (41/48) | 100.0 % (48/48) |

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
