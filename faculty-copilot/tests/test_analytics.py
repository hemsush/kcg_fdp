import io
import json
import unittest
from pathlib import Path
from analytics import load_data, student_summary, subject_summary, evidence
from llm import answer
from unittest.mock import patch, MagicMock

ROOT = Path(__file__).resolve().parents[1]
class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.df = load_data(ROOT / 'data/Assessment_Records.csv')
    def test_dataset_and_absence(self):
        self.assertEqual(len(self.df), 1600)
        self.assertEqual(self.df.student_id.nunique(), 50)
        self.assertEqual(self.df.exam_status.eq('Absent').sum(), 13)
        self.assertEqual(self.df.marks_obtained.eq(0).sum(), 1)
        self.assertTrue(self.df.loc[self.df.exam_status.eq('Absent'), 'score_pct'].isna().all())
        json.loads(evidence(self.df, 50))
    def test_normalization_and_matched_progress(self):
        sub = self.df[self.df.student_id.eq('DEMO-CSE-034')]
        result = student_summary(sub, 50).iloc[0]
        self.assertEqual(result.paired_subjects, 5)
        self.assertEqual(result.model_absent, 3)
        paired = sub.pivot(index='subject_code', columns='assessment', values='score_pct').dropna(subset=['IA1','MODEL'])
        self.assertAlmostEqual(result.progress_pp, (paired.MODEL-paired.IA1).mean())
        row=self.df.iloc[0]
        self.assertEqual(row.score_pct, row.marks_obtained*2)
    def test_threshold_and_missing(self):
        sub=self.df.head(1).copy()
        sub['score_pct']=50
        self.assertEqual(subject_summary(sub,50).iloc[0].below_threshold,0)
        sub['score_pct']=float('nan')
        sub['exam_status']='Absent'
        self.assertEqual(subject_summary(sub,50).iloc[0].present,0)
        self.assertTrue(subject_summary(sub,50).average_pct.isna().all())
    def test_validation(self):
        for mode in ['duplicate','out_of_range','absent_zero','missing_score','invalid_max']:
            frame=self.df.drop(columns='score_pct').copy()
            if mode=='duplicate': frame=frame.iloc[[0,0]]
            if mode=='out_of_range': frame.loc[0,'marks_obtained']=51
            if mode=='absent_zero': frame.loc[frame.exam_status.eq('Absent'),'marks_obtained']=0
            if mode=='missing_score': frame.loc[0,'marks_obtained']=float('nan')
            if mode=='invalid_max': frame.loc[0,'max_marks']=0
            with self.subTest(mode=mode), self.assertRaises(ValueError): load_data(io.StringIO(frame.to_csv(index=False)))
    @patch('urllib.request.urlopen')
    def test_llm_payload_and_response(self, mocked):
        mocked.return_value.__enter__.return_value=io.StringIO(json.dumps({'output':[{'content':[{'type':'output_text','text':'Evidence-based answer'}]}]}))
        self.assertEqual(answer('Who improved?', '{}', 'fake-key', 'example-model'), 'Evidence-based answer')
        request=mocked.call_args.args[0]
        body=json.loads(request.data)
        self.assertFalse(body['store'])
        self.assertEqual(body['model'],'example-model')

if __name__=='__main__': unittest.main()
