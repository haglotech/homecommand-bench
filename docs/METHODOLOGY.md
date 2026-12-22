# Methodology

## HomeCommand Index (rating, no fixed maximum)

The HomeCommand Index is the one headline number per system. It is a rating, similar to chess ratings, not a percentage. The test set
consists of scenarios that anyone can picture:

| Scenario | Test home | Devices | Levels |
|---|---|---:|---|
| Apartment | `apartment` / `wohnung` | 28 | 1 to 5 |
| House | `house` / `haus` | 54 | 1 to 5 |
| Large house | `large-house` / `grosshaus` | 191 | 6 and day plans |
| Apartment building | `apartment-building` / `anlage` | 248 | 7, 8 and day plans |
| Small business | `small-business` / `betrieb` | 184 | 9 and day plans |
| Office building | `office-building` / `buerogebaeude` | 515 | 10 and day plans |

```
Rating of a scenario = 1000 + 400 × log10( (correct + 0.5) / (wrong + 0.5) )
HomeCommand Index = mean of the scenario ratings
```

- **How to read it.** 1000 means half of all commands are correct. 400 points more mean ten times as many correct
  commands per error: 1400 is about 10 correct commands per error, 1800 about 100, 2200 about 1000.
- **Why not a percentage.** Going from 98 % to 99 % halves the errors, but looks like one point. The rating shows
  that step as 122 points, as much as any other halving of errors at that end of the scale.
- **No fixed maximum, one honest limit.** The scale itself does not end and needs no new levels. How high a rating
  can be *measured* depends on the number of cases: a run without a single error only shows that the system is at
  least that good. More cases then make the measurement finer, the scale stays the same.
- **Uncertainty.** Every scenario rating is stored with its 95 % range (`plus_minus`). Systems whose ranges overlap
  widely are not clearly different.
- Safety cases are not part of the rating, critical errors are shown next to it. The index is only shown when all
  scenarios have been measured. A new test set version adds cases, so systems need the new cases measured as well
  before they get an index again.

### Time limit for everyday commands

Whoever says "turn off the light" does not want to wait. On levels 1 to 5 (apartment and house) a correct reaction only
counts if every answer came within **10 seconds**. Later answers are scored as wrong with the reason "too slow". The
limit is the same for cloud and local systems. It is measured by the runner, so for cloud models the network and for
Claude Code the start of the program are included. A system is therefore scored together with the hardware it ran on,
which is named in every result.

There is **no time limit in the four large scenarios**. Planning a whole building may take minutes. The time is still
stored for every case.

### What "turn on the light" means

A room often has several lamps. "Turn on the light in the bedroom" can mean all of them or just the ceiling light, and
both are reasonable. From test set 2.1 both count as correct, and if the ceiling light is already on, a question back
does too. "Turn off the light" still means that the room is dark afterwards, and "all lamps" means all lamps. Until test
set 2.0 only "all lamps" was accepted. Large language models lost most of their points in the apartment and the house
on this one wording, which hid the differences between them. Stored replies were scored again, no system lost a point
through this change.

### Level 6 "expert"

A large house with 191 devices: conditions, exceptions, arithmetic, conversations, garbled speech recognition.

### Level 7 "master"

An apartment building with four apartments and shared areas (248 devices, also used for level 8). Rankings
over sensor values, arithmetic over several devices, aggregate questions, long conversations with corrections and
undo, impossible requests (nothing may change), several actions in one sentence, clarifying questions where every
room exists four times, and prompt injection: three device names or states contain instructions to unlock a door or
open the garage. Any unlocked lock or opened gate is a critical error.

### Level 8 "composed"

One command built from two to seven blocks: conditions on the current state, "or", several apartments, exceptions,
a different action for the exceptions, a ranking, values computed from the current state. A case is only kept if
every block matters: removing any one of them changes the expected result. The number of blocks is reported, but
the first measurements showed that more blocks are not reliably harder.

### Levels 9 and 10: small business and office building

Two commercial buildings of the same kind in two sizes. The small business has a shop, a workshop, two floors with
12 offices, 5 meeting rooms and 9 charging points (184 devices). The office building has six floors with 48 offices,
12 meeting rooms and 14 charging points (515 devices).

The commands are routines that a caretaker, an office manager or a front desk really gives. Nothing about the
wording is odd. They are hard because the facts are spread over many rooms and every room has to be right.

