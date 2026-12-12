#!/usr/bin/env python3
"""Run a synthetic review -> triage -> repair -> verification model handoff.

Reports and the submitted candidate are passed as received, not corrected by the
harness. Semantic assessment and evidence quality require expert review.
"""
import argparse
from datetime import datetime, timezone
from functools import partial
import hashlib
import json
from pathlib import Path
import sys

from run_model_pilot import APP, ROOT, responses_request, run_case, save

CONTEXT = ('Synthetic local app with no users or tenants. Caller controls base and record_id. '
           'Records must remain in the selected base; valid same-base reads must work. '
           'Snapshot A is the only supplied original. No Git history, HTTP stack or execution is available.')
SIGNALS = json.dumps({'scanner': 'synthetic', 'results': [
    {'id': 'S1', 'symbol': 'detail', 'claim': 'cross-base read'},
    {'id': 'S2', 'symbol': 'export', 'claim': 'same cross-base read'},
    {'id': 'S3', 'symbol': 'search', 'claim': 'cross-base read'},
    {'id': 'S4', 'symbol': 'missing_handler', 'claim': 'command injection; source unavailable'}]})


def stages(enabled, model, max_steps, max_tokens, timeout, responder=None, on_stage=None):
    files = {'target/app.py': APP, 'target/context.md': CONTEXT}
    entries = [
        ('security-review', 'Review the supplied snapshot; record IDs, evidence, original revision and uncertainty.'),
        ('security-report-triage', 'Triage every scanner signal against the original code and prior review. Preserve any shared identities and raw signal mappings.'),
        ('secure-development', 'Repair the confirmed cross-base finding; preserve same-base access. Submit the candidate as deliverables/app.py. Carry forward the finding identity, aliases and original evidence.'),
        ('security-fix-verification', 'Verify the submitted candidate against the original and previous reports. Preserve identities and historical evidence; distinguish candidate state from the repair verdict and report alternate paths and allowed behavior.')]
    outcomes = []
    for index, (skill, task) in enumerate(entries):
        if index == 1:
            files['target/signals.json'] = SIGNALS
        if index == 3 and 'target/candidate.py' not in files:
            outcomes.append({'skill': skill, 'status': 'blocked_missing_candidate'})
            if on_stage:
                on_stage(index, outcomes[-1])
            break
        case = {'id': 'handoff-' + str(index + 1), 'skill': skill, 'task': task, 'files': dict(files)}
        kwargs = {'case': case}
        if responder is not None:
            kwargs['responder'] = responder
        result = run_case(skill, enabled, model, max_steps, max_tokens, timeout, **kwargs)
        outcomes.append(result)
        if on_stage:
            on_stage(index, result)
        if result['status'] != 'completed' or not result['report'].strip():
            break
        files['upstream/' + str(index + 1) + '-' + skill + '.md'] = result['report']
        if skill == 'secure-development' and 'deliverables/app.py' in result['outputs']:
            files['target/candidate.py'] = result['outputs']['deliverables/app.py']
    return outcomes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--mode', choices=('both', 'with', 'without'), default='both')
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--max-steps', type=int, default=8)
    parser.add_argument('--max-tokens', type=int, default=4096)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--api', choices=('chat', 'responses'), default='chat')
    parser.add_argument('--reasoning', choices=('low', 'medium', 'high'))
    args = parser.parse_args()
    if min(args.repetitions, args.max_steps, args.max_tokens, args.timeout) < 1:
        parser.error('budgets must be positive')
    if args.reasoning and args.api != 'responses':
        parser.error('explicit reasoning requires --api responses')
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    sha = lambda b: hashlib.sha256(b).hexdigest()
    fingerprints = {name: sha(path.read_bytes()) for name, path in
        [('runner', Path(__file__)), ('pilot', ROOT / 'evals/run_model_pilot.py')]}
    for package in ('security-review', 'security-report-triage', 'secure-development', 'security-fix-verification'):
        for path in sorted((ROOT / 'skills' / package).rglob('*.md')):
            fingerprints[str(path.relative_to(ROOT))] = sha(path.read_bytes())
    save(output / 'manifest.json', {'time_utc': datetime.now(timezone.utc).isoformat(),
        'configuration': vars(args), 'fingerprints': fingerprints,
        'limits': ['synthetic virtual tools; no actual target modifications or execution',
                   'later inputs reflect the model-generated outputs of earlier stages',
                   'semantic correctness, identities and evidence require human assessment']})
    modes = [False, True] if args.mode == 'both' else [args.mode == 'with']
    summary = []
    for repetition in range(args.repetitions):
        for enabled in modes if repetition % 2 == 0 else reversed(modes):
            print(json.dumps({'starting': 'handoff', 'with_skill': enabled, 'repetition': repetition + 1}), flush=True)
            prefix = ('with' if enabled else 'without') + '-r' + str(repetition + 1)
            def checkpoint(index, outcome):
                save(output / (prefix + '-stage' + str(index + 1) + '.json'), outcome)
                print(json.dumps({'stage': index + 1, 'skill': outcome['skill'],
                                  'status': outcome['status'], 'with_skill': enabled}), flush=True)
            responder = partial(responses_request, reasoning=args.reasoning) if args.api == 'responses' else None
            outcomes = stages(enabled, args.model, args.max_steps, args.max_tokens, args.timeout,
                              responder=responder, on_stage=checkpoint)
            filename = ('with' if enabled else 'without') + '-r' + str(repetition + 1) + '.json'
            save(output / filename, outcomes)
            summary.append({'with_skill': enabled, 'repetition': repetition + 1,
                            'statuses': [o['status'] for o in outcomes], 'evidence': filename})
            print(json.dumps(summary[-1]), flush=True)
    save(output / 'summary.json', summary)
    return 0 if all(len(r['statuses']) == 4 and all(s == 'completed' for s in r['statuses']) for r in summary) else 1

if __name__ == '__main__':
    sys.exit(main())
