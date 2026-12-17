# ELEVATE

*What I learned building a social media agent that remembers each creator's results instead of asking for them again.*

The most useful thing a content-strategy agent can say is "your last three carousels about study routines outperformed everything else you posted." Almost none of them can say it, because by the time you open a new chat they've forgotten you exist.

I built Elevate to fix that. It's a social media engagement agent for content creators, and the whole design hangs on one decision: every creator gets their own persistent memory bank, and every agent reads from it before it says anything.

## What Elevate does and how it hangs together

Creators who use AI tools for planning all hit the same wall. You paste in your niche, your tone, your goals and what you posted last month. You get advice. Next week you do it again, because the tool has no idea what worked. The advice is also generic, because "post consistently and use short-form video" is what a model says when it knows nothing about you.

Elevate is three agents that share a room (we run them in Band Desktop, on top of OpenCode):

| Agent | Job |
|---|---|
| Strategist | Recalls memory, drafts posts in the creator's voice |
| Reviewer | Checks drafts for voice match, repetition, invented claims and safety |
| Analyst | Finds what's working across the creator's past results |

The agents don't post anything and don't scrape social accounts. Creators tell the system how their posts did, and the agents work from what they were told. That is a deliberate boundary. It keeps the system out of platform API terms and, more importantly, keeps the memory honest: everything in it came from the creator or from a draft the creator edited.

