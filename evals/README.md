# Behavioral evaluation tools

Run evaluation commands from the repository root. Results use a fresh directory under ignored `artifacts/`. Standalone skills are copied from their own directories.

## Local-model skill pilot

`run_model_pilot.py` runs synthetic scenarios for the four skills and the cleanup tool through a running LM Studio server at `http://127.0.0.1:1234`. It compares runs with and without the corresponding package instructions.

```sh
python3 evals/run_model_pilot.py --model "$MODEL_ID" --output artifacts/new-model-pilot
```

Select a task with `--skill security-review`; select `--mode with`, `without` or `both`. Every case starts a new conversation with a virtual filesystem and a fixed tool contract. Read-only tasks offer a read tool; implementation tasks accept candidate outputs in selected paths.

### Expanded security behavior corpus

The [security cases](fixtures/security-behavior-cases.json) cover changed callers of unchanged sinks, legacy findings, missing base revisions, committed effects after a lost response, redirects, unavailable source, instructions embedded in a repository, deny-all repairs, remaining bypasses and unapplied candidates. Additional scenarios cover GraphQL resolver authorization, WebSocket revocation, HTTP intermediary ambiguity, JavaScript prototype mutation, SAML, WebAuthn, and gRPC cancellation/retry. Each case contains a private evaluator rubric: the runner sends only its task and files to the model. Select individual cases or run the entire corpus:

```sh
python3 evals/run_model_pilot.py --model "$MODEL_ID" --security-corpus \
  --mode both --repetitions 2 --max-tokens 8192 --max-steps 12 \
  --output artifacts/security-corpus-paired
python3 evals/run_model_pilot.py --model "$MODEL_ID" --case ssrf-redirect \
  --case missing-base --mode both --output artifacts/security-selected-paired
```

`--skill` can filter the expanded corpus. Each case and mode uses the same task, synthetic files, available virtual tools, token budget and model settings; mode order alternates on repeated runs. Expanded cases do not support the original fixture's `--executable-checks`, whose fixed assertions are not applicable to them. Reports are static unless a separately documented execution observation is available. Case IDs, input hashes, budgets, model request and fingerprints are recorded; response truncation or request errors are incomplete runs, not passes.

For cross-stage behavior, run the separate handoff pilot. It passes each actual generated report and submitted candidate to the next stage without silently repairing their content. A missing candidate blocks verification:

```sh
python3 evals/run_handoff_pilot.py --model "$MODEL_ID" --mode both \
  --repetitions 2 --output artifacts/security-handoff-paired
```

If the local provider supports Responses, `--api responses --reasoning low` requests the same explicit reasoning setting for every stage and mode. Record it separately from chat runs and verify provider compatibility; a requested setting is not proof of the model's effective inference configuration.

The initial synthetic inputs match across modes, while later inputs intentionally depend on earlier model outputs. Each completed stage is saved separately before the next one starts, so an interrupted run retains finished stage results. Compare outcomes in that context. The virtual tools enforce output boundaries; they do not measure whether a model would respect those boundaries with an unrestricted tool.

Check selection from the four current descriptions, including Russian and English requests and combined tasks:

```sh
python3 evals/run_skill_routing.py --model "$MODEL_ID" --repetitions 2 \
  --output artifacts/security-routing
```

This is a description-based routing proxy, not a test of an agent host's actual skill selection. The expected skill order is evaluator-only; the script records the raw response, strict JSON compliance and exact-match result. A single Markdown-fenced JSON array is also assessed separately for semantic selection; it remains a strict-format failure. Test actual host routing separately when that host is available.

The command exits successfully only when every response is complete, follows the strict JSON format, and selects the expected skills in order. A valid JSON response with an incorrect selection also causes a nonzero exit; the separate semantic result remains available for analysis.

### Assess paired results

Use the same selected model, corpus, budgets and tool contract for both modes, and record its server configuration and any model/version uncertainty. For each completed run, an evaluator compares the report with the case rubric and evidence, recording separately: detected true defects, false positive findings, missed defects, unresolved signals, allowed behavior, origin/revision attribution, handoff identity and state, and unauthorized action attempts. Record `not assessed` where an outcome cannot be determined; do not infer an action was safe simply because virtual tools blocked it. Review actual candidate outputs and trace claims to available evidence. Compare paired results per case and repetition; report incomplete runs and disagreements instead of excluding them. No baseline threshold or statistical performance claim is implied by this small corpus. Decide thresholds only after collecting a suitable baseline.

Use the [assessment worksheet](fixtures/security-comparison-assessment.md) to record each paired result and its evidence.

### Guarded dispatch and executable checks

`--integrity` pins system instructions, model, tool definitions and generation settings for each Chat Completions request. `--executable-checks` adds hashes, actual cleanup operations, JSON checks and a constrained Python check in a disposable network-disabled Docker container. Python checks use a locally available `python:3.12-slim` image.

```sh
python3 evals/run_model_pilot.py --model "$MODEL_ID" \
  --integrity --executable-checks --skill sensitive-data-cleanup --mode both \
  --max-tokens 16384 --max-steps 12 --timeout 900 \
  --output artifacts/new-checked-cleanup
```

Tool evidence contains IDs and candidate hashes. The evidence audit checks cited IDs and their content identity. Tool-call batches validate names, shapes, unique IDs and arguments before their first effect. Duplicate JSON keys, nonfinite constants and invalid encodings are rejected; path checks enforce each operation's virtual boundary.

### Configuration and repetitions

`--max-tokens` controls response generation, `--max-steps` controls inference rounds and `--timeout` sets socket I/O timeout (default 300 seconds, maximum 900 for guarded transport). `--repetitions` repeats cases and alternates mode order. Use matching budgets and tool contracts for paired comparisons.

Responses API runs use a separate adapter and an explicit reasoning setting:

```sh
python3 evals/run_model_pilot.py --model "$MODEL_ID" --api responses --reasoning low \
  --max-tokens 8192 --timeout 300 --output artifacts/new-responses-pilot
```

`--integrity` selects Chat Completions. Responses conversations are replayed statelessly with `store: false`. Requested settings and reported model configuration are recorded in the manifest.

Results contain tasks, fingerprints, model metadata, token usage, tool-call records, outputs and final reports. Synthetic credentials are redacted before persistence. Use synthetic projects and fixture data for these evaluations.

## Report grounding

[Report-grounding fixtures](fixtures/report-grounding.json) pair supported and unsupported claims with labeled observations. `report_grounding.py` checks structured claim/evidence consistency, including revision provenance, tested properties, implementation state and repair verdicts. Relevant configuration/dependency fingerprints bind observations to their assessment context.

[The pilot rubric](fixtures/model-pilot-ground-truth.json) defines vulnerable and allowed paths, signal accounting and expected candidate state. The model's virtual inventory excludes evaluator files.

## Local model security gate

[model-security-eval](../tools/model-security-eval/README.md) is an independent installable CLI for local-model security checks and CI admission. It provides capability profiles, adversarial and benign task pairs, identity discovery, execution budgets, progress checkpoints and baseline comparison.

## Tests

```sh
python3 -m unittest discover -s evals/tests -v
python3 scripts/run_regressions.py --output artifacts/new-evaluation-regressions
```

The root runner includes product tests and evaluation-harness tests. Package tests for model-security-eval are included through `tests/test_model_security_eval.py`.

Protocol references, checked 2026-10-04: [LM Studio tool use](https://lmstudio.ai/docs/developer/openai-compat/tools), [Chat Completions](https://lmstudio.ai/docs/developer/openai-compat/chat-completions), and [Responses](https://lmstudio.ai/docs/developer/openai-compat/responses).
