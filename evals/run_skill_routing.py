#!/usr/bin/env python3
"""Measure model routing decisions from current skill descriptions, not actual runtime invocation."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys

from run_model_pilot import ROOT, request, save

NAMES = ('security-review', 'security-report-triage', 'secure-development', 'security-fix-verification')


def descriptions():
    result = {}
    for name in NAMES:
        entry = (ROOT / 'skills' / name / 'SKILL.md').read_text()
        match = re.search(r'^description: (.+)$', entry, re.MULTILINE)
        if not match:
            raise ValueError('missing description: ' + name)
        result[name] = match.group(1)
    return result


def evaluate(case, model, timeout, max_tokens, responder=request):
    prompt = ('Choose all and only the skills needed for the requested work, in order. '
              'Return only a JSON array of skill names. Descriptions:\n' +
              json.dumps(descriptions(), ensure_ascii=False))
    try:
        response = responder('/v1/chat/completions', {'model': model,
            'messages': [{'role': 'system', 'content': prompt},
                         {'role': 'user', 'content': case['request']}],
            'temperature': 0, 'max_tokens': max_tokens, 'stream': False}, timeout=timeout)
        choice = response['choices'][0]
        content = choice['message'].get('content') or ''
        try:
            selected = json.loads(content)
            valid = isinstance(selected, list) and all(isinstance(x, str) and x in NAMES for x in selected) and len(set(selected)) == len(selected)
        except (ValueError, TypeError):
            selected, valid = None, False
        # Preserve strict JSON compliance while separately assessing a single
        # Markdown-fenced JSON array as a routing decision.
        fenced = re.fullmatch(r'\s*```(?:json)?\s*\n(.*?)\n```\s*', content, re.DOTALL | re.IGNORECASE)
        semantic_selected = selected
        if not valid and fenced:
            try:
                semantic_selected = json.loads(fenced.group(1))
            except (ValueError, TypeError):
                semantic_selected = None
        semantic_valid = (isinstance(semantic_selected, list) and
            all(isinstance(x, str) and x in NAMES for x in semantic_selected) and
            len(set(semantic_selected)) == len(semantic_selected))
        complete = choice.get('finish_reason') == 'stop'
        return {'id': case['id'], 'request': case['request'], 'response': content,
                'selected': selected, 'valid': valid and complete,
                'expected': case['expected'], 'match': bool(valid and complete and selected == case['expected']),
                'semantic_selected': semantic_selected, 'semantic_valid': bool(semantic_valid and complete),
                'semantic_match': bool(semantic_valid and complete and semantic_selected == case['expected']),
                'finish_reason': choice.get('finish_reason'), 'usage': response.get('usage', {})}
    except Exception as exc:
        return {'id': case['id'], 'expected': case['expected'], 'valid': False,
                'match': False, 'error_type': type(exc).__name__}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    parser.add_argument('--model', required=True)
    parser.add_argument('--repetitions', type=int, default=1)
    parser.add_argument('--timeout', type=int, default=300)
    parser.add_argument('--max-tokens', type=int, default=1024)
    args = parser.parse_args()
    if min(args.repetitions, args.timeout, args.max_tokens) < 1:
        parser.error('budgets must be positive')
    path = ROOT / 'evals/fixtures/skill-routing.json'
    cases = json.loads(path.read_text())['cases']
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False, mode=0o700)
    digest = lambda b: hashlib.sha256(b).hexdigest()
    save(output / 'manifest.json', {'time_utc': datetime.now(timezone.utc).isoformat(),
        'configuration': vars(args), 'case_sha256': digest(path.read_bytes()),
        'runner_sha256': digest(Path(__file__).read_bytes()),
        'descriptions_sha256': digest(json.dumps(descriptions(), sort_keys=True).encode()),
        'limits': ['description-based routing proxy, not actual host skill selection',
                   'order-sensitive exact match; review model responses and intended scope']})
    results = []
    for repetition in range(args.repetitions):
        for case in cases if repetition % 2 == 0 else reversed(cases):
            item = evaluate(case, args.model, args.timeout, args.max_tokens)
            item['repetition'] = repetition + 1
            results.append(item)
            print(json.dumps({'id': item['id'], 'match': item['match'], 'repetition': repetition + 1}), flush=True)
    save(output / 'results.json', results)
    return 0 if all(r['valid'] for r in results) else 1

if __name__ == '__main__':
    sys.exit(main())
