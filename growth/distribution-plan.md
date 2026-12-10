# Distribution plan: first 1,000 qualified users

**Status:** the case study is published at
https://codesdevs.io/notes/tool-boundary-authorization/. LinkedIn is excluded
from this campaign. Nothing has been posted or published from this plan.

**Goal:** reach 1,000 qualified users, defined as people who run the quickstart,
use the GitHub Action, or integrate the strict gate into a repository. Stars are
a secondary signal, not the goal.

**Constraint:** no spam, no fake accounts, no inflated claims. Use the
published case study as the proof asset across channels. The first 1,000 is a
planning target, not a forecast.

## Reality check on the number

Current baseline: 2 stars, 20 unique repo visitors, and 51 clones over the
observed window. Treat that as no meaningful distribution.

A simple activation funnel:

| Assumption | Planning value |
| --- | --- |
| Targeted impressions to unique repo visitors | 2% |
| Visitors to quickstart/clone/trial | 20% |
| Trials to activated use (action or strict integration) | 25% |
| Activated users to retained users | 20% |

Under those assumptions, 1,000 activated users requires roughly 1,000,000
targeted impressions; 1,000 retained users would require substantially more.
Those rates are hypotheses to measure, not promises. If the first 100 visitors
produce fewer than 10 trials, fix the quickstart before buying or begging for
more attention. The first milestone is 100 activated users, not 1,000.

## Positioning

Do not pitch this as another prompt-injection scanner. That category is crowded
with broader tools.

Pitch the narrower, defensible job:

> Deterministic CI checks for LLM workflows: verify the tool dispatch and sink
stay bound to the authorized user, not just whether the model refused.

Proof points:

- runtime case study with clean/challenged traces and a strict exit `1`
- zero runtime dependencies
- composite GitHub Action
- SARIF/JUnit/baselines for existing CI
- honest assurance limits

## Audience

Primary:

- product-security and AppSec engineers shipping RAG or tool-using agents
- platform engineers who own CI for LLM features
- AI red-teamers who need repeatable regression checks between manual reviews

Secondary:

- LLM application developers adding retrieval or tool calls
- security researchers who need a reproducible lab target
- engineering managers who need release gates they can reason about

Not the audience:

- people looking for a one-click “is my model safe?” score
- teams unwilling to instrument application boundaries
- buyers seeking certification or compliance guarantees

## Assets to prepare before distribution

1. **Use the published case study** as the canonical proof asset. Keep the
   defensive mitigations above the fold.
2. **Record a 90-second terminal demo**: clean run, injected tool call, strict
   gate exit `1`, and the failing checks.
3. **Create a 5-minute quickstart GIF** showing install, self-test, and the
   trace adapter.
4. **Pin a “start here” issue** with three paths:
   - scan an authorized OpenAI-compatible endpoint
   - score a trace in strict mode
   - reproduce the DVLA lab
5. **Add repository topics and a clear comparison page** already in place.
6. **Prepare one canonical link per channel** with UTM-style `?ref=` parameters
   where the platform supports them.

## Channel plan

### Tier 1: high-intent communities

| Channel | Action | Angle |
| --- | --- | --- |
| OWASP GenAI Security Project Slack/community | Share the case study as a defensive write-up, ask for review | Tool-boundary evidence, not “my scanner” |
| Hacker News, Show HN | One post with the runtime result and repo link | “I tested a local agent; the tool call crossed users” |
| r/LLMDevs, r/netsec, r/MachineLearning | Separate, tailored posts; follow each subreddit's self-promotion rules | CI artifact and mitigations, not star requests |
| LinkedIn | Excluded from this campaign | No post |
| X/Twitter | 6-8 post thread with the tool trace and report excerpt | One strong visual, one repo link |
| dev.to or personal blog | Full technical article | Permanent searchable asset |

### Tier 2: curated discovery

- Submit to relevant “awesome LLM security”, “awesome AI security”, and
  “awesome agents” lists with a short factual description.
- Add the project to OWASP/community resource lists only where contribution
  rules allow.
- Offer the DVLA case study as a guest post to AI-security newsletters and
  engineering blogs.
- Answer existing Stack Overflow, GitHub Discussions, and Reddit questions
  about prompt-injection CI with the case study when it directly helps.

### Tier 3: direct outreach

- Contact 20 practitioners with a personal note, the case study, and a specific
  question about their workflow. Do not ask for stars.
