---
title: "Security report triage"
description: "The `security-report-triage` skill interprets an existing scanner report: account for signals, check applicability, and prepare an action queue. It works independently, includin..."
sidebar:
  order: 50
---
The `security-report-triage` skill interprets an existing scanner report: account for signals, check applicability, and prepare an action queue. It works independently, including without source code; unsupported assumptions then remain hypotheses.

[View skill source](https://github.com/defrixx/defrixx.github.io/tree/main/skills/security-report-triage) | [Installation instructions](/en/ai-automation/security-skills/overview/)

## Inputs

Provide the report, its origin and scanner version if known, the claimed scan revision, the actual project revision, and local changes. Define the assessment scope and available evidence. Missing source is not fetched automatically.

## Workflow

The assistant accounts for every raw result, examines execution paths and guards, and seeks counterevidence. Confirmed findings, hypotheses, disproved signals, excluded results, and unprocessed results are recorded separately. Duplicates are grouped only when a common root cause and repair boundary are established; mappings to the original signals are retained.

Priority follows supported impact and exposure. Scanner severity, confidence, and the resulting priority remain separate.

For relevant scanner signals, the [protocol and runtime triage guide](https://github.com/defrixx/defrixx.github.io/blob/main/skills/security-report-triage/references/protocol-runtime-triage.md) guides applicability checks for GraphQL, WebSocket, HTTP intermediaries, JavaScript prototype mutation, SAML/WebAuthn, and gRPC. It uses available code and deployment evidence to trace the reported signal.

For AI-related signals, assess instruction integrity, model proposals, and effects actually performed by a tool or data sink separately. When prompt-integrity results are available, include them in the request-integrity assessment. Use authorization-gate and destination evidence to assess the performed action.

## Local SARIF processing

The bundled normalizer supports a bounded subset of SARIF 2.1.0. It requires Python 3.9+ and POSIX filesystem operations. From the copied skill directory:

```sh
python3 scripts/normalize_sarif.py --input /path/to/report.sarif --output /path/to/new-run --target-root /path/to/target
```

Choose a fresh output directory with an existing trusted parent. Supply `--target-root` when source is available to keep output outside the assessed tree. The script creates `normalized.json` and `normalization-summary.json`, preserving the original report. A `RUNNING` marker means processing is incomplete.

Exit code `0` means extraction completed within the supported subset, `2` means partial output, unknown scanner invocation completeness, or unsupported fields, and `1` means a fatal error. These codes describe SARIF processing; the assistant records vulnerability and repair assessments in its findings.

The normalizer never opens report-supplied paths or links. Arbitrary strings, messages, and snippets are omitted; identifiers become opaque labels. Source and the original report require separate inspection within the agreed scope. Size and format limits are documented in the [SARIF intake contract](https://github.com/defrixx/defrixx.github.io/blob/main/skills/security-report-triage/references/sarif-subset.md).

Opaque labels are per-input identifiers, not stable cross-run identities or content hashes. Preserve run/result ordinals for comparison with the original report; do not group findings across reports by these labels alone. Missing result arrays and unknown invocation completion do not establish a successful scan with zero findings.

## From advisory to vulnerable functionality

For dependency and image signals, trace the evidence chain independently: advisory identity, affected/fixed versions and conditions, resolved dependency identity/version/source, build/package inclusion, exact delivered artifact and inventory provenance, then the runtime or build-time path to vulnerable functionality. Include platform/features, transitive parents, vendored or bundled components, image stage and architecture where relevant. A lockfile does not establish shipped content, and a digest does not establish authorship or inventory completeness.

Mark each link observed, contradicted, or unknown, with evidence and a next decisive check. Proven absence from a runtime artifact does not settle build-time exposure; missing reachability evidence does not disprove applicability. Keep scanner severity, exploitability, confidence, and priority separate. Triage alone does not authorize builds, downloads, scanner runs, or remote artifact retrieval.

> Use security-report-triage on this dependency advisory and supplied image inventory. Trace resolution, build inclusion, delivered digest, and vulnerable functionality; retain unknown links as investigation actions and preserve raw-result mappings when grouping findings.

## Example request

> Use security-report-triage on this SARIF report and the current project revision. Account for every raw signal, separate confirmed findings from hypotheses and disproved results, and justify duplicate grouping and priorities. Do not change code.

## Expected result

The [report](https://github.com/defrixx/defrixx.github.io/blob/main/skills/security-report-triage/assets/triage-report.md) includes an action queue, raw-signal and unique-finding counts, evidence, errors, and coverage gaps. The normalizer prepares a signal inventory for the assistant's vulnerability validation. Ordinary prose reports can use manual signal mapping with an explicit coverage statement.

Triage alone does not include scanner execution, running report-suggested commands, changing code, or creating external tickets. Continue through implementation and verification using the [combined workflow](/en/ai-automation/security-skills/workflow/overview/).

Before delivery, record content identity using hashes, and report authorship and defect history using available provenance evidence. Keep absent history unknown and retain unresolved signals in the action queue. A proposed repair, an observed applied change, and a verified fix remain separate states.

## Related material

- [Security review](/en/ai-automation/security-skills/security-review/overview/)
- [Fix verification](/en/ai-automation/security-skills/security-fix-verification/overview/)
- [Vulnerability management](/en/review/vulnerability-management/playbook/)

## Choose another task

Each skill handles an independent task. Choose the one you need:

- [Secure development](/en/ai-automation/security-skills/secure-development/overview/)
- [Security review](/en/ai-automation/security-skills/security-review/overview/)
- [Fix verification](/en/ai-automation/security-skills/security-fix-verification/overview/)
- [Sensitive data cleanup](/en/ai-automation/security-skills/sensitive-data-cleanup/overview/)
