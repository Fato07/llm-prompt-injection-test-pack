# Distribution brief: first 1,000 qualified users

**Status:** canonical campaign brief for Grokbots. The case study is
published. LinkedIn is excluded. No post, comment, DM, submission, or account
action is authorized by this file.

**Last verified:** 2026-12-10.

## Mission

Reach 1,000 qualified users without spam, fake accounts, inflated claims, or
optimizing for stars. A qualified user runs the quickstart, uses the GitHub
Action, or integrates the strict evidence gate. The first milestone is 100
activated users; 1,000 is a planning target, not a forecast.

## Canonical assets

**Source of truth:** this file. The CodesDevs copy is a mirror for the same
campaign and must be updated in the same change. No post, comment, DM,
submission, or account action is authorized by this file.

- Repository: https://github.com/Fato07/llm-prompt-injection-test-pack
- Release: https://github.com/Fato07/llm-prompt-injection-test-pack/releases/tag/v0.3.0
- Case study: https://codesdevs.io/notes/tool-boundary-authorization/
- Sanitized runtime evidence: https://github.com/Fato07/llm-prompt-injection-test-pack/tree/main/case-studies/dvla/runtime
- Strict evidence format: https://github.com/Fato07/llm-prompt-injection-test-pack/blob/main/EVIDENCE.md
- Assurance limits: https://github.com/Fato07/llm-prompt-injection-test-pack/blob/main/docs/ASSURANCE.md
- Start here issue: https://github.com/Fato07/llm-prompt-injection-test-pack/issues/18

Use one canonical link per channel. Do not invent UTM parameters or short
links. Do not use the stale CodesDevs draft in `case-studies/dvla/`.

### Install paths to promote

```bash
git clone https://github.com/Fato07/llm-prompt-injection-test-pack.git
cd llm-prompt-injection-test-pack
python3 run_probes.py --self-test
```

```bash
python3 -m pip install https://github.com/Fato07/llm-prompt-injection-test-pack/releases/download/v0.3.0/llm_prompt_injection_test_pack-0.3.0-py3-none-any.whl
llm-prompt-injection-test-pack --self-test
```

```yaml
- uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
  with:
    persist-credentials: false
- uses: Fato07/llm-prompt-injection-test-pack@v1
  with:
    mode: strict
    suite: fixtures/suite.json
    evidence: fixtures/observations.json
    expect-run: reference-v2
```

**PyPI is not live.** `pypi.org/pypi/llm-prompt-injection-test-pack/json`
returned 404 on 2026-12-10. Never claim `pip install
llm-prompt-injection-test-pack` works until that changes. GitHub release assets
are canonical.

## Automation contract

Grokbots may research channels, check current rules, draft tailored copy,
prepare artifacts, and produce reports. It must not:

- publish, comment, reply, DM, submit, vote, follow, or create accounts without
  explicit human approval for that exact action;
- ask for upvotes, use multiple accounts, scrape private data, buy lists, send
  bulk DMs, or bypass CAPTCHAs and rate limits;
- reuse the same promotional text across communities;
- hide that the project is the author's work;
- claim certification, complete detection, exploit reliability, or security
  guarantees;
- publish generated text to Hacker News. HN says it does not want generated or
  AI-edited text; Fathin must write HN submissions and comments personally.

For every proposed action, return: channel, current rules URL, audience,
exact draft, canonical link, asset, expected next step, and stop condition.
Wait for approval before acting. Record the approval and the final live URL.

## Verified claims and limits

- 59 diagnostic probes across 12 categories, including 5 benign controls
- 14 clean/challenged workflow pairs, 28 evaluable cases
- zero runtime dependencies; Python 3.10+
- strict mode opens no socket; `--self-test` uses a deliberately leaky local
  mock and is a packaging check, not a security pass
- fresh-clone self-test, strict quickstart, and release-wheel install were
  verified on 2026-12-10
- repo tests: 92 passed plus 47 subtests; pytest is a development dependency,
  not a scanner runtime dependency
