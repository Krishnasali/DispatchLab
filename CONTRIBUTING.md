# Contributing to DispatchLab

1. Follow the setup steps in [the README](README.md). Start a branch for one change.
2. Add a regression test or reproducible example and explain the expected behavior.
3. Run the checks under [Development](README.md#development). Include the relevant results in the pull request.
4. Describe any limitations and attach a screenshot for interface changes.

For solver changes, verify that every stop appears exactly once and no trip exceeds capacity. Compare a small case against the exact solver and report the optimality gap for the benchmark.

## Reporting issues

Include the operating system, Python version, browser version, input size, steps to reproduce and expected output. Remove secrets and personal data from examples and logs.
