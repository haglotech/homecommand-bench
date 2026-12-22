# Archived: app plus model

These runs did not measure a model on its own. Simple sentences were answered by fixed rules of the HAGLO
app, the app narrowed the device list to at most ten devices before the model saw it, and follow-up sentences
were handled without the conversation so far. In the German run of Haglo Frija 1 · 2B, 347 of 494 answers came
back in under 60 ms, which means the model was not involved.

The language models on the leaderboard get the standard prompt, the full device list and the conversation.
To keep the comparison fair, these runs were taken off the leaderboard on 2026-12-22. The files stay here
unchanged so the old numbers can still be checked.

| File | System | Index DE | Index EN |
|---|---|---:|---:|
| `haglo-frija-1-0.6b.json` | Haglo Frija 1 · 0,6B, first version, inside the app | 71.5 | 64.2 |
| `haglo-frija-1-2b.json` | Haglo Frija 1 · 2B, inside the app | 77.5 | 70.2 |
| `qwen3-0.6b-base.json` | Qwen3-0.6B without HAGLO training, inside the app | 54.5 | – |
