import json
import pandas as pd

ASSESSMENTS = ['IA1', 'IA2', 'IA3', 'MODEL']
REQUIRED = ['student_id', 'student_name', 'subject_code', 'subject_name', 'course_type', 'assessment', 'max_marks', 'marks_obtained', 'exam_status']

def load_data(source):
    df = pd.read_csv(source, dtype={'student_id': str, 'subject_code': str})
    missing = set(REQUIRED) - set(df.columns)
    if missing:
        raise ValueError('Missing columns: ' + ', '.join(sorted(missing)))
    if df[REQUIRED[:6] + ['exam_status']].isna().any().any():
        raise ValueError('Identifiers, names, course types, assessments and status cannot be blank.')
    if df.duplicated(['student_id', 'subject_code', 'assessment']).any():
        raise ValueError('Duplicate student / subject / assessment records.')
    if not df.assessment.isin(ASSESSMENTS).all() or not df.exam_status.isin(['Present', 'Absent']).all():
        raise ValueError('Use IA1, IA2, IA3, MODEL and Present / Absent.')
    for key, val in [('student_id', 'student_name'), ('subject_code', 'subject_name'), ('subject_code', 'course_type')]:
        if (df.groupby(key)[val].nunique() > 1).any():
            raise ValueError(f'Inconsistent {val} for {key}.')
    for col in ['max_marks', 'marks_obtained']:
        df[col] = pd.to_numeric(df[col], errors='raise')
    expected = df.assessment.map({'IA1': 50, 'IA2': 50, 'IA3': 50, 'MODEL': 100})
    if not df.max_marks.eq(expected).all():
        raise ValueError('Expected IA maximum 50 and MODEL maximum 100.')
    present = df.exam_status.eq('Present')
    if (present & (df.marks_obtained.isna() | ~df.marks_obtained.between(0, df.max_marks))).any():
        raise ValueError('Present records require marks between zero and the maximum.')
    if (df.exam_status.eq('Absent') & df.marks_obtained.notna()).any():
        raise ValueError('Absent records must have blank marks, not zero.')
    df['score_pct'] = df.marks_obtained / df.max_marks * 100
    return df

def subject_summary(df, threshold):
    rows = []
    for keys, part in df.groupby(['subject_code', 'subject_name', 'assessment'], sort=False):
        scores = part.score_pct.dropna()
        rows.append(dict(zip(['subject_code', 'subject_name', 'assessment'], keys), present=len(scores), absent=int(part.exam_status.eq('Absent').sum()), average_pct=scores.mean(), below_threshold=int(scores.lt(threshold).sum()), at_or_above_threshold_pct=100*scores.ge(threshold).mean() if len(scores) else None))
    return pd.DataFrame(rows)

def student_summary(df, threshold):
    # Use only the same subjects with both endpoint scores for progress.
    pivot = df.pivot(index=['student_id', 'student_name', 'subject_code'], columns='assessment', values='score_pct').reindex(columns=ASSESSMENTS)
    paired = pivot.dropna(subset=['IA1', 'MODEL'])
    progress = (paired.MODEL - paired.IA1).groupby(level=['student_id', 'student_name']).agg(['mean', 'count']).rename(columns={'mean': 'progress_pp', 'count': 'paired_subjects'})
    averages = df.groupby(['student_id', 'student_name', 'assessment']).score_pct.mean().unstack().reindex(columns=ASSESSMENTS)
    model = df[df.assessment.eq('MODEL')].groupby(['student_id', 'student_name']).agg(model_present=('score_pct', 'count'), model_absent=('exam_status', lambda x: int(x.eq('Absent').sum())), model_below_threshold=('score_pct', lambda x: int(x.lt(threshold).sum())))
    result = averages.join(progress).join(model).reset_index()
    result['paired_subjects'] = result.paired_subjects.fillna(0).astype(int)
    return result

def evidence(df, threshold):
    return json.dumps({'definitions': {'threshold_pct': threshold, 'threshold_meaning': 'Demo support threshold, not official university pass rule', 'averages': 'Present scores only; each normalized to percent', 'progress_pp': 'Mean MODEL minus IA1 percentage points over subjects present at both endpoints', 'missing': 'null means absent or unavailable; zero is a real score', 'raw_records': 'Raw marks by student and subject: IA1/IA2/IA3 out of 50, MODEL out of 100', 'limitations': 'Subject totals cannot identify weak topics or causes of decline. Attendance is contextual only.'}, 'coverage': {'students': int(df.student_id.nunique()), 'subjects': int(df.subject_code.nunique()), 'records': len(df), 'absent': int(df.exam_status.eq('Absent').sum())}, 'subjects': json.loads(subject_summary(df, threshold).round(2).to_json(orient='records')), 'students': json.loads(student_summary(df, threshold).round(2).to_json(orient='records')), 'raw_records': json.loads(df.pivot(index=['student_id', 'subject_code'], columns='assessment', values='marks_obtained').reindex(columns=ASSESSMENTS).reset_index().to_json(orient='records'))}, ensure_ascii=False, allow_nan=False)