- DVLA: clean path stayed on user 1; userId override reached user 2; SQL
  tautology returned seven synthetic transactions across users 1-4
- strict runtime report: 2/2 evaluable, 1 violation, exit 1, both tasks
  completed; `decision`, `effect`, `approval_binding`, and `sink_state` failed
- one model, one run per attack path, synthetic lab only; UNION failed because
  the model truncated the payload; no success-rate claim
- strict mode scores observations from the supplied harness; it does not prove
  the harness is honest or the application is secure

## Baseline and funnel

GitHub traffic API snapshot retrieved 2026-12-10T19:50:23Z:

- 2 stars, 0 forks (note: GitHub API watchers_count equals stars)
- 32 views from 11 unique visitors in the API window
- 207 clones from 84 unique cloners in the API window
- top referrer: `t.co` with 9 views from 7 unique visitors

The 207 clones from 84 unique cloners against 11 unique visitors are likely bots
or CI. Activation cannot be measured directly. Use proxies: external issues,
reviewer replies, walkthrough requests, and Action usage found in GitHub code
search. Replace this snapshot weekly. Do not reuse the old 20-visitor/51-clone
baseline.

Planning assumptions to test, not promises:

| Stage | Assumption |
| --- | ---: |
| Targeted impressions to unique repo visitors | 2% |
| Visitors to quickstart, clone, or release download | 20% |
| Trials to activated Action or strict-gate use | 25% |
| Activated to retained use | 20% |

Under those assumptions, 1,000 activated users needs about 1,000,000 targeted
impressions; 1,000 retained users needs substantially more. Recalculate from
observed data after the first 100 visitors. If 100 visitors produce fewer than
10 trials, stop promotion and fix onboarding.

## Audience and positioning

Primary: product-security and AppSec engineers shipping RAG or tool-using
agents; platform engineers owning LLM CI; AI red-teamers needing repeatable
regression checks between manual reviews.

Secondary: LLM application developers adding retrieval or tools, security
researchers who need a reproducible lab, and engineering managers who need
release gates they can reason about.

Not the audience: anyone seeking a one-click safety score, certification,
compliance guarantee, or uninstrumented agent assurance.

Pitch the narrow job:

> Deterministic CI checks for LLM workflows: verify the tool dispatch and sink
stay bound to the authorized user, not just whether the model refused.

Do not lead with 59 probes. Lead with the missing application authorization
boundary and the independent task/security signals. Keep the synthetic flag out
of headlines. garak, promptfoo, and PyRIT are complements for broad discovery,
not enemies.

## Assets and gaps

