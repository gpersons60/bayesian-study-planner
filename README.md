# Bayesian Study Planner

**COSC 329 final project | Python, pgmpy, Streamlit and Google Calendar API**

A local, interactive study planner that uses a ten-variable Bayesian network to compare possible study actions, selects the action with the highest expected utility, and optionally finds a conflict-free time in Google Calendar. No web deployment is required.

- **Repository:** https://github.com/gpersons60/bayesian-study-planner
- **Project showcase:** https://youtu.be/CoozLtUo-YE (recorded demonstration of the earlier CLI and Calendar functionality)

## Project status

**Implemented:**

- Bayesian network with three topic difficulties, three mastery variables, stress, exam urgency, study action and exam success.
- Handcrafted conditional probability tables (CPTs) with model-validity tests.
- Exact probabilistic inference using `pgmpy` Variable Elimination.
- Expected-utility comparison of rest, light review, moderate study and intense study.
- Interactive Streamlit interface accepting a course name, exactly three custom topic names, difficulty, mastery (including unknown), stress and exam date.
- Probability/utility comparisons, explanation of the recommendation and model limitations.
- Google Calendar event preview and explicit event creation on a non-primary destination calendar.
- Bounded Calendar availability retrieval, expansion of recurring events, filtering of cancelled/free events, all-day event handling, and conflict-aware single-session placement.
- 44 automated tests passing locally on 13 December 2026, including Streamlit AppTest cases and mocked Calendar integration.

**Known limitations / future work:**

- The CPT values are *handcrafted assumptions*, **not trained or calibrated on real students**. Reported success probabilities are illustrative, not validated predictions or measured accuracy.
- The Bayesian model has exactly **three concept slots**. Custom topic names label those slots; they do not introduce additional nodes. The UI evaluates one course at a time.
- Difficulty, mastery and stress use discrete categories rather than continuous scores.
- The planner proposes **one uninterrupted session**, not a complete multi-session timetable or a topic-level allocation of study hours.
- The default scheduling window is 09:00-21:00 local time, with 15-minute buffers around busy events. It searches at most 14 days ahead, **before the exam date**, and checks only the calendars selected in the form.
- Calendar API authentication, permissions and network availability are required for live scheduling. Scheduling and insertion are separate API calls; another event added between the final check and insertion could still cause a race condition.
- The interactive site runs locally; it is not hosted or deployed.
- UI Calendar tests are mocked. The earlier CLI demonstrated live event creation on a dedicated test calendar, but the full UI workflow requires the user's Google Calendar credentials for a live run.

## Setup (Windows)

A compatible Python version is required. The project has been run locally with Python 3.14; Python 3.12 is also suitable when its dependencies are available.

Open Command Prompt from the repository root, then run the following commands **one at a time**:

```cmd
py -m venv .venv
```

```cmd
.venv\Scripts\activate.bat
```

```cmd
python -m pip install -r requirements.txt
```

Launch the interactive application:

```cmd
python -m streamlit run app.py
```

Open the local URL displayed in the terminal (normally `http://localhost:8501`). To stop the app, press `Ctrl+C`.

## Using the website

1. Enter the course name and exam date.
2. Name **three topics**. For each topic, choose difficulty (`easy`/`hard`) and mastery (`low`/`high`/`unknown`).
3. Select your current stress level (`low`/`high`), then submit the form.
4. Review the recommended action, duration, estimated passing probabilities and expected utilities. Expand **How the algorithm works** for interpretation.
5. Optionally, enter the calendar containing existing commitments (default `primary`), the **explicit non-primary destination study calendar ID**, and an IANA timezone (default `America/Vancouver`).
6. Select **Find available study time** to preview a proposed session. This **does not create an event**.
7. Select **Create study event** only if you want to save it. The program checks availability again immediately before creating the event. A new conflict requires another search.

If `rest` is recommended, no Calendar event is proposed. If no suitable slot is found or the Calendar API fails, the Bayesian study recommendation remains available.

## Google Calendar configuration (optional)

The Bayesian recommendation works without any Google credentials. Live Calendar reads and writes require setup:

1. Create a Google Cloud project and enable **Google Calendar API**.
2. Configure the OAuth consent screen and, while in testing mode, add the intended Google account as a test user.
3. Create a **Desktop application** OAuth client and download the client-secret JSON file into the repository root as `credentials.json`.
4. Create or select a separate destination study calendar in Google Calendar. Find its ID under **Settings > Settings for my calendars > [calendar name] > Integrate calendar**.
5. Launch the local app. At the first Calendar request, follow the browser-based Google OAuth authorisation flow. The app stores the resulting `token.json` locally.
6. Use `primary` only as a *source* calendar for checking commitments; event creation requires an explicit **non-primary** calendar ID.

The local OAuth scope is `https://www.googleapis.com/auth/calendar.events`. **Never share or commit** `credentials.json`, `token.json`, or `.env` files. These are already excluded by `.gitignore`. In Google OAuth testing mode, authorisation may require renewal.

