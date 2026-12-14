# 0001. Record architecture decisions

- Status: Accepted
- Date: 2026-12-14

## Context

This repository is a take-home exercise reviewed by people who were not present while it was built. The exercise explicitly leaves the risk metric, the optimality criterion and the model open ("puedes definir libremente"). The value of the submission lies as much in **why** each choice was made as in the code. Some decisions also changed during development after testing on the real dataset, and that reasoning is lost if only the final code is visible.

## Decision

Record every significant decision as an ADR in `docs/adr/`. When a decision changes, write a new ADR that supersedes the old one instead of editing it. Add a chronological narrative in `docs/process.md`, and put the numbers behind the decisions in a script (`scripts/analyze_returns.py`) so anyone can reproduce them.

## Consequences

- A reviewer can follow the reasoning without reading the code first.
- Superseded ADRs (e.g. 0006) are kept on purpose: they show a mistake that was found and fixed.
- Contributors (human or AI agents, see `AGENTS.md`) must add or supersede an ADR when they change the model, the API contract or the deployment.