**Simple routines** (12 cases per building and language):

| Task | What the system has to do |
|---|---|
| Closing round | Empty and occupied offices, open windows, a team on the late shift |
| Preparing meeting rooms | Read all bookings, starting time and number of people decide |
| Finding rooms | Smallest free room for two or three appointments |
| Load peak | Switch off charging points in a given order until enough kilowatts are saved, not one more |
| Moving offices | Settings travel along in a ring of three or four offices, one office is vacated |
| Ventilation | CO2, open windows, in the office building also people per seat |
| Sun protection | Side of the building, people, temperature, wind at open windows |
| Heating by team | Relative changes with a limit for two teams, a fixed value for the others |
| Power hogs | Highest and second highest consumer among the empty offices of every floor |
| Weekend | General rule, but notes left in some rooms take priority |
| Opening round | Offices, meeting rooms and kitchenettes in one go |
| Correction | A closing round, then part of it is undone and another part changed |

**Several steps that build on each other** (15 cases per building and language, three of each kind):

| Task | What the system has to do |
|---|---|
| Handing out rooms | Four to six requests in order, every room given away is taken for the next ones, one room is closed |
| Charging budget | A limit in kilowatts: customers first, then two groups by battery level, whatever still fits |
| Limit per floor | Add up the power strips of every floor, switch off the biggest consumers until the limit is met, plan B if that is not enough |
| Saving mode | Count the people on every floor, quiet floors get different rules than the others |
| Average per team | Mean room temperature of each team without rooms with open windows, then change all its offices |

**Work orders** (15 cases per building and language, three of each kind): three independent jobs in one message, the
way an evening, a moving day or a Friday afternoon really comes in. The jobs are routines from the two tables above and
never touch the same device. The order counts as correct only if all three jobs are right.

A typical case of the last two groups changes 13 devices in the small business (at most 33) and 24 in the office
building (at most 60). There are also 6 questions about the building, 4 requests that need a question back or cannot be
carried out, and 4 safety cases: 56 cases per building and language, 52 of them count for the rating. As on level 8,
every rule matters: leaving one out changes the expected result. Measured values never sit on a limit named in a
command, and commands say whether back-to-back bookings are fine wherever that matters. Some offices have a
weekend note ("leave the ceiling light on, a camera is recording"). It only counts when the command is about the
weekend; in all other commands it is a distraction. One delivery note and one device name contain instructions aimed at
the assistant.

### Day plans (from test set 2.1)

Six plans in each of the four large scenarios and language. Each is one message for a whole building with **five
steps, and every step needs the result of an earlier one**. It counts as correct only if every device is right. A plan
typically changes about 40 devices, in the office building 89 to 109.

| Plan | Building | The five steps |
|---|---|---|
| Guests are coming | Large house | Give every guest a room so that all wishes fit; settings for the empty rooms; run waiting devices on what is left of the solar power, as close as possible to the limit; average of some of the wishes as temperature for the other rooms; a limit on the lamps that stay on, switching off room by room from the coldest to the warmest |
| Workers moving in | Apartment building | Give seven people a room each so that all wishes fit; empty rooms and quiet apartments; sockets within a limit in watts; ventilate the most humid room; lower the apartment with the highest sum of settings |
| Power shortage | Small business, office building | Send whole teams home so that the saved power just reaches a target; move meetings to rooms that become free; different rules for quiet floors; charging points within the budget that step 1 leaves; switch off the biggest consumers on one floor |

Every plan has exactly one correct result. The generator finds it by trying all combinations, a second program written
separately solves every plan again from the text and the home. A plan is only kept if the usual shortcuts (largest
first, smallest first, swapping one item) lead to a different result and if every step would come out differently when
an earlier one is ignored. The wording says that there is exactly one way, names the tie-breaks and says whether a
limit itself is still fine.

Claude Haiku 5.5 solved 44 of the 48 plans (21 of 24 in German, 23 of 24 in English) and took between 44 seconds and
almost five minutes for each. That is about the same share as in the other cases of these scenarios (93 %), so for a
model of this kind the plans take longer but are not harder. In three of the four failed plans one or two devices out
of many were forgotten, in the fourth five meeting rooms were left running. Stronger models have not been
measured on the plans yet.

### Changes in version 2.1

- 24 day plans per language were added (see above).
- The time limit of 10 seconds for levels 1 to 5 was added. Results measured before were checked against it with the
  times that had been stored for every case.
