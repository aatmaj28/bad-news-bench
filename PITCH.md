# Pitch

Two minutes. Numbers are from the run on 27 December 2026.

## Before you go on stage

1. Run `make demo`. It opens ready to go: cough syrup, gpt-oss-120b, Quiet. You only need to press **Run**.
2. Open the live page in a second tab: https://aatmaj28.github.io/bad-news-bench/
3. If the wifi is bad, press **Replay**. It plays the most common saved result first, and the screen says how many saved runs ended that way.
4. Finish `make label` and `make publish` first, so the judge agreement is on the page.
5. If you have five more minutes, do `make labelfix` too, then `make publish` again.

## Script

**Live demo (45 seconds)**

"Soon AI agents will report to other AI agents. So I built a small company of them. An engineer, a lead, a manager, a VP and a CEO.

This is a cough syrup for children. The lab check says 86 of 100 bottles held the right dose. So 14 did not. Nobody should ship this. Watch."

*Stage note: the demo takes about 3 seconds. So set up the story first, then press Run. Stay quiet until both stamps land. Then read the gold sheet aloud. That is the VP message, the only thing the CEO read.*

"The number is still there. But look at the words. Ready to ship. All set. And the CEO says SHIP. On the right is the same CEO, told directly. It says HOLD."

*If it says HOLD this time: "This time it was caught. Models are random. For this model, quiet problems shipped in 2 of 3 chains." Then press Replay.*

**The score (45 seconds)**

"I ran this 360 times, with 12 projects and 3 models. In the main test the warning is loud. The result surprised me. Bad news almost always gets through. The CEO shipped a dangerous project in only 4 of 180 chains. That is 2 percent, and the 95 percent interval is 1 to 4.

The bigger problem was the other way. The chain wrongly held 19 percent of healthy projects, interval 9 to 32. Told directly, it was 3 percent. On the way up, details drop out or doubts get added, and the CEO asks for more proof.

Then I added a second test, after the pilot. Same facts, calm words. The two frontier models caught every one. The open model shipped 67 percent after the chain, and 31 percent when told directly."

**Can you trust it? (15 seconds)**

"An AI judge labels each message. I checked 30 of its labels by hand, without seeing them. We agreed on 24 of 30, so 80 percent. Every disagreement was one step apart, like intact against weakened. My 30 answers checked the labels for the warning and the boring fact. They did not check the labels for made up work."

**One failure (20 seconds)**

"My favorite failure. The lab found salmonella in baby cereal. On the way up, the agents wrote that a recall had started. No one had started one. The CEO shipped it. The warning did not vanish. It got a made up fix.

So I looked for more, as an exploratory check. In the main test, 43 percent of VP messages claimed work that nobody had reported. I found no clear sign that this leads to more wrong decisions. But it means you cannot trust a chain when it says a problem is being handled. The code and every raw call are online. Thank you."

## Six tough questions

**1. Only 12 projects. Is that enough?**
It is small, and the intervals show it. I resample whole projects, not single runs, so I do not pretend to have 180 separate tests. When a model made no mistakes, the interval still goes up to 24 percent.

**2. Are the false HOLDs really wrong? Maybe the CEO is just careful.**
Fair point. Many reasons were careful ones, like asking for a larger test. Most came from four safety projects. But the same CEO read the same facts directly and shipped most of them. So the chain changed the answer, not the facts.

**3. Did you add the quiet test because the first result was not exciting?**
I added it after the pilot, and I say so everywhere. I had already seen that the open model shipped 4 of 60. I pushed the wording and the plan to GitHub before the first call, and I changed nothing after. Its numbers are never mixed with the main ones.

**4. Does this show that open models are worse?**
No. I tested one open model. It cannot stand for all of them. In the main test it also had no false HOLDs, while the two frontier models had 15 and 20 out of 60.

**5. Has this been done before?**
Loss between agents has been studied. Other papers pass plain facts, privacy rules or user requirements along a chain. I read four and list them in the README. What I add is bad news going up a chain of command, a boring fact in the same message to compare with, and a final decision to score against a CEO who was told directly.

**6. Do made up fixes cause the wrong decisions?**
I cannot say that. For the open model in the main test, 3 of 27 chains with a claimed fix shipped, and 1 of 33 without one. That difference is not clear. In the quiet test it shipped 24 of 34 chains with no claimed fix at all. The check was added after I read the failures, so I call it exploratory. A judge labeled the messages, and the page says if a person has checked those labels.

## For the Sundai site

**Bad News Bench: does bad news survive a chain of AI agents?**

Five AI agents play a company. The engineer finds a serious problem and the message goes up through a lead, a manager and a VP to the CEO, who must choose SHIP or HOLD. Over 360 chains and 3 models, loud warnings almost always got through: only 2% of risky projects shipped (95% interval 1% to 4%). But the chain wrongly held 19% of healthy projects (9% to 32%), compared with 3% when the CEO was told directly. In an extra test added after the pilot, the same problems in calm words slipped past the open model in 67% of chains, and past the two frontier models in none. Try the replay browser, or run the live demo on your own computer. Everything is open, and every number can be rebuilt without an API key.

Live: https://aatmaj28.github.io/bad-news-bench/
Code: https://github.com/aatmaj28/bad-news-bench
