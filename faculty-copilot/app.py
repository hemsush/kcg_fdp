import hashlib
import os
from pathlib import Path
import pandas as pd
import streamlit as st
from analytics import load_data, subject_summary, student_summary, evidence, ASSESSMENTS
from llm import answer

st.set_page_config(page_title='Faculty Assessment Copilot', page_icon='🎓', layout='wide')
st.title('Faculty Assessment Copilot')
st.caption('Explore assessment trends. Find students needing support. Draft your next teaching actions.')
with st.sidebar:
    st.header('Your classroom')
    upload = st.file_uploader('Upload assessment records CSV', type=['csv'])
    threshold = st.slider('Support threshold (%)', 0, 100, 50)
    key = st.text_input('OpenAI API key', value=os.getenv('OPENAI_API_KEY', ''), type='password')
    model = st.text_input('OpenAI model', value=os.getenv('OPENAI_MODEL', 'gpt-4.1-mini'))
    st.caption('Dashboard works without a key. AI requests send the loaded marks and conversation to OpenAI. The sample data is fictional.')
    if st.button('Clear conversation'):
        st.session_state.messages = []
try:
    raw = upload.getvalue() if upload else Path('data/Assessment_Records.csv').read_bytes()
    import io
    df = load_data(io.BytesIO(raw))
except (ValueError, OSError, pd.errors.ParserError) as exc:
    st.error(f'Unable to load dataset: {exc}')
    st.stop()
fingerprint = hashlib.sha256(raw + str(threshold).encode()).hexdigest()
if st.session_state.get('dataset_id') != fingerprint:
    st.session_state.messages = []
    st.session_state.dataset_id = fingerprint
subjects = subject_summary(df, threshold)
students = student_summary(df, threshold)
cols = st.columns(4)
for col, label, value in zip(cols, ['Students', 'Subjects', 'Assessment records', 'Absences'], [df.student_id.nunique(), df.subject_code.nunique(), len(df), df.exam_status.eq('Absent').sum()]):
    col.metric(label, int(value))
st.info('Sample: CSE Semester 4, R2021. IA1–IA3 each /50; model /100. Lab assessments are simulated. Thresholds indicate support needs, not official results.')
overview, student_tab, chat, report = st.tabs(['Class overview', 'Student explorer', 'Ask your data', 'Reports & data'])
with overview:
    assessment = st.selectbox('Assessment', ASSESSMENTS, index=3)
    view = subjects[subjects.assessment.eq(assessment)]
    st.subheader('Subject averages (%)')
    st.bar_chart(view.set_index('subject_code')[['average_pct']])
    st.dataframe(view.round(2), hide_index=True, use_container_width=True)
    st.caption('Averages and threshold rates exclude absences. Below-threshold counts include present scores only.')
    st.subheader('Student progress: IA1 to model')
    st.caption('Percentage-point change using only subjects with marks in both assessments. Compare coverage before ranking.')
    st.dataframe(students.sort_values('progress_pp', ascending=False).round(2), hide_index=True, use_container_width=True)
with student_tab:
    choices = dict(zip(students.student_id, students.student_name))
    sid = st.selectbox('Choose a student', list(choices), format_func=lambda x: f'{x} — {choices[x]}')
    selected = df[df.student_id.eq(sid)]
    pivot = selected.pivot(index='subject_code', columns='assessment', values='score_pct').reindex(columns=ASSESSMENTS)
    st.subheader('Normalized marks (%)')
    st.line_chart(pivot.T)
    st.dataframe(selected[ ['subject_code', 'subject_name', 'assessment', 'marks_obtained', 'max_marks', 'exam_status', 'score_pct'] ].round(2), hide_index=True, use_container_width=True)
    st.caption('Blank marks indicate absence. A numeric zero is retained as zero.')
with chat:
    st.subheader('Ask questions or draft teaching actions')
    st.caption('Try: Who improved most? Who declined sharply? Compare theory and labs. Draft a one-week remedial schedule. Prepare an HoD report.')
    for message in st.session_state.messages:
        with st.chat_message(message['role']):
            st.markdown(message['content'])
    question = st.chat_input('Ask about the loaded assessment records', disabled=not key)
    if not key:
        st.info('Add an OpenAI API key in the sidebar to enable AI chat. A ChatGPT subscription does not supply an API key.')
    if question:
        with st.chat_message('user'):
            st.markdown(question)
        try:
            with st.spinner('Reviewing marks and computed evidence...'):
                response = answer(question, evidence(df, threshold), key, model, st.session_state.messages)
            st.session_state.messages.extend([{'role': 'user', 'content': question}, {'role': 'assistant', 'content': response}])
            with st.chat_message('assistant'):
                st.markdown(response)
        except RuntimeError as exc:
            st.error(str(exc))
    with st.expander('Computed evidence for verification'):
        st.dataframe(students.round(2), hide_index=True)
        st.dataframe(subjects.round(2), hide_index=True)
with report:
    st.subheader('Download your analysis')
    st.download_button('Download subject summary', subjects.to_csv(index=False), 'subject_summary.csv', 'text/csv')
    st.download_button('Download student progress', students.to_csv(index=False), 'student_progress.csv', 'text/csv')
    st.download_button('Download assessment dataset', raw, 'assessment_records.csv', 'text/csv')
    transcript = '\n\n'.join(f"## {m['role'].title()}\n{m['content']}" for m in st.session_state.messages)
    st.download_button('Download AI feedback / report', transcript or 'Ask the assistant to generate a report first.', 'faculty_report.md', 'text/markdown')
    st.subheader('Students below the support threshold in the model exam')
    st.dataframe(students[students.model_below_threshold.gt(0)].sort_values('model_below_threshold', ascending=False).round(2), hide_index=True, use_container_width=True)
