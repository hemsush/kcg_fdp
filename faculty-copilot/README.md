# Faculty Assessment Copilot

A Docker-ready Streamlit demo with 50 fictional students, eight Anna University CSE Semester 4 R2021 courses, three internal assessments (/50) and a model examination (/100). The same assessment scheme is simulated for labs. Not an official university grading calculator.

## Run with Docker Desktop

1. Extract the ZIP and open a terminal in the `faculty-copilot` folder.
2. Run `docker compose up --build -d`.
3. Open http://localhost:8501.
4. Explore the dashboard immediately. For AI chat, enter an OpenAI API key in the sidebar and a model available to your account. Default: `gpt-4.1-mini`.

Alternatively create `.env` in the `faculty-copilot` folder and set `OPENAI_API_KEY` and optionally `OPENAI_MODEL` before starting. Compose reads it automatically. Never share `.env`. ChatGPT Plus does not include API usage; model calls require separate API billing and internet access. Docker image build also requires internet.

Stop: `docker compose down`. Logs: `docker compose logs -f`. The port is bound to localhost. This classroom demo has no authentication and is intended for local use.

## Run locally with Python

From the `faculty-copilot` folder:

1. Install Python 3.12 or another supported Python 3 release.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```powershell
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```

4. Start Streamlit:

   ```powershell
   streamlit run app.py
   ```

5. Open the local URL printed by Streamlit (normally http://localhost:8501).

The dashboard works without an API key. To enable AI chat locally, enter an OpenAI API key and model in the sidebar. You can instead set them as environment variables in PowerShell before starting the app:

```powershell
$env:OPENAI_API_KEY="your-api-key"
$env:OPENAI_MODEL="gpt-4.1-mini"
streamlit run app.py
```

Environment variables apply only to the current terminal session. The app does not automatically load `.env` for a local Python run; use the shell variables or enter the key in the sidebar. Never commit or share your API key.

## Demo in five minutes

1. Class overview: select MODEL and compare subject averages and below-threshold counts.
2. Student explorer: compare DEMO-CSE-006 with DEMO-CSE-012.
3. Ask: “Using the computed student summary, list the five largest improvements from IA1 to model, including matched-subject counts.”
4. Ask: “Which students have model-exam absences? Distinguish them from low scores.”
5. Ask: “Draft a one-week remedial plan based on model-exam subject summaries. Do not infer weak topics.”
6. Ask: “Draft a concise HoD report with evidence, proposed actions and coverage limitations.” Download it in Reports & data.

## What is included

- `data/Faculty_Assessment_Dataset.xlsx`: formatted workbook with marks, students, subjects and guide.
- `data/Assessment_Records.csv`: 1,600 long-format assessment rows loaded by default.
- `data/Notes.txt`: planted patterns and dataset assumptions.
- Python app, analytics engine, OpenAI Responses API integration, Dockerfile, Compose configuration and tests.

Upload CSV files matching the bundled CSV schema. Excel is included for faculty review; the app upload accepts CSV only. Additional columns are allowed. Required columns are documented in `analytics.py`. Use exactly IA1/IA2/IA3/MODEL, maxima 50/50/50/100 and Present/Absent. Absent marks must be blank; real zero scores remain numeric zero. Duplicate keys and inconsistent student/subject mappings are rejected.

## How answers work

Python calculates normalized scores, subject summaries, per-student averages and matched-subject progress. Absent records are excluded from averages and shown separately. Progress is the mean of model minus IA1 percentages over subjects present in both endpoints. Students with different matched counts are not directly equivalent. Uploaded missing rows remain missing, not automatically marked absent.

The assistant receives the computed summaries and full loaded records as evidence. The included dataset fits a long-context model, but larger uploads can exceed model context limits or increase cost. No arbitrary generated Python or SQL is executed. This is evidence-grounded chat, not a general query engine: requests for aggregates absent from the evidence should be declined rather than guessed. LLM wording and numerical claims still require review against the visible evidence. Question-level topic analysis and official pass/eligibility calculations are deliberately unsupported.

Loaded student marks and chat are sent to OpenAI when a question is submitted; `store=false` is set. Use the included fictional data for the session. This does not imply zero provider retention. Uploaded files and chat remain in Streamlit session memory and are not saved by the app. Download reports before ending the session. Changing dataset or threshold clears the conversation.

## Tests

With requirements installed, run `python -m unittest discover -s tests -v`.
For a container smoke check after starting, visit http://localhost:8501/_stcore/health or run `docker compose ps` and check the service becomes healthy.

## Reference documentation

- Streamlit chat: https://docs.streamlit.io/develop/api-reference/chat
- OpenAI Responses: https://developers.openai.com/api/reference/resources/responses/methods/create
