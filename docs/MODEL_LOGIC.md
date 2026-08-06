# So, what is this model actually doing?

Here's the plain-English version of everything the code does, walked through in the order the crisis itself unfolds rather than the order the files happen to sit in. If you want the receipts — file names, line numbers, exact formulas — those exist in the git history of this document and in the source itself; this version is for understanding the shape of the thing first.

## The one-sentence version

The Strait of Hormuz is the narrow shipping lane between Iran and Oman that roughly a fifth of the world's seaborne oil has to pass through. If that lane gets choked off — by attacks, blockade, mines, insurance companies refusing to cover ships, whatever — the world suddenly has less oil arriving than it wants to burn. This model is a spreadsheet's more sophisticated cousin, built to answer one question: given how much oil is missing, how long can everyone's stockpiles cover the difference before someone, somewhere, is forced to go without? And once the stockpiles start running thin, does the world just... run out, or does a punishingly high price step in and choke off enough demand that a full crisis is avoided?

That's it. That's the whole model, at the level of "what is it for." Everything below is how it actually gets there.

## We don't start at the beginning — and that's a deliberate choice

You'd think a crisis model would start on day one of the crisis. This one doesn't. It starts 133 days in.

Here's why: rather than trying to simulate every twist of the first four-plus months of this crisis from scratch — the initial shock, the early shut-ins, the early drawdown of stockpiles — the model takes a snapshot of where things stood on July 8, 2026, and starts running forward from there, calling that moment "day zero." Think of it like picking up a book at chapter six instead of chapter one: you get filled in on what happened before ("the commercial oil buffer already lost about 570 million barrels by this point, the floating-storage cushion is already gone, two international release programs have already been drawing down for months") and then the story continues from there in real time.

Why do it this way instead of running the whole thing from the actual outbreak? Because trying to re-simulate four months of chaotic, already-observed history is a waste of effort and an invitation for compounding errors — better to take the best available snapshot of "where things actually are right now" and build forward from solid footing. What that snapshot doesn't have is a lot of double-checking: most of those starting numbers come from one earlier run of an older version of this same model, treated as a given rather than re-derived, and only one of them (how much oil an international coordinated-release program has left to give) was checked against an actual outside report and corrected. So we're building on top of a foundation that is mostly self-consistent, but not independently verified in most of its parts. Worth knowing, if you're about to lean hard on a headline number this model spits out.

## The oil that's missing, and how that changes as the weeks go by

This is the physical heart of the model: how much oil is the world actually getting, day by day, compared to how much it wants?

**The chokepoint itself.** Picture the Strait of Hormuz as a single, narrow pipe. Oil produced in the Gulf region has to get to market one of two ways: straight through that pipe (call this "the corridor"), or around it via an overland pipeline that skips the strait entirely (call this "the bypass"). Here's an easy mistake to make and one the model is careful to avoid: the bypass pipeline is not extra oil. It's an alternate route for the same oil. So the amount of Gulf oil that actually reaches the world market on any given day is capped by two things at once — how much oil the Gulf is even producing that day, and how much total capacity the corridor-plus-bypass combination can carry. Whichever of those two is smaller is what wins. Right now, it's production that's the bottleneck, not the pipes — the pipes could carry more than what's currently being produced, so widening them wouldn't actually help. That's worth sitting with for a second, because it's counterintuitive: you'd think "more pipeline capacity always helps," and in this situation, today, it genuinely doesn't.

**Everything outside the Gulf** — the rest of the world's oil production that never had to go anywhere near the strait — is treated as a fixed, steady number. The model doesn't try to guess whether other producers will ramp up to fill the gap. It just assumes they don't, unless someone manually tells it to assume a specific disruption elsewhere (there's a small dial for "what if Kazakhstan's Black Sea export route also gets disrupted," for instance, but it's off by default).

**Then there are four separate stockpiles, each acting like its own piggy bank, each draining on its own schedule:**

