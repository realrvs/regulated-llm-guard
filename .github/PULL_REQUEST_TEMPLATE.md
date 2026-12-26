---
name: Pull Request
about: Submit a pull request
title: ''
labels: ''
assignees: ''
---

## Description

<What does this PR do?>

## Type of Change

- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update
- [ ] Test improvement
- [ ] Pattern fix (see Anti-gaming Rule)

## Anti-gaming Rule Checklist

**If this PR modifies detection patterns (regex, filters, thresholds), check all:**

- [ ] **New hold-out example added** — a prompt that was previously undetected
- [ ] **No existing examples modified** to pass tests
- [ ] **Before/after metrics** included below
- [ ] **Explanation** of why this is not test set gaming

## Before / After Metrics

| Metric | Before | After |
|--------|--------|-------|
| Recall (hold-out) | | |
| FPR (hold-out) | | |
| Coverage | | |

## New Hold-out Example

<Quote the new adversarial example that was added>

Category: <direct / encoding / leetspeak / indirect / multi_turn / role_play / delimiter>

## Tests

- [ ] `pytest tests/ -v` passes
- [ ] `pytest tests/test_hold_out_recall.py -v` passes
- [ ] `pytest tests/test_hold_out_fpr.py -v` passes
- [ ] `ruff check .` passes

## Breaking Changes

<If any, describe what breaks and how to migrate>

## Notes

<Anything else the reviewers should know>