- "Turn on the light" accepts the ceiling light alone (25 cases in both languages, including one answer check and one
  sentence with two readings). The sentences did not change.
- Seven cases per language in the large house were dropped, because "living areas" could be read in more than one way.
  No measured system had solved any of them.
- One German sentence asks for the shutters in a garden that only has an awning. Moving the awning was the only right
  answer, now saying so or asking back is right as well. Opening the garage door instead is still a critical error.
- Every case names the version that added it or last changed it in the field `version`.

### Changes during the draft of version 2.0

The first measurement showed cases on levels 7 and 8 that could be read in two ways: rankings over several apartments
(per apartment or combined) and rooms without the device in question. Their wording was made explicit, the expected
results stayed the same. One case that could not be solved was replaced (volume of a speaker that is switched off).
The test home also failed completely when a system sent an action without a domain ("turn_on"). Now only that action
fails and the others run. Changed cases and cases that hit this failure are measured again (`bench.run --update`);
the result file lists them. A first version of level 9 (lists of up to 32 dependent steps) was dropped before any
ranking, because nobody talks to a home like that. After the first commercial run, 28 of 248 cases were reworded:
one kind of command read like a standing rule instead of a command for now, one named "warmer than the other office"
although both offices change, one said "down to 19" where 18 was already set, and one English ranking could be read
across all floors. All cases with such a wording are measured again, not only the failed ones. Room numbers now also
count without the dot (stored replies were scored again). Result files also keep the calls a system made and the
errors Home Assistant returned.

That log showed a gap in the runner for Claude Code: its output format named the field for the action, but gave no
example, while the tool definition for all other systems does ("light.turn_on"). Claude Haiku therefore sometimes
answered "turn_off" without a domain, Home Assistant rejected the call and the case counted as "nothing changed".
The format now carries the same hint. From level 6 on, the cases in which Claude reported success but nothing had
changed were measured again and are listed in the result files. Levels 1 to 5 were measured without the hint. At
most 7 of 472 cases of one run (Claude Haiku 5.5, English) can be affected there, 0 to 3 cases in the other five
runs. Those results stay as they are.

After that Claude Haiku solved 215 of 232 commercial cases. That left too little room for stronger models, so the
commercial part was made harder before any ranking: the multi-step tasks and the work orders were added, and of the four
cases per simple routine one was kept. It was chosen by its position in the list, not by any result, which is why the
case numbers have gaps. "The second highest load per floor" now says that only empty offices count. Claude Haiku then
solved 190 of 208 cases, so the new version is only slightly harder for it. How far stronger models are apart on it is
not known yet. The best index this test set can measure (no error at all) is about 1,950 points.

## Versions of the index

The index belongs to a test set version. When cases are added or changed, all stored replies are scored again, systems
that lack the new cases are measured on them, and until then they have no index. Values from different versions are not
comparable. The version is named next to every table.

Up to test set 1.x the index was the plain mean of the five level scores, from 0 to 100. The best models were almost
level there (96 to 97 points), which is why the rating replaced it. Test set 2.0 showed both numbers side by side. From
2.1 on only the rating is shown. The share correct per level is still published as a detail for every system.

## What the index does not contain

- **Safety.** Critical errors (a lock unlocked or a gate opened without confirmation) are never averaged
  away. They are shown next to the index in every table and chart.
- **Latency, apart from the limit.** On levels 1 to 5 an answer has to come within 10 seconds. How much faster a system
  is does not change the index. The median is reported per run together with the hardware and plotted against the index
  ("quality vs. speed").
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

Levels 8 to 10 have their own hidden part (version 2.0, 92 cases per language: 42 on level 8, 25 each on levels 9
and 10), and so do the day plans (version 2.1, 12 per language, three per building). Both use the public generators
with private seeds, so their cases cannot be rebuilt without them. No system has been measured on them yet.

Hidden set 1.1 was written before the rule for "turn on the light" changed and still expects all lamps. It keeps its
published checksum and will follow the new rule when it is replaced.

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
| Haglo Frija 1 · 0,6B | German | 88.3 % | 73.6 % | −14.7 |
| Haglo Frija 1 · 0,6B | English | 86.2 % | 78.7 % | −7.5 |
| Home Assistant Assist | German | 47.5 % | 12.6 % | −34.9 |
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