## Reproduce the demonstrations

Run all four preconfigured CLI scenarios without writing to Calendar:

```cmd
python -m src.demo
```

Run a single scenario:

```cmd
python -m src.demo --scenario struggling
```

The supported scenarios are `advanced`, `struggling`, `stressed` and `low-mastery`. They exercise all four recommendations: rest (0 h), moderate (3 h), light (1 h) and intense (5 h), respectively.

Preview a Calendar event without saving it (example date; choose a valid desired time):

```cmd
python -m src.demo --scenario struggling --preview-calendar --start 2026-12-16T09:00:00-08:00 --timezone America/Vancouver
```

Live CLI creation is available only with explicit `--calendar-id` (not `primary`) and `--confirm-calendar-create` parameters. Use a dedicated test calendar; creation **writes a real event**.

## Run the automated tests

```cmd
python -m unittest discover -s tests -v
```

**Last confirmed local outcome:** 44 tests, 44 passed, 0 failures, 0 skipped (13 December 2026). The `pgmpy` `StructureScore` deprecation warning and Streamlit's bare-mode `ScriptRunContext` warnings are non-fatal. The tests do not make live Google Calendar API calls; Calendar interactions are mocked.

Testing includes network structure and acyclicity, CPT validity, inference and utility, scenario recommendations, custom-input validation, Calendar event durations and creation, busy-interval retrieval, pagination, recurring/all-day/transparent event handling, buffering, rest and no-slot behaviour, and website preview/confirmation/conflict/error flows.

## Algorithm summary

The Bayesian network has 10 discrete nodes:

- `concept_i_difficulty` (easy / hard), `i = 1,2,3`
- `concept_i_mastery` (low / high), `i = 1,2,3`
- `stress_level` (low / high)
- `exam_urgency` (near / far; near means 0-7 days to the exam)
- `study_action` (rest / light / moderate / intense)
- `exam_success` (fail / pass)

Each difficulty influences its corresponding mastery. The three mastery variables, stress, urgency and candidate action influence exam success. Handcrafted CPTs define every required distribution; unobserved mastery is marginalised by Variable Elimination.

For each action `a`, the system estimates `P(exam_success=pass | evidence, study_action=a)` and calculates:

`Utility(a) = 100 * P(pass | evidence, a) - StressCost(a) * StressMultiplier`

`StressCost`: rest `0`, light `2`, moderate `8`, intense `18`.

`StressMultiplier`: low stress `1.0`, high stress `1.5`.

The recommendation is the action with the highest expected utility. The Calendar scheduler then finds an available time for the corresponding 0-, 1-, 3- or 5-hour duration; the Bayesian model itself does **not** infer specific appointment times.

## Files and feature mapping

| Path | Purpose |
|---|---|
| `app.py` | Streamlit inputs, results, charts, Calendar search/preview/confirmation |
| `src/network_structure.py` | Ten-variable Bayesian network and discrete states |
| `src/cpts.py` | Handcrafted priors and conditional probability tables |
| `src/inference.py` | `pgmpy` Variable Elimination and exam-success probabilities |
| `src/utility.py` | Stress-adjusted expected utilities and action selection |
| `src/planner.py` | Validation and mapping of custom topics to Bayesian evidence |
| `src/calendar_availability.py` | Calendar event listing, busy intervals and conflict-free slot search |
| `src/calendar_integration.py` | Google OAuth, event preview construction and explicit event creation |
| `src/demo.py` | Four reproducible CLI scenarios and CLI Calendar options |
| `src/main.py` | Early project starter for exam-date arithmetic; not the full app entry point |
| `tests/test_*.py` | 44 automated unit, integration and Streamlit AppTest cases |
| `requirements.txt` | Python dependencies |
| `.gitignore` | Excludes credentials, tokens, virtual environment and local files |

## Testing interpretation and project/bug status

Automated test success means the stated model properties and program behaviours matched their expectations; it is **not** an accuracy estimate for exam outcomes. Examples include valid CPT row sums, monotonic success under more intensive study, reproducible utility calculations, intended scenario choices, Calendar interval handling, and prevention of accidental writes during previews. The Google Calendar tests use controlled mocks to avoid modifying any real events.

**Known non-blocking issues:** `src/main.py` retains an outdated starter message; use `app.py` or `src/demo.py` as documented above. Some Streamlit visual styling relies on component-specific CSS selectors. A Google Calendar read followed by a write is not a transactional reservation and therefore cannot completely eliminate simultaneous edits.

## Dependencies and references

- `pgmpy` for probabilistic graphical models and Variable Elimination: https://pgmpy.org/
- Streamlit for the local browser interface: https://docs.streamlit.io/
- Google Calendar API for event listing and insertion: https://developers.google.com/workspace/calendar/api/guides/overview

The repository contains the application, test inputs and code-defined CPT values required to reproduce the coursework results.