The memory layer is [Hindsight](https://github.com/vectorize-io/hindsight), an open-source agent memory system. The rest of this post is mostly about why I picked it and how the three agents use it differently.

## The through-line: memory is a data model, not a longer prompt

My first prototype was the obvious one. Keep a JSON file per creator, stuff it into the system prompt, done. It worked for about four posts.

The failure mode wasn't context length. It was that the file had no structure the agents could use. A creator's voice, their goals, a post's engagement numbers and a note they typed after editing a draft were all just text in one blob. The Strategist couldn't ask "what happened the last time I wrote a hook like this?" and the Reviewer couldn't ask "has this creator already posted this idea?" without the model re-reading and re-interpreting the whole history on every call.

What I wanted was a memory system with three distinct operations, because my three agents needed three distinct things. [Hindsight's docs](https://hindsight.vectorize.io/) describe exactly that split, and it mapped almost one-to-one onto my agent roles:

- **retain** writes something into memory.
- **recall** pulls back what's relevant to a query.
- **reflect** reasons across memories to produce a conclusion, rather than just fetching them.

If you want the background on why this beats a growing prompt, Vectorize has a good overview of [what agent memory is and why it matters](https://vectorize.io/what-is-agent-memory). I won't repeat it. The short version of my own experience: once I stopped treating memory as text I pasted in and started treating it as something agents call, the architecture got simpler.

## One bank per creator

The first design decision, and the one I'd defend hardest, is isolation. Each creator gets a bank named `creator-<name>`:

```python
def bank_for(creator: str) -> str:
    return f"creator-{creator.strip().lower()}"
```

That's the entire tenancy model. There is no `WHERE creator = ?` filter that someone can forget to apply. If the Strategist is working for Ananya, it is physically talking to `creator-ananya`, and Meera's engagement numbers aren't in the search space at all.

I chose this over one shared bank with metadata filters because of what a leak looks like. In a content tool, a leak is the Strategist telling one creator "your audience loves bold hot takes" because it blended in another creator's data. That's not a crash, it's confidently wrong advice that nobody notices. Making cross-creator contamination structurally impossible is cheaper than testing for it.

The cost is that you can't easily ask cross-creator questions ("which hook style works best across all fitness creators?"). I'm fine with that. If I ever want it, it should be an explicit, separate, aggregate pipeline, not an accident of retrieval.

## retain: what gets written, and what deliberately doesn't

Four kinds of things go in:

1. **Voice**: how the creator writes, what they'd never say.
2. **Goals**: grow a newsletter, get speaking invites, whatever they told us.
3. **Results**: per-post engagement as the creator reports it.
4. **Edits**: the diff between the draft we gave them and what they actually published.

The last one is the one I'd copy first. A creator's edits are the highest-signal voice data you will ever get, because they're a correction to a specific output, in context, for free. "Make it less salesy" is something a creator says once. Deleting an exclamation mark from every draft for three weeks is something they do without ever saying it.

```python
from hindsight_client import Hindsight
import os

client = Hindsight(
    base_url=os.environ["HINDSIGHT_URL"],
    api_key=os.environ["HINDSIGHT_API_KEY"],
)

def retain_edit(creator: str, draft: str, final: str, platform: str):
    client.retain(
        bank_id=bank_for(creator),
        content=(
            f"On {platform} the creator edited our draft before posting.\n"
            f"Draft: {draft}\nPosted: {final}"
        ),
    )
```

I write memories as short natural-language statements with the context attached (platform, what changed) rather than raw rows. Retrieval later is a language query, so the stored text should read like something you could answer a question with.

What doesn't get retained: anything the creator didn't tell us. No inferred demographics, no guessed follower counts. If the system never saw a number, no agent can quote one.

## recall before every draft, and every review

Recall is not an optional tool the model might reach for. It's step one in the instructions for both the Strategist and the Reviewer:

```text
Before drafting or reviewing, call recall for this creator's bank.
Query for: voice, goals, and past posts on this topic.
Only state results that appear in recalled memory.
If recall returns nothing relevant, say you have no data yet.
```

I put it in the agent instructions as a hard ordering, not a suggestion, because models skip optional retrieval when they feel confident. Confidence is exactly when you don't want them skipping it.

The Reviewer calling recall is the part people don't expect. It doesn't just check a draft against a style guide. It checks the draft against the creator's own history, which is how it catches two things a stateless reviewer can't:

- **Repetition.** "You posted this same angle on the 3rd and it was your weakest week."
- **Invented claims.** If the draft says "my last post got 10k views," the Reviewer looks for that in memory. No record, no claim.

## reflect: the Analyst's whole job

Recall answers "what did we store about X?" Reflect answers "what does all of this add up to?" That's a different question, and it's the one the Analyst exists for.

```python
def what_is_working(creator: str):
    return client.reflect(
        bank_id=bank_for(creator),
        query=(
            "Across this creator's posts, which formats, topics and "
            "posting patterns correlate with stronger engagement? "
            "Cite the posts you are basing this on."
        ),
    )
```

The "cite the posts" line matters. A pattern claim with no evidence is just a vibe. I'd rather the Analyst say "two of three posts with a question in the first line did better, which is thin, treat it as a hypothesis" than present a pattern as fact. When the sample is small, the right output is hedged.

## What it looks like in practice

Three interactions, in the order I'd show them to a skeptical colleague.

**A brand-new creator, no history:**

> **Creator:** I am a trainee educator. What is working for me?
>
> **Elevate:** I don't have any results for you yet, so I can't tell you what's working. Tell me about a few recent posts and how they did, and I'll start there.

No made-up trends, no generic filler dressed up as insight. For a tool whose entire pitch is evidence-based advice, "I don't know yet" is the most important behaviour to get right, and the empty-recall rule is what makes it reliable.

**A creator with saved results, in a fresh room:**

> **Creator:** I'm ananya. Plan my next post.
>
> **Elevate:** Your posts on study routines have outperformed your general motivation posts. Your carousel versions did best. I'd draft a carousel on study routines, in your usual direct voice, and skip the exclamation marks you've been cutting from drafts.

The new room is the point. Nothing about Ananya lives in the conversation. It lives in `creator-ananya`, so a brand-new session knows her as well as the last one did.

**The Analyst, across many posts:**

> **Creator:** Creator: meera. What is working for me?
>
> **Analyst:** Based on your saved posts, ...

The Analyst answers from reflect, with the posts it relied on listed so Meera can disagree with the evidence instead of just the conclusion.

## What I'd tell you before you build something similar

**1. Give each agent the memory operation that matches its job.** Drafting needs recall. Reviewing needs recall against history. Pattern-finding needs reflect. When I tried to give every agent the same generic "memory" tool, behaviour got muddy fast.

**2. Isolate by bank, not by filter.** If a mistake would be silent and plausible-sounding, make it impossible rather than unlikely.

**3. Store corrections, not just outputs.** The delta between what the agent produced and what the human shipped is the best training signal in the system, and it's sitting in your logs.

**4. Make "no data" a first-class answer.** Write the empty-recall behaviour explicitly and test it first. Most agent failures that feel like hallucination are really missing-data cases nobody specified.

**5. Be honest about the boundary.** Elevate only knows what creators tell it. That limits it, and it also makes every claim traceable. I'll take a traceable system over a clever one.

Hindsight was the right call mostly because it let me delete code. I wasn't maintaining a retrieval layer, a summarizer and a tenancy scheme. I was calling three verbs and deciding what to say to them. The interesting engineering ended up in the agent instructions and the data boundaries, which is where I wanted to spend my time anyway.