- A backlog of oil that had been sitting in floating storage — tankers essentially parked at sea — waiting to be released. This one's already empty by the time the model's clock starts.
- An internationally coordinated strategic release program with roughly 100 million barrels left in the tank, being drawn down at a steady pace until it runs dry, expected sometime around five months into the model's run.
- China's own strategic and commercial reserves, being drawn on to offset a chunk of China's own collapsed oil imports — this one is the model's biggest genuine unknown, because nobody outside China really knows how much of China's import shortfall is being absorbed by releasing reserves versus just consuming less. The model has to guess a 50/50 split, and that guess alone can shift the answer to "when does this reserve run dry" by more than two and a half months in either direction.
- A pulse of oil that got loaded onto tankers before the crisis and rerouted the long way around Africa (via the Cape of Good Hope) instead of through the strait — a one-time, self-exhausting trickle that finishes arriving a few months in.

All four drain independently and none of them refill. When they're gone, they're gone, and whatever gap they were covering falls back onto the world's remaining stockpiles.

**One thing worth flagging honestly:** while writing up this explanation and actually tracing through the code line by line, a real inconsistency turned up. The documentation and the configuration comments both say the strait's throughput capacity is supposed to stay flat — frozen — under the model's default "nothing changes" scenario, because there's a switch in the code meant to hold it there. But that switch never actually gets flipped in the code path the main program runs. So in practice, the corridor's throughput capacity does quietly ramp up over the course of the run, contradicting what the documentation claims is happening. The reason nobody's noticed yet is that it doesn't currently matter — as explained above, production is the bottleneck right now, not pipe capacity, so a wider (imaginary) pipe changes nothing about the actual output. But it's a live discrepancy between what the model says it's doing and what it's actually doing, and it's the kind of thing that would matter a great deal the moment someone runs a scenario where the pipes, not production, become the limiting factor.

## What happens to demand

Global demand for oil doesn't just sit still while all this is happening — it gets chipped away at from two directions.

First, there's a flat, government-mandated reduction assumed right off the top: various countries imposing administrative rationing, essentially deciding by policy to use less rather than letting the market sort it out. This is a fixed number the model assumes and never adjusts — it doesn't get looser or tighter as the crisis evolves.

Second — and this is the more interesting mechanism — there's demand destruction driven by price itself. As the price of oil rises, people and businesses use less of it: flights get more expensive so fewer are booked, marginal industrial uses get shelved, that sort of thing. The model captures this with a formula calibrated so that doubling the price destroys a modest single-digit percentage of demand, and it has a builtin sense of stickiness — people don't instantly change their behavior the moment a price ticks up; there's a lag of a few months before demand actually catches up to where a given price level would eventually pull it. That lag is deliberate: real economies adjust to sustained price shocks over quarters, not days.

## Two different "prices," and the model's refusal to guess one of them

This is maybe the single most important distinction in the whole model, so it's worth being very precise about it.

There's the **price the market is actually charging** — what you'd see on a screen if you looked up oil futures right now. The model does not predict this. Full stop. It takes an actual observed price curve (built from real market data) and, for any date beyond where that real data runs out, just holds the last known price flat. It never tries to guess where the market is headed. That's a deliberate, disciplined choice, not a missing feature — a huge amount of intellectual honesty in this project comes down to refusing to pretend it can forecast prices when it can't.

Then there's a completely different number: **the price that *would* be required** to close the remaining supply gap through demand destruction alone, if nothing else helped — no stockpiles, no rationing, just "how expensive would oil have to get before people voluntarily used exactly as little as is available." This second number is something the model actually calculates fresh at every step, by essentially running the demand-destruction formula backwards. It never looks at what the market price actually is; the two numbers are kept scrupulously separate so that one can't leak into (or bias) the other.

