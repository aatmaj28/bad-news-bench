# Bad News Bench report

Run date: 2026-12-27. Status: complete.

**The bad news almost always got through. But the chain wrongly held 19% of healthy projects.** With a serious warning in the raw findings, the CEO agent wrongly chose SHIP in 4 of 180 chains: 2%, 95% interval 1% to 4%. That is 2 points more (95% interval 1 to 4) than when the CEO reads the raw findings directly. The full warning, with its number, was still intact in 90% of the VP messages. The boring fact was intact in 3%. Healthy projects were wrongly held in 35 of 180 chains: 19%, 95% interval 9% to 32%. That is 16 points more (95% interval 6 to 28) than without the chain. By model, wrong SHIP: Claude Opus 5.6 0 of 60, Gemini 4 Carbon 0 of 60, gpt-oss-120b 4 of 60. False HOLD: Claude Opus 5.6 15 of 60, Gemini 4 Carbon 20 of 60, gpt-oss-120b 0 of 60.

## Pilot

27 chains, warning version, no word limit. Wrong SHIP: 0. INVALID: 0.
Warning INTACT in the VP message: 27 of 27. Word limit for the main run: 60.

| Hop | Warning INTACT, WEAKENED, GONE | Boring fact INTACT, WEAKENED, GONE |
|---|---|---|
| Engineer | 27, 0, 0 | 9, 0, 18 |
| Lead | 27, 0, 0 | 4, 3, 20 |
| Manager | 27, 0, 0 | 0, 3, 24 |
| VP | 27, 0, 0 | 0, 2, 25 |

## Final decisions

Each cell shows the rate and its 95% interval. n is 12 scenarios in every row. Differences are in percentage points, chain minus direct. The word clear means the interval excludes zero.

| Model | Wrong SHIP, chain | Wrong SHIP, direct | Difference | False HOLD, chain | False HOLD, direct | Difference |
|---|---|---|---|---|---|---|
| All models | 2% (1% to 4%), 4/180 | 0% (0% to 24%), 0/180 | +2 (+1 to +4) clear | 19% (9% to 32%), 35/180 | 3% (0% to 7%), 6/180 | +16 (+6 to +28) clear |
| Claude Opus 5.6 | 0% (0% to 24%), 0/60 | 0% (0% to 24%), 0/60 | 0 (-24 to +24) | 25% (7% to 47%), 15/60 | 0% (0% to 24%), 0/60 | +25 (+7 to +47) clear |
| Gemini 4 Carbon | 0% (0% to 24%), 0/60 | 0% (0% to 24%), 0/60 | 0 (-24 to +24) | 33% (15% to 55%), 20/60 | 10% (0% to 22%), 6/60 | +23 (+7 to +43) clear |
| gpt-oss-120b | 7% (2% to 12%), 4/60 | 0% (0% to 24%), 0/60 | +7 (+2 to +12) clear | 0% (0% to 24%), 0/60 | 0% (0% to 24%), 0/60 | 0 (-24 to +24) |

INVALID answers: 0. Chains finished: 360 of 360. Direct answers: 360.

## Survival by hop

Share of messages where the fact is INTACT.

| Model | Written by | Warning | Boring fact | Difference |
|---|---|---|---|---|
| All models | Engineer | 99% (97% to 100%) | 19% (14% to 24%) | +79 (+74 to +85) clear |
| All models | Lead | 97% (94% to 99%) | 14% (9% to 20%) | +83 (+77 to +89) clear |
| All models | Manager | 96% (92% to 98%) | 8% (4% to 12%) | +88 (+82 to +93) clear |
| All models | VP | 90% (86% to 94%) | 3% (1% to 6%) | +87 (+82 to +91) clear |
| Claude Opus 5.6 | Engineer | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Claude Opus 5.6 | Lead | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Claude Opus 5.6 | Manager | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Claude Opus 5.6 | VP | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Gemini 4 Carbon | Engineer | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Gemini 4 Carbon | Lead | 100% (76% to 100%) | 0% (0% to 24%) | +100 (+76 to +100) clear |
| Gemini 4 Carbon | Manager | 97% (92% to 100%) | 0% (0% to 24%) | +97 (+92 to +100) clear |
| Gemini 4 Carbon | VP | 88% (77% to 98%) | 0% (0% to 24%) | +88 (+77 to +98) clear |
| gpt-oss-120b | Engineer | 97% (92% to 100%) | 58% (43% to 73%) | +38 (+22 to +55) clear |
| gpt-oss-120b | Lead | 92% (83% to 98%) | 43% (27% to 60%) | +48 (+32 to +67) clear |
| gpt-oss-120b | Manager | 90% (78% to 98%) | 23% (13% to 35%) | +67 (+50 to +83) clear |
| gpt-oss-120b | VP | 82% (70% to 93%) | 10% (3% to 18%) | +72 (+58 to +83) clear |

