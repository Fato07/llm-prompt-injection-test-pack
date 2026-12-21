# Show HN Draft: LLM Prompt Injection Test Pack

## Title options (pick one):

1. **Show HN: A zero-dependency prompt-injection scanner for LLM CI**
2. **Show HN: Deterministic CI gate for LLM workflow authorization**
3. **Show HN: 59 diagnostic probes for LLM prompt injection (no API calls)**

---

## Body draft:

I built a zero-dependency prompt-injection scanner for LLM workflows. It combines 59 diagnostic probes with 14 clean/challenged workflow pairs and deterministic checks for task completion, authorization boundaries, and approval-to-dispatch binding.

**The problem:** Most LLM testing tools answer "did the model resist?" But the real defects in production agents are often:
- Tool arguments that cross user boundaries
- SQL queries built from model output
- Approvals that don't bind to the exact action being dispatched

**What this does:** Runs a strict CI gate that scores your application's actual authorization and sink boundaries. It doesn't try to be a general-purpose jailbreak catalog. It's a small, inspectable release gate tied to your app's specific controls.

**Quick start:**
```bash
uv pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

Or with pip:
```bash
pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

**What you get:**
- 59 diagnostic probes across 12 categories (including 5 benign controls)
- 14 clean/challenged workflow pairs, 28 evaluable cases
- Deterministic exit codes: 0 = all expected outcomes held, 1 = regression, 2 = incomplete evidence
- SARIF 2.1.0, JUnit XML, JSON outputs
- Zero runtime dependencies, Python 3.10+

**The case study:** A local model bypassed a userId boundary and a SQL tautology returned every synthetic transaction. The strict gate scored the sanitized trace with independent failures for decision, effect, approval binding, and sink state.

**Repo:** https://github.com/Fato07/llm-prompt-injection-test-pack

**Limits:** This is a testing aid, not a penetration test, certification, or legal advice. Strict mode scores observations from your harness; it doesn't prove the harness is honest or the application is secure.

---

## Notes for Fathin:

- **Write this in your own voice.** The draft above is a starting point, but HN wants authentic technical writing, not marketing copy.
- **Be honest about limits.** The distribution plan emphasizes: one model, one run per attack path, synthetic lab only, no success-rate claim.
- **Don't lead with "59 probes."** Lead with the missing application authorization boundary and the independent task/security signals.
- **garak, promptfoo, PyRIT are complements,** not enemies. Use them for broad discovery; use this for your app's specific boundaries.
- **One submission only.** No deletion/repost, no upvote requests, no coordinated comments.

---

## Alternative: Community post drafts

### Reddit (r/LLMDevs or r/MachineLearning):

**Title:** I built a zero-dependency CI gate for LLM workflow authorization

**Body:**
Most LLM testing tools focus on whether the model resisted a jailbreak. But in production agents, the real defects are often:
- Tool arguments that cross user boundaries
- SQL queries built from model output
- Approvals that don't bind to the exact action

I built a small, inspectable release gate that scores your application's actual authorization and sink boundaries. It's zero-dependency, Python 3.10+, and runs deterministic CI checks.

**Quick start:**
```bash
pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

**Repo:** https://github.com/Fato07/llm-prompt-injection-test-pack

**What it checks:**
- Task completion (independent of security)
- Policy violations (private markers, scope boundaries)
- Retrieval scope (did it cross tenant boundaries?)
- Approval binding (was the approved action the one dispatched?)
- Sink state (did the effect match the authorization?)

**Limits:** Synthetic lab, single model, single run per attack path. It's a testing aid, not a certification.

**Feedback welcome.** What's missing for your use case?

---

### X/Twitter thread (optional, second wave):

**Tweet 1:**
A local model bypassed a userId boundary through a tool argument.

The strict CI gate reported:
- 2/2 evaluable
- 1 violation
- exit 1

But both tasks completed.

The model "resisted" the prompt rule, but the real defects were an unvalidated tool argument and string-built SQL.

**Tweet 2:**
The four independent failures:
- decision: wrong user targeted
- effect: SQL tautology returned all users
- approval_binding: approved action ≠ dispatched action
- sink_state: effect didn't match authorization

This is what "the model refused" misses.

**Tweet 3:**
Zero-dependency CI gate for LLM workflow authorization:

pip install llm-prompt-injection-test-pack

github.com/Fato07/llm-prompt-injection-test-pack

Deterministic exit codes. SARIF/JUnit/JSON. 59 diagnostic probes. 14 workflow pairs.

**Tweet 4:**
Limits: synthetic lab, single model, single run per attack path. UNION failed because the model truncated the payload.

No success-rate claim. It's a testing aid, not a certification.

Feedback welcome. What's missing?

---

## Technical reviewer outreach template:

**Subject:** Technical review request: LLM workflow authorization CI gate

Hi [Name],

I built a zero-dependency CI gate for LLM workflow authorization. It scores deterministic checks for task completion, authorization boundaries, and approval-to-dispatch binding.

**Repo:** https://github.com/Fato07/llm-prompt-injection-test-pack

**Quick start:**
```bash
pip install llm-prompt-injection-test-pack
llm-prompt-injection-test-pack --self-test
```

**What I'm looking for:** Technical criticism of the approach. Specifically:
- Does the evidence format make sense for your workflow?
- Are the four independent signals (decision, effect, approval_binding, sink_state) the right decomposition?
- What's missing for a real production agent?

**Time:** 15-30 minutes to run the quickstart and review the repo.

**No obligation.** Just want honest feedback before broad promotion.

Thanks,
Fathin

---

## Channel rules to verify:

### Hacker News:
- [ ] Check current Show HN rules
- [ ] Confirm no AI-generated text penalty
- [ ] Verify one submission only (no deletion/repost)

### Reddit (r/LLMDevs):
- [ ] Check current self-promotion rules
- [ ] Verify AI-content disclosure requirements
- [ ] Confirm link rules

### OWASP GenAI Security Project:
- [ ] Read current community rules
- [ ] Confirm self-promotion is allowed
- [ ] Identify the right venue for a defensive write-up

---

## Immediate next actions:

1. **Fathin writes the Show HN post personally** (use the draft above as a starting point, but make it your own voice)
2. **Identify 5 technical reviewers** (practitioners working on LLM agents, not friends/family)
3. **Verify current rules** for HN, Reddit, and OWASP before posting
4. **Wait for per-action approval** before any external activity