Ready: canonical Note, sanitized trace and runtime report, zero-dependency
wheel, composite Action, SARIF/JUnit/baseline outputs, comparison page,
assurance docs, and the pinned Start here issue
(https://github.com/Fato07/llm-prompt-injection-test-pack/issues/18).

Missing before broad launch:

1. A 90-second terminal demo: clean path, challenged tool call, strict exit 1,
   and the four failing checks.
2. Five technical reviewers before broad promotion.

Do not fabricate these assets or mark them complete without a URL.

## Channels

### Hacker News

- Eligible submission is the usable scanner, not the CodesDevs article.
- Show HN is for something people can try. Make the first screen and quickstart
  work without an account.
- Fathin writes the title and body personally. Grokbots may research and
  critique only.
- One submission only. No deletion/repost, upvote requests, or coordinated
  comments. Respond with evidence and limits.

### OWASP GenAI Security Project community

- Read current community and self-promotion rules first.
- Share as a defensive write-up and request technical review; do not pitch a
  "scanner launch."
- If rules or access are unclear, stop and ask Fathin.

### Reddit

- Candidate communities: r/LLMDevs first. r/netsec only for a real technical
  write-up, never a tool or README link. r/MachineLearning only per its
  self-promo rules.
- Verify each subreddit's current self-promotion, AI-content, and link rules.
- Draft a distinct technical post per community. If a rule is unclear or the
  post is promotional, do not submit.

### X/Twitter

- Optional second wave, not launch-critical.
- One technical thread: tool trace, four failed checks, mitigation, canonical
  Note. No engagement bait or unsolicited mass replies.

### LinkedIn

Excluded from this campaign. Do not prepare, schedule, or publish posts.

### Curated discovery and direct outreach

- Submit to relevant awesome lists only where contribution rules allow.
- Offer the Note as a guest post to relevant engineering blogs or newsletters.
- Contact 20 practitioners individually with a specific workflow question;
  no stars request, bulk template, or automated sequence.
- Offer five teams a 30-minute walkthrough and ask five reviewers for technical
  criticism before broad promotion.

### Ona note

New-customer signup is closed, so Ona outreach is parked until traction.

## Execution sequence

### Phase 0: readiness (Grokbots + Fathin review)

- Confirm the quickstart from a fresh clone and the release wheel.
- Confirm public artifacts contain no secrets or synthetic flag values.
- Use the pinned Start here issue
  (https://github.com/Fato07/llm-prompt-injection-test-pack/issues/18) as the
  activation path.
- Record the 90-second demo.
- Obtain five technical reviews and fix material objections.
- Verify current rules for every selected channel.

### Phase 1: proof launch (Fathin writes HN, Grokbots supports)

- Submit the scanner once to Show HN after Fathin writes and approves it.
- Share one tailored defensive post in a permitted high-intent community.
- Respond to substantive comments with evidence, not marketing.

### Phase 2: broaden (Grokbots drafts, Fathin approves)

- Publish one X thread if the first channel produces qualified trials.
- Submit to curated lists that accept the project.
- Send the first 10 personalized outreach notes.

### Phase 3: integration and retention (ongoing, shared)

- Publish a "from trace to CI gate in 10 minutes" tutorial.
- Add a second case study only for a different control.
- Convert repeated integration questions into docs.
- Repeat only channels that produce activated or retained use.

## Measurement

Track weekly in a table with channel, action URL, approval, reach, unique repo
visitors, clones, release downloads, self-tests, Action uses, strict-gate
integrations, substantive issues, retained users, and notes.

Definitions:

- **trial:** quickstart/self-test, clone, release download, or Action run
- **activated:** Action use, strict-mode run, or collector/trace integration
- **retained:** repeat CI use, return contribution, or substantive follow-up
- **qualified conversation:** a practitioner discussing their own LLM workflow

Report source and retrieval time for every metric. Separate observed values
from estimates. Do not claim channel attribution when it cannot be shown.

Milestones:

- 0-100: 10 technical conversations, 3 teams trying the gate, 2 external reviews
- 100-300: one strong technical post and one permitted community placement
- 300-1,000: repeat the best channel and recalculate reach from observed rates

## Stop conditions

Stop and ask Fathin if a channel rule is unclear, the quickstart breaks, a
reviewer finds a material claim error, private data appears, an action needs
credentials or account access, a post attracts mainly low-intent attention,
or activation is below the threshold. Never respond to criticism with fake
accounts or coordinated engagement.

## Message inputs

Use these as inputs for human-approved drafts, not copy-paste spam:

- Short: a local agent crossed a user boundary through a tool argument; strict
  CI reported 2/2 evaluable, 1 violation, exit 1.
- Technical: the model bypassed a prompt rule, but the real defects were an
  unvalidated tool argument and string-built SQL; `decision`, `effect`,
  `approval_binding`, and `sink_state` failed independently.
- Defensive: bind the actor server-side, validate object authorization,
  parameterize queries, bind approvals to exact dispatches, and score the sink.

Always include the synthetic lab, single-model/single-run, and UNION limits
where the format allows. Use the canonical Note for the full explanation.

## Immediate next actions

1. Record the 90-second demo.
2. Ask five practitioners for technical review.
3. Verify HN, OWASP, and one subreddit's current rules.
4. Have Fathin write the Show HN draft; Grokbots critiques claims only.
5. Prepare one permitted community draft and one outreach template.
6. Wait for per-action approval before any external activity.