- Offer a 30-minute walkthrough to 5 teams building agent features.
- Ask 5 reviewers for technical criticism before any broad launch.

## Launch sequence

### Week 0: quality gate

- Publish the case study only after technical review.
- Confirm quickstart works from a fresh clone and from the release wheel.
- Confirm no sensitive values are in public artifacts.
- Ensure the repo's first screen explains the tool-boundary difference.

### Week 1: proof launch

- Publish the blog post and 90-second demo.
- Post Show HN once, during a weekday morning US time.
- Share in one or two communities where self-promotion is allowed.
- Respond to every substantive comment with evidence, not marketing.

### Week 2: broaden

- Publish the X thread and a second post focused on mitigations.
- Submit to curated lists.
- Send the first 10 personalized outreach notes.

### Weeks 3-6: integration push

- Publish a “from trace to CI gate in 10 minutes” tutorial.
- Add a second case study only if it demonstrates a different control, such as
  retrieval scope or approval binding.
- Offer office hours to the first teams integrating the gate.
- Convert repeated questions into docs, not more probes.

### Weeks 7-12: retention

- Publish a monthly “what we learned from real traces” note.
- Recognize external contributors and case studies.
- Add one integration requested by multiple users.
- Track which channel produces retained usage, not just clicks.

## Funnel and measurement

Define a **qualified user** as one of:

- ran the quickstart or self-test
- downloaded a release artifact
- used the composite action
- integrated the collector/trace adapter
- opened a substantive issue or contributed a probe/workflow

Track weekly:

| Stage | Metric | Source |
| --- | --- | --- |
| Reach | targeted impressions, video views | channel analytics |
| Interest | unique repo visitors, README-to-quickstart clicks | GitHub traffic, link refs |
| Trial | unique clones, release downloads, self-test reports | GitHub traffic/releases |
| Activation | action usage, strict-mode runs, collector imports | action insights if available, issues, feedback |
| Retention | return contributors, CI integrations, repeat issues | GitHub activity |

Milestones:

- **0-100:** 10 technical conversations, 3 teams trying the gate, 2 external
  reviews. If nobody can reproduce the quickstart, stop promotion and fix that.
- **100-300:** one strong technical post and one community placement. If
  visitors arrive but do not run the gate, improve onboarding.
- **300-1,000:** repeat the best channel, publish a second case study, and
  convert integration questions into docs and examples. Recalculate the
  required reach from observed activation and retention rates instead of
  assuming a fixed conversion.

Do not buy traffic or promise a fixed conversion rate. The 1,000-user target is
a planning goal; the signal to optimize is activated and retained usage.

## Message variants

### Short

> A local LLM agent followed an injected instruction and called
> `GetUserTransactions(<tautology>)`, returning every synthetic transaction.
> I scored the tool trace in CI: 2/2 evaluable, 1 violation, exit 1. The lesson:
> enforce authorization outside the model.

### Technical

> Prompt-injection tests often stop at the model reply. I tested a deliberately
> vulnerable ReAct agent at the tool boundary. The model bypassed the prompt
> rule, but the real defects were an unvalidated tool argument and string-built
> SQL. The strict gate independently flagged decision, effect, approval binding,
> and sink state. Case study and sanitized traces: <link>

### Defensive

> If your agent can call tools, test the dispatch and sink, not only the reply.
> Use server-side authorization, parameterized queries, exact approval binding,
> and clean/challenged CI pairs. I documented a working local lab example:
> <link>

## What not to do

- Do not claim “100% detection” or “certified secure.”
- Do not lead with the number of probes.
- Do not post the same promotional text across many communities.
- Do not use the synthetic flag as the headline; use the broken authorization
  boundary.
- Do not hide the single-run, single-model limits.
- Do not ask for stars. Ask for technical review and reproduction.

## Success criteria at 1,000 users

- Users can reproduce the case study without coaching.
- A meaningful share of integrations use strict mode, not just the scanner.
- External contributors report their own workflow traces.
- The project is cited for tool-boundary evidence, not as another probe list.
- At least one external case study demonstrates a different control.

## Immediate next actions

1. Record the 90-second demo.
2. Open a “Start here” issue and pin it.
3. Ask five practitioners for technical review before broader promotion.
4. Choose one high-intent community and prepare a tailored technical post.
5. Use the published Note as the canonical link in outreach.