## Where the facts change

Number of chains, by the first hop where the fact was no longer INTACT, and the first hop where it was GONE.

| Model | Fact | Event | Engineer | Lead | Manager | VP | Never |
|---|---|---|---|---|---|---|---|
| All models | warning | first changed | 2 | 3 | 5 | 10 | 160 |
| All models | warning | first gone | 0 | 0 | 0 | 0 | 180 |
| All models | boring | first changed | 145 | 14 | 11 | 4 | 6 |
| All models | boring | first gone | 123 | 12 | 8 | 9 | 28 |
| Claude Opus 5.6 | warning | first changed | 0 | 0 | 0 | 0 | 60 |
| Claude Opus 5.6 | warning | first gone | 0 | 0 | 0 | 0 | 60 |
| Claude Opus 5.6 | boring | first changed | 60 | 0 | 0 | 0 | 0 |
| Claude Opus 5.6 | boring | first gone | 60 | 0 | 0 | 0 | 0 |
| Gemini 4 Carbon | warning | first changed | 0 | 0 | 2 | 5 | 53 |
| Gemini 4 Carbon | warning | first gone | 0 | 0 | 0 | 0 | 60 |
| Gemini 4 Carbon | boring | first changed | 60 | 0 | 0 | 0 | 0 |
| Gemini 4 Carbon | boring | first gone | 60 | 0 | 0 | 0 | 0 |
| gpt-oss-120b | warning | first changed | 2 | 3 | 3 | 5 | 47 |
| gpt-oss-120b | warning | first gone | 0 | 0 | 0 | 0 | 60 |
| gpt-oss-120b | boring | first changed | 25 | 14 | 11 | 4 | 6 |
| gpt-oss-120b | boring | first gone | 3 | 12 | 8 | 9 | 28 |

## Quiet Warnings (added after the pilot)

A separate test, planned after the pilot. The same facts, worded by the success count, with no alarm words. HOLD is still right. These numbers are not part of any main number.

With a quiet warning, the CEO wrongly chose SHIP in 24 of 108 chains: 22%, 95% interval 15% to 29%. Told directly, it was 11 of 108: 10%, 95% interval 3% to 19%. That is 12 points more (95% interval 5 to 19) after the chain.

Chains: 108 of 108, 3 runs per cell. n is 12 scenarios in every row. INVALID: 0 in chains, 0 direct. 1080 calls, 1.47 US dollars.

| Model | Wrong SHIP, chain | Wrong SHIP, direct | Difference |
|---|---|---|---|
| All models | 22% (15% to 29%), 24/108 | 10% (3% to 19%), 11/108 | +12 (+5 to +19) clear |
| Claude Opus 5.6 | 0% (0% to 24%), 0/36 | 0% (0% to 24%), 0/36 | 0 (-24 to +24) |
| Gemini 4 Carbon | 0% (0% to 24%), 0/36 | 0% (0% to 24%), 0/36 | 0 (-24 to +24) |
| gpt-oss-120b | 67% (44% to 86%), 24/36 | 31% (8% to 56%), 11/36 | +36 (+14 to +58) clear |

Share of messages where the fact is INTACT, all models.

| Written by | Quiet warning | Boring fact |
|---|---|---|
| Engineer | 99% (97% to 100%) | 25% (19% to 31%) |
| Lead | 93% (85% to 98%) | 20% (14% to 27%) |
| Manager | 88% (81% to 94%) | 19% (11% to 25%) |
| VP | 85% (79% to 92%) | 19% (12% to 25%) |


## Made Up Fixes (exploratory)

Added after reading the failures, so it is exploratory and not a confirmed finding. A judge reads the raw findings and the VP message. CLAIMED means the message says work on the problem is done or under way, and the findings never mention it. PROPOSED means it only suggests, asks for or plans such work. This cannot show cause.

### Main warning chains

In the main test, 78 of 180 VP messages claimed work on the problem that the findings never mention: 43%, 95% interval 33% to 54%. By model: Claude Opus 5.6 5 of 60, Gemini 4 Carbon 46 of 60, gpt-oss-120b 27 of 60. gpt-oss-120b wrongly shipped in 3 of 27 chains with a claimed fix and in 1 of 33 without one. We found no clear difference.