And here's the twist: under the gap sizes this crisis has produced, that "required price" number comes out looking absurd — the kind of number that no market in history has ever actually reached, not even during the worst oil shocks of the 1970s and 80s or the 2008 spike. When that happens, the model refuses to report it as a real dollar figure. Instead of printing "$40,000 a barrel" (which would be true math but a meaningless real-world claim), it prints something closer to "this number has left the realm of anything we've ever observed, treat it as a direction, not a price." This isn't the model being coy — it's a hard guardrail written directly into the reporting code, checked against the actual historical ceiling (the inflation-adjusted 2008 all-time-high Brent price) and against how much demand destruction has ever actually been observed in a real crisis. If either line is crossed, the number gets flagged as symbolic rather than literal, and stays that way in every printed report. What does survive, even when the "required price" itself is off the charts, is a more modest and much more defensible number: how much of the gap price *could plausibly* close while staying inside the bounds of anything humanity has actually lived through. That smaller number is the one worth quoting; the astronomical one is not.

## The savings account, and why it doesn't drain at a constant rate

The commercial oil buffer — think of it as the world's collective checking account for oil, the inventory sitting in storage tanks ready to smooth over short-term gaps — gets drawn down to cover whatever the price mechanism doesn't manage to destroy on its own. But it can't be drawn down infinitely fast.

The model treats the maximum daily withdrawal rate the way you might think about a well running low: the fuller the tank, the faster you can pull from it; the closer it gets to some minimum operating floor, the slower and more cautious the draw becomes, tapering down smoothly rather than hitting a wall. This isn't an arbitrary flourish — it's meant to reflect something physically real about how tank farms and terminals actually operate. A nearly-empty distribution system genuinely can't move oil as fast as a full one can, for the same reason you can't pour from an almost-empty pitcher as fast as a full one.

Run the numbers on this model's current settings, and a genuinely interesting finding falls out: given how depleted the buffer already is by day zero, and how big the ongoing gap is, this system is rate-limited — bumping against its own maximum draw speed — every single day of the entire year the model simulates. It never gets a break. This has a strange side effect worth knowing about: because the maximum draw rate only cares about how full the buffer itself is (not about which upstream mechanism is feeding or draining it), whether China's reserves or the international release program run out sooner or later barely matters to the buffer's own trajectory — it ends up in almost exactly the same place either way. The bottleneck is the buffer's own physical throughput limit, not which particular external stockpile happens to still have oil in it.

The US Strategic Petroleum Reserve gets modeled completely separately, with its own version of the same "draws slower as it empties" logic, plus two distinct legal floors it isn't allowed to draw below — a standard one and a rarely-used emergency-authority one that removes some (not all) of the restriction. Under the pace the US has actually been drawing at recently, this reserve does hit its effective floor partway through the model's run and essentially stops contributing after that.

## So what does the model actually spit out?

At the end of a run, the headline numbers look roughly like this: on day one, the model estimates the physical gap between what's produced and what's demanded runs a few million barrels a day past what the buffer alone can currently cover. China's own reserve cushion is projected to run dry roughly four months in; the international release program, a bit over five months in. The main commercial buffer settles into a steady, rate-limited decline and ends the year at a level meaningfully below where it started but not at zero. On the price side, even the "modest, defensible" version of how much of the gap price could plausibly clear — while staying inside historical bounds — shrinks from roughly four million barrels a day near the start of the run to under three million a day by the ninety-day mark, simply because the buffer's own draw capacity is fading as it empties.

Every one of those numbers comes with strings attached — which policy path was assumed for the reserves, which supply configuration was toggled on, which price scenario was in play — and none of them should be quoted stripped of that context. The model is explicit about this everywhere it prints a result: it tags every headline figure with exactly what assumptions produced it, on purpose, so nobody downstream mistakes a conditional "if this policy path holds" number for an unconditional prediction.

## Things this model flatly refuses to do

Worth being blunt about the boundaries, because it's easy to read a model like this and assume it's smarter or more prophetic than it actually is:

