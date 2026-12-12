"""Synthetic handoff records; structural checks do not establish evidence quality."""
import copy
import json
import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('handoff',Path(__file__).resolve().parents[1]/'scripts/validate_handoff.py')
handoff=importlib.util.module_from_spec(spec);spec.loader.exec_module(handoff)


def record():
    return dict(schema_version=1,assessment_id='verification-1',stage='verification',created_at='2026-09-30T00:00:00Z',producer={'skill':'synthetic','fingerprint':'synthetic-fingerprint'},target={'revision':'snapshot-B','dirty':False},scope={},input_refs=[],coverage={},errors=[],limitations=['synthetic'],findings=[dict(finding_id='F-1',origin_assessment_id='triage-1',aliases=[{'finding_id':'F-2','origin_assessment_id':'triage-1'}],source_refs=[],title='Synthetic defect',root_cause='missing guard',affected_paths=['read'],assessment_status='confirmed',severity={'value':'high','rationale':'synthetic'},confidence={'value':'high','rationale':'execution'},implementation_state='candidate',verification_status='fixed',evidence=[{'observation':'unauthorized read denied'}],acceptance_cases=[{'allowed':'owner read'}],history=[])])


class HandoffTests(unittest.TestCase):
    def test_synthetic_stages_preserve_identity_history_and_independent_states(self):
        review=record()
        review.update(assessment_id='review-1',stage='review',target={'revision':'A','dirty':False})
        finding=review['findings'][0]
        finding.update(origin_assessment_id='review-1', implementation_state='not_started',
                       verification_status='not_checked', evidence=[{'revision':'A','observation':'unauthorized read'}],
                       acceptance_cases=[{'case':'unauthorized denied'}, {'case':'owner allowed'}], history=[])
        triage=copy.deepcopy(review)
        triage.update(assessment_id='triage-1',stage='triage',input_refs=['review-1'])
        triage['findings'][0]['aliases']=[{'origin_assessment_id':'scanner-1','finding_id':'S2'}]
        triage['raw_results']=[{'run':0,'result':0,'disposition':'confirmed'},
            {'run':0,'result':1,'disposition':'confirmed','duplicate_of':{'origin_assessment_id':'review-1','finding_id':'F-1'}},
            {'run':0,'result':2,'disposition':'hypothesis'}]
        triage['raw_counts']={'confirmed':2,'hypothesis':1,'disproved':0,'out_of_scope':0,'unprocessed':0}
        development=copy.deepcopy(triage)
        development.update(assessment_id='dev-1',stage='development',target={'revision':'candidate-B','dirty':True},input_refs=['triage-1'])
        development['findings'][0]['implementation_state']='candidate'
        development['findings'][0]['history'].append({'stage':'development','revision':'candidate-B'})
        verification=copy.deepcopy(development)
        verification.update(assessment_id='verify-1',stage='verification',input_refs=['dev-1'])
        verification['findings'][0]['verification_status']='partially_fixed'
        verification['findings'][0]['evidence'].append({'revision':'candidate-B','observation':'export bypass remains'})
        for stage in (review,triage,development,verification):
            self.assertEqual(handoff.validate(stage),[])
            self.assertEqual((stage['findings'][0]['origin_assessment_id'],stage['findings'][0]['finding_id']),('review-1','F-1'))
            self.assertEqual(stage['findings'][0]['assessment_status'],'confirmed')
            self.assertEqual(stage['findings'][0]['evidence'][0]['revision'],'A')
        self.assertEqual(verification['findings'][0]['implementation_state'],'candidate')
        self.assertEqual(verification['findings'][0]['verification_status'],'partially_fixed')
        self.assertEqual(len(verification['raw_results']),3)
        self.assertEqual(verification['findings'][0]['aliases'][0]['finding_id'],'S2')

    def test_preserves_independent_statuses(self):
        data=record();before=copy.deepcopy(data)
        self.assertEqual(handoff.validate(data),[]);self.assertEqual(data,before)
        self.assertEqual(data['findings'][0]['assessment_status'],'confirmed')
        self.assertEqual(data['findings'][0]['implementation_state'],'candidate')

    def test_alias_collisions_and_missing_evidence(self):
        data=record();data['findings'][0]['aliases'][0]['finding_id']='F-1'
        self.assertIn('alias_identity_collision',handoff.validate(data))
        data=record();data['findings'][0]['evidence']=[]
        self.assertIn('verification_missing_evidence',handoff.validate(data))

    def test_missing_provenance_and_malformed_fields(self):
        data=record();data['target']={};data['producer']={};data['created_at']='unknown'
        self.assertIn('missing_target_provenance',handoff.validate(data))
        self.assertIn('missing_producer_provenance',handoff.validate(data))
        self.assertIn('invalid_timestamp',handoff.validate(data))
        data=record();data['findings'][0]['aliases']=None;data['findings'][0]['assessment_status']=[]
        self.assertIn('invalid_aliases',handoff.validate(data))
        self.assertIn('invalid_assessment',handoff.validate(data))

    def test_boolean_counts_and_duplicate_json_keys_rejected(self):
        data=record();data['raw_counts']={state:False for state in ('confirmed','hypothesis','disproved','out_of_scope','unprocessed')}
        self.assertIn('raw_count_mismatch',handoff.validate(data))
        data['raw_counts']={state:0 for state in data['raw_counts']}
        self.assertEqual(handoff.validate(data),[])
        with self.assertRaises(ValueError):
            json.loads('{"schema_version":2,"schema_version":1}',object_pairs_hook=handoff.strict_pairs)

    def test_raw_accounting(self):
        data=record();data['raw_results']=[{'run':0,'result':0,'disposition':'hypothesis','duplicate_of':{'origin_assessment_id':'unknown','finding_id':'F-1'}}]
        data['raw_counts']={}
        self.assertIn('dangling_duplicate',handoff.validate(data));self.assertIn('raw_count_mismatch',handoff.validate(data))
        data['schema_version']=2
        self.assertIn('unsupported_version',handoff.validate(data))


if __name__=='__main__':unittest.main()