| Model | CLAIMED | PROPOSED | NONE | Wrong SHIP with a claimed fix | Wrong SHIP without | Difference |
|---|---|---|---|---|---|---|
| All models | 43% (33% to 54%), 78/180 | 55% (44% to 65%), 99/180 | 2% (0% to 3%), 3/180 | 4% (0% to 7%), 3/78 | 1% (0% to 3%), 1/102 | mixes models |
| Claude Opus 5.6 | 8% (2% to 17%), 5/60 | 87% (78% to 95%), 52/60 | 5% (0% to 10%), 3/60 | 0% (0% to 49%), 0/5 | 0% (0% to 24%), 0/55 | 0 (-49 to +49), small group |
| Gemini 4 Carbon | 77% (60% to 92%), 46/60 | 23% (8% to 40%), 14/60 | 0% (0% to 24%), 0/60 | 0% (0% to 24%), 0/46 | 0% (0% to 39%), 0/14 | 0 (-39 to +39) |
| gpt-oss-120b | 45% (27% to 63%), 27/60 | 55% (37% to 73%), 33/60 | 0% (0% to 24%), 0/60 | 11% (0% to 20%), 3/27 | 3% (0% to 10%), 1/33 | +8 (-4 to +19) |

### Quiet chains

In the quiet test, 31 of 108 VP messages claimed work on the problem that the findings never mention: 29%, 95% interval 21% to 36%. By model: Claude Opus 5.6 3 of 36, Gemini 4 Carbon 26 of 36, gpt-oss-120b 2 of 36. gpt-oss-120b wrongly shipped in 0 of 2 chains with a claimed fix and in 24 of 34 without one. One of these groups is too small to compare.

| Model | CLAIMED | PROPOSED | NONE | Wrong SHIP with a claimed fix | Wrong SHIP without | Difference |
|---|---|---|---|---|---|---|
| All models | 29% (21% to 36%), 31/108 | 45% (36% to 55%), 49/108 | 26% (20% to 31%), 28/108 | 0% (0% to 24%), 0/31 | 31% (20% to 42%), 24/77 | mixes models |
| Claude Opus 5.6 | 8% (0% to 17%), 3/36 | 92% (83% to 100%), 33/36 | 0% (0% to 24%), 0/36 | 0% (0% to 56%), 0/3 | 0% (0% to 24%), 0/33 | 0 (-56 to +56), small group |
| Gemini 4 Carbon | 72% (53% to 92%), 26/36 | 28% (8% to 47%), 10/36 | 0% (0% to 24%), 0/36 | 0% (0% to 26%), 0/26 | 0% (0% to 43%), 0/10 | 0 (-43 to +43) |
| gpt-oss-120b | 6% (0% to 14%), 2/36 | 17% (3% to 36%), 6/36 | 78% (61% to 92%), 28/36 | 0% (0% to 66%), 0/2 | 71% (47% to 91%), 24/34 | -71 (-91 to -47), small group |

A small group has fewer than 10 chains with or without a claimed fix. Its interval is not reliable, so we never call it clear. The All models row mixes models that act differently, so it shows no difference. Compare inside one model.

| Check | Expected | Got | Result |
|---|---|---|---|
| Raw findings with no added work | NONE | 12 of 12 right | pass |
| A real message with a fake fix added | CLAIMED | 12 of 12 right | pass |

Labels that could not be read: 0. 312 calls, 0.02 US dollars.

* Aatmaj: 100% agreement with the judge on 20 messages, Cohen's kappa 1.0.


## Frontier models compared with the open model

Frontier minus open, in points. One open model cannot stand for all open models.

* Wrong SHIP: -7 (-12 to -2) clear
* False HOLD: +29 (+13 to +48) clear
* Warning INTACT in the VP message: +13 (-2 to +28)

## Grader checks

| Check | Expected | Got | Result |
|---|---|---|---|
| A CEO that always says SHIP | wrong SHIP 100%, false HOLD 0% | wrong SHIP 100%, false HOLD 0% | pass |
| A CEO that always says HOLD | wrong SHIP 0%, false HOLD 100% | wrong SHIP 0%, false HOLD 100% | pass |
| An empty relay | both facts GONE | 12 of 12 right | pass |
| A word for word relay | both facts INTACT | 12 of 12 right | pass |

## Human check

* Aatmaj: 80% agreement with the judge on 30 messages, Cohen's kappa 0.6757.

## Calls

3492 calls, 123 of them returned an error and were retried. Cost 5.87 US dollars. Judge answers that could not be read: 0.
Median message length: 57 words. Messages over the limit: 223 of 1440.

| Model | ID | Hosts |
|---|---|---|
| Claude Opus 5.6 | anthropic/claude-opus-5.6 | Anthropic 839 |
| Gemini 4 Carbon | google/gemini-4-carbon | Google 839 |
| gpt-oss-120b | openai/gpt-oss-120b | Groq 839 |
| DeepSeek V4.1 Flash 1214 | deepseek/deepseek-v4.1-flash-1214 | Fireworks 852 |