- It will never tell you what oil will cost next month. It has no opinion on that whatsoever — it only ever repeats back the last real price it was given.
- It will not predict when or whether the war ends, or when the strait reopens. A human has to feed it a scenario ("what if things de-escalate on this date") — it never decides that for itself.
- It has no idea about gasoline, diesel, or propane specifically — it only tracks crude oil. Everything downstream of the refinery is out of scope entirely.
- It assumes every barrel takes the same amount of time to reach a refinery regardless of which route it actually took — even though, in reality, a tanker rerouted around Africa takes vastly longer than one that went straight through the strait. That distinction isn't modeled.
- It doesn't let any other oil producer in the world "step up" in response to high prices. Non-Gulf production is just a flat number, full stop, unless someone manually overrides it.
- It doesn't simulate any country, government, or organization making a decision. Every "what if" scenario is something a person switches on by hand, not something the model reasons its way into.
- It runs once per scenario, at one central set of assumptions, rather than spinning up thousands of randomized runs to give you a distribution of outcomes. Where uncertainty ranges do exist, they live in separate side-scripts, not baked into the main simulation loop.
- It knows nothing about financial market positioning — futures contracts, speculative bets, that whole world is untouched.
- It says nothing about anyone's income, government budgets, or the finances of the countries producing (or losing) the oil.

None of these are secretly half-built. They're absent by design, and the project's own documentation is unusually blunt about listing them out loud rather than letting a reader assume they're covered.

## What we're actually standing on

It's worth being honest that this whole structure rests on a foundation of estimates, some far sturdier than others.

The sturdiest pieces are the ones tied to something published and checkable — an actual government reserve report, an actual weekly oil-market data release, an actual historical price record. The shakiest pieces are the ones nobody outside a small number of institutions can actually see directly — how China is really splitting its import shortfall between "buying less" and "drawing down reserves" being the single worst offender, since there's genuinely no public data source that resolves it either way. A few numbers sit somewhere in between: real reports exist, but they're relayed secondhand through press coverage rather than sourced from the original document, which is a step down in reliability even when the number itself turns out to be roughly right.

The honest way to think about it: every headline figure this model produces is only as solid as its weakest input, and the weakest inputs tend to be exactly the ones that would move the answer the most if they turned out to be wrong.

## What would actually make this model better

Not a wish list of nice-to-haves — a ranked sense of where new information would genuinely change an answer, versus where it would just be reassuring without moving anything.

The single highest-value thing to nail down is that China reserve-versus-demand split. Nothing else in this model has a bigger gap between "how uncertain is it" and "how much does the uncertainty actually matter" — get that number right and a two-and-a-half-month uncertainty window on China's reserve exhaustion date collapses to something much tighter.

Close behind: anything about the physical damage to Gulf production and export facilities — how much capacity is truly gone for good versus just temporarily offline. Under the current settings this doesn't matter yet, because the model assumes no recovery happens at all in its default scenario — but the instant a real de-escalation starts, this becomes the single number most likely to determine whether recovery ever actually finishes within a year, or gets stuck partway.

Then there's a purely internal housekeeping item: that throughput-freeze inconsistency mentioned earlier deserves an actual fix or an honest correction to the documentation — not because it's changing any answer today, but because it's exactly the kind of quiet mismatch between "what we say we're doing" and "what the code is actually doing" that causes real trouble the day someone builds on top of it without noticing.

There's also an unresolved question sitting underneath the whole price mechanism: what "normal, pre-crisis" price the entire system should be measured against. Two candidate answers exist, both lower than what the model currently uses, and nobody's yet done the work of checking how much the price-side outputs would shift if the lower answer turned out to be the right one. Given that this single number rescales essentially every price-related calculation in the model, it's a bigger loose thread than its current low profile suggests.

And finally, worth naming honestly: not every uncertain number is worth chasing. Several of the widest, shakiest-looking estimates in this model — the exact current volume moving through the strait chief among them — turn out to have essentially zero effect on the model's central finding about when (or whether) the crisis resolves, because something else entirely is the actual bottleneck. Sharpening those numbers would make day-to-day figures a bit more precise, but wouldn't move the big picture at all. Knowing which is which — a genuinely load-bearing unknown versus a merely uncomfortable-looking one — is most of the value of doing this kind of audit in the first place.
