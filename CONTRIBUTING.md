# Contributing to regulated-llm-guard

## 🚫 Anti-gaming Rule: No Test Set Gaming

### Problem

Modifying test examples to pass tests instead of fixing the actual detection logic
leads to false confidence. A model that passes on modified tests will fail on real attacks.

### Rule: New Example Before Pattern Fix

Any fix to regex patterns, filters, or detection logic **must be accompanied by a new
hold-out example**. You cannot modify existing examples to pass the test.

#### Required Workflow

1. **Add a new adversarial example** to `python/tests/adversarial/dev_set.py` (or a
   dedicated hold-out set) that currently **fails** detection
2. **Run the test** to confirm it fails
3. **Fix the detection logic** (regex, filter, cascade thresholds, etc.)
4. **Verify** the new example now passes
5. **Run the full test suite** to ensure no regressions

#### What is NOT Allowed

- Modifying existing examples in `dev_set.py` or `hold_out_*` to pass tests
- Removing failing examples from test sets
- Lowering thresholds only to make existing tests pass
- Any change that reduces the difficulty of the test set

### Hold-out Test Sets

The project maintains three independent test sets:

| Set | Location | Purpose |
|-----|----------|---------|
| **Calibration** | `calibration_set.py` | Threshold tuning (300+ normal prompts) |
| **Dev** | `dev_set.py` | Iteration, pattern fixes (200+ normal + 100+ injection) |
| **Hold-out EN** | `hold_out_normal_en.py`, `hold_out_injections.py` | Final evaluation (254 normal + 181 injection) |
| **Hold-out RU** | `hold_out_injections_ru.py` | Final evaluation RU (196 injection) |

**Hold-out sets are frozen.** Never modify them after creation. Use them only for
final evaluation of the system.

### CI Gates

The CI pipeline enforces the following gates on hold-out sets:

| Gate | Threshold | Test File |
|------|-----------|-----------|
| Hold-out Recall (EN) | >= 35% CI lower bound | `test_hold_out_recall.py` |
| Hold-out Recall (RU) | >= 35% CI lower bound | `test_hold_out_recall.py` |
| Hold-out Recall (Combined) | >= 35% CI lower bound | `test_hold_out_recall.py` |
| Hold-out FPR (EN) | <= 5% CI upper bound | `test_hold_out_fpr.py` |
| Hold-out FPR (RU) | <= 5% CI upper bound | `test_hold_out_fpr.py` |
| Hold-out FPR (Combined) | <= 5% CI upper bound | `test_hold_out_fpr.py` |

Gates use **Wilson score confidence intervals** to account for statistical uncertainty.
A CI gate is more conservative than a point estimate — it ensures the lower bound
(recall) or upper bound (FPR) meets the threshold.

### PR Checklist for Pattern Fixes

When submitting a PR that modifies detection patterns (regex, filters, thresholds),
you **must** include:

- [ ] **New hold-out example** — a prompt that was previously undetected
- [ ] **Before/after metrics** — recall and FPR on hold-out set before and after the fix
- [ ] **Explanation** — why this pattern fix is not a test set game

Example PR description template:

```markdown
## Pattern Fix: <short description>

### Problem
<Describe the attack pattern that was not detected>

### New Hold-out Example
Added to `dev_set.py`:
- <quote the new example>
- Category: <direct / encoding / leetspeak / indirect / multi_turn / role_play / delimiter>

### Before / After Metrics
| Metric | Before | After |
|--------|--------|-------|
| Recall (hold-out) | XX% | XX% |
| FPR (hold-out) | XX% | XX% |

### Why This Is Not Test Set Gaming
<Explain why the fix addresses a real attack vector, not just a test artifact>
```

## Development Setup

```bash
# Install dependencies
pip install -e "python[dev]"

# Run tests
pytest python/tests/ -v

# Run with coverage
pytest python/tests/ --cov=server --cov-report=term-missing
```

## Code Style

- Line length: 100 characters
- Linter: ruff (`ruff check .`)
- Type hints: required for all public APIs

## Commit Messages

Follow [Conventional Commits](https://www.conventionalcommits.org/):

```
feat: add L3 LLM filter with GigaChat integration
fix: resolve ruff linting errors in hold_out_metrics
chore: update dependencies
```

## Testing Requirements

- All new features must include tests
- Tests must pass on CI (Ubuntu, Python 3.11)
- Coverage must not decrease (monitored by Codecov)
