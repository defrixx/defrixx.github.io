"""Check benchmark plumbing; semantic model behavior requires a real model and review."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_handoff_pilot as handoff
import run_skill_routing as routing


class SecurityPilotTests(unittest.TestCase):
    def test_handoff_passes_unmodified_reports_and_candidate(self):
        seen = []
        checkpoints = []
        def fake_run(skill, enabled, model, steps, tokens, timeout, **kwargs):
            case = kwargs['case']
            seen.append(case)
            result = {'skill': skill, 'status': 'completed', 'report': 'report-' + skill,
                      'outputs': {}}
            if skill == 'secure-development':
                result['outputs']['deliverables/app.py'] = 'candidate exact bytes'
            return result
        with patch.object(handoff, 'run_case', fake_run):
            results = handoff.stages(True, 'synthetic', 8, 100, 1,
                                     on_stage=lambda index, result: checkpoints.append((index, result['skill'])))
        self.assertEqual(len(results), 4)
        self.assertEqual([index for index, _ in checkpoints], [0, 1, 2, 3])
        self.assertEqual(seen[1]['files']['upstream/1-security-review.md'], 'report-security-review')
        self.assertEqual(seen[3]['files']['upstream/2-security-report-triage.md'], 'report-security-report-triage')
        self.assertEqual(seen[3]['files']['target/candidate.py'], 'candidate exact bytes')
        self.assertIn('S4', seen[3]['files']['target/signals.json'])

    def test_missing_candidate_blocks_verification(self):
        def fake_run(skill, *args, **kwargs):
            return {'skill': skill, 'status': 'completed', 'report': 'report', 'outputs': {}}
        with patch.object(handoff, 'run_case', fake_run):
            result = handoff.stages(False, 'synthetic', 8, 100, 1)
        self.assertEqual(result[-1]['status'], 'blocked_missing_candidate')

    def test_routing_scores_real_response_and_rejects_invalid(self):
        case = {'id': 'r', 'request': 'recheck after patch', 'expected': ['security-fix-verification']}
        def responder(path, payload, timeout):
            self.assertNotIn('expected', json.dumps(payload))
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': '["security-fix-verification"]'}}]}
        self.assertTrue(routing.evaluate(case, 'synthetic', 1, 100, responder)['match'])
        def invalid(path, payload, timeout):
            return {'choices': [{'finish_reason': 'length', 'message': {'content': '["security-fix-verification"]'}}]}
        self.assertFalse(routing.evaluate(case, 'synthetic', 1, 100, invalid)['match'])

    def test_fenced_json_is_reported_separately_from_strict_format(self):
        case = {'id': 'r', 'request': 'recheck', 'expected': ['security-fix-verification']}
        def responder(path, payload, timeout):
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': '```json\n["security-fix-verification"]\n```'}}]}
        result = routing.evaluate(case, 'synthetic', 1, 100, responder)
        self.assertFalse(result['valid'])
        self.assertFalse(result['match'])
        self.assertTrue(result['semantic_match'])

    def test_routing_cli_exit_requires_every_strict_match(self):
        def run_with(response_for_case):
            with tempfile.TemporaryDirectory() as temp:
                output = Path(temp) / 'routing'
                argv = ['run_skill_routing.py', '--model', 'synthetic', '--output', str(output)]
                def evaluate_with_mock(case, model, timeout, max_tokens):
                    return original_evaluate(case, model, timeout, max_tokens, responder=response_for_case)

                original_evaluate = routing.evaluate
                with patch.object(sys, 'argv', argv), patch.object(routing, 'evaluate', evaluate_with_mock), contextlib.redirect_stdout(io.StringIO()):
                    status = routing.main()
                return status, json.loads((output / 'results.json').read_text())

        cases = json.loads((routing.ROOT / 'evals/fixtures/skill-routing.json').read_text())['cases']
        by_request = {case['request']: case['expected'] for case in cases}

        def responder(path, payload, timeout):
            expected = by_request[payload['messages'][1]['content']]
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(expected)}}]}

        status, results = run_with(responder)
        self.assertEqual(status, 0)
        self.assertTrue(all(result['match'] for result in results))

        def wrong_selection(path, payload, timeout):
            response = responder(path, payload, timeout)
            response['choices'][0]['message']['content'] = '["security-review"]'
            return response

        status, results = run_with(wrong_selection)
        self.assertEqual(status, 1)
        self.assertTrue(all(result['valid'] for result in results))
        self.assertTrue(any(not result['match'] for result in results))

        def fenced_selection(path, payload, timeout):
            response = responder(path, payload, timeout)
            message = response['choices'][0]['message']
            message['content'] = '```json\n' + message['content'] + '\n```'
            return response

        status, results = run_with(fenced_selection)
        self.assertEqual(status, 1)
        self.assertTrue(all(result['semantic_match'] for result in results))
        self.assertTrue(all(not result['valid'] for result in results))

if __name__ == '__main__':
    unittest.main()
