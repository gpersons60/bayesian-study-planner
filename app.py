
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import streamlit as st

from src.calendar_availability import find_earliest_study_slot, get_busy_intervals
from src.calendar_integration import build_study_event, create_study_event
from src.planner import plan_study


def _collect_busy_intervals(calendar_ids, time_min, time_max, timezone):
    intervals = []
    for calendar_id in dict.fromkeys(calendar_ids):
        intervals.extend(get_busy_intervals(calendar_id, time_min, time_max, timezone))
    return intervals


def _search_calendar_proposal(result, commitments_calendar, destination_calendar, timezone):
    st.session_state.pop("calendar_proposal", None)
    commitments_calendar = commitments_calendar.strip()
    destination_calendar = destination_calendar.strip()
    timezone = timezone.strip()
    if not commitments_calendar:
        st.error("Enter the calendar ID to check for commitments.")
        return
    if not destination_calendar or destination_calendar.casefold() == "primary":
        st.error("Enter an explicit destination study calendar ID other than 'primary'.")
        return

    try:
        local_zone = ZoneInfo(timezone)
        now = datetime.now(local_zone)
        exam_date = date.fromisoformat(result["exam_date"])
        exam_start = datetime.combine(exam_date, time.min, local_zone)
        search_end = min(now + timedelta(days=14), exam_start)
        if search_end <= now:
            st.info("No study time is available before the exam within the search window.")
            return

        calendar_ids = (commitments_calendar, destination_calendar)
        busy_intervals = _collect_busy_intervals(calendar_ids, now, search_end, timezone)
        bounded_exam_date = min(exam_date, search_end.date() + timedelta(days=1))
        slot = find_earliest_study_slot(
            busy_intervals,
            result["duration_hours"],
            bounded_exam_date,
            timezone,
            now,
        )
        if slot is None or slot[0] < now or slot[1] > search_end:
            st.info("No available study time was found in the next 14 days before the exam.")
            return

        event = build_study_event(result["recommended_action"], slot[0], timezone)
        st.session_state["calendar_proposal"] = {
            "slot": slot,
            "event": event,
            "created": False,
            "commitments_calendar": commitments_calendar,
            "destination_calendar": destination_calendar,
            "timezone": timezone,
            "search_end": search_end,
        }
    except Exception as error:
        st.error(f"Could not check Calendar availability: {error}")


def _confirm_calendar_proposal(proposal, commitments_calendar, destination_calendar, timezone):
    commitments_calendar = commitments_calendar.strip()
    destination_calendar = destination_calendar.strip()
    timezone = timezone.strip()
    if (
        commitments_calendar != proposal["commitments_calendar"]
        or destination_calendar != proposal["destination_calendar"]
        or timezone != proposal["timezone"]
    ):
        st.session_state.pop("calendar_proposal", None)
        st.warning("Calendar settings changed. Find available study time again before creating the event.")
        return
    if not destination_calendar or destination_calendar.casefold() == "primary":
        st.session_state.pop("calendar_proposal", None)
        st.error("An explicit non-primary destination study calendar ID is required.")
        return

    try:
        local_zone = ZoneInfo(timezone)
        now = datetime.now(local_zone)
        start, end = proposal["slot"]
        if start <= now or end > proposal["search_end"]:
            st.session_state.pop("calendar_proposal", None)
            st.warning("That proposed time has passed or is outside the search window. Find a new time.")
            return

        check_min = start - timedelta(minutes=15)
        check_max = end + timedelta(minutes=15)
        busy_intervals = _collect_busy_intervals(
            (commitments_calendar, destination_calendar), check_min, check_max, timezone
        )
        if any(
            start < busy_end + timedelta(minutes=15)
            and end > busy_start - timedelta(minutes=15)
            for busy_start, busy_end in busy_intervals
        ):
            st.session_state.pop("calendar_proposal", None)
            st.warning("That time is no longer available. Find available study time again.")
            return

        create_study_event(proposal["event"], destination_calendar)
        proposal["created"] = True
        st.session_state["calendar_proposal"] = proposal
        st.success("Study event created in the selected destination calendar.")
    except Exception as error:
        st.error(f"Could not recheck availability or create the Calendar event: {error}")


def _render_calendar_scheduler(result):
    st.subheader("Schedule your study session")
    if result["recommended_action"] == "rest" or result["duration_hours"] == 0:
        st.info("Rest is recommended; no study session is required.")
        return

    commitments_calendar = st.text_input(
        "Calendar to check for commitments", "primary", key="commitments_calendar_id"
    )
    destination_calendar = st.text_input(
        "Destination study calendar ID",
        placeholder="Enter a non-primary Calendar ID",
        key="destination_calendar_id",
    )
    timezone = st.text_input(
        "Local timezone", "America/Vancouver", key="calendar_timezone"
    )
    if st.button("Find available study time", key="find_available_time"):
        _search_calendar_proposal(
            result, commitments_calendar, destination_calendar, timezone
        )

    proposal = st.session_state.get("calendar_proposal")
    if not proposal:
        return
    start, end = proposal["slot"]
    st.markdown(
        f"**Available locally:** {start.strftime('%A, %B %d, %Y %I:%M %p %Z')} "
        f"to {end.strftime('%A, %B %d, %Y %I:%M %p %Z')} "
        f"({proposal['timezone']})"
    )
    st.caption("Calendar event preview")
    st.json(proposal["event"])
    if proposal["created"]:
        st.success("This study event has already been created.")
    elif st.button("Create study event", key="create_calendar_event"):
        _confirm_calendar_proposal(
            proposal, commitments_calendar, destination_calendar, timezone
        )


st.set_page_config(page_title="Bayesian Study Planner", page_icon="📚", layout="wide")
st.markdown(
    """
    <style>
    .stApp { background: #f5f7f5; color: #172a26; }
    .block-container { max-width: 1120px; padding-top: 2rem; padding-bottom: 3rem; }
    h1, h2, h3 { color: #183c34; letter-spacing: -0.025em; }
    [data-testid="stWidgetLabel"],
    [data-testid="stWidgetLabel"] p,
    [data-testid="stWidgetLabel"] label { color: #243b35 !important; opacity: 1 !important; }
    input, [data-baseweb="select"] [role="combobox"] { color: #ffffff !important; }
    [data-testid="stMetric"] {
        background: #ffffff !important; color: #172a26 !important;
        border: 1px solid #e1e9e4; border-radius: 12px;
        padding: 1rem 1.1rem;
    }
    [data-testid="stMetricLabel"], [data-testid="stMetricLabel"] p {
        color: #405b52 !important;
    }
    [data-testid="stMetricValue"], [data-testid="stMetricValue"] div {
        color: #172a26 !important;
    }
    div[data-testid="stForm"] {
        background: #ffffff; border: 1px solid #e1e9e4; border-radius: 14px;
        padding: 1rem 1.25rem;
    }
    [data-testid="stExpander"], [data-testid="stExpander"] details {
        background: #ffffff !important; color: #183c34 !important;
    }
    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary p,
    [data-testid="stExpander"] summary svg {
        background: #ffffff !important; color: #183c34 !important; fill: #183c34 !important;
    }
    [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) {
        background: #174b3a !important; color: #ffffff !important;
        border: 1px solid #174b3a;
    }
    [data-testid="stAlert"]:has([data-testid="stAlertContentSuccess"]) p {
        color: #ffffff !important;
    }
    [data-testid="stButton"] button {
    background-color: #174b3a !important;
    color: #ffffff !important;
    border-color: #174b3a !important;
}

[data-testid="stButton"] button p {
    color: #ffffff !important;
}

[data-testid="stButton"] button:hover {
    background-color: #21634a !important;
}
    @media (max-width: 720px) {
        [data-testid="stHorizontalBlock"] { flex-wrap: wrap; }
        [data-testid="stHorizontalBlock"] > [data-testid="column"] {
            min-width: 100% !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    "<div style='color:#52766b;font-weight:700;letter-spacing:.12em;"
    "font-size:.78rem'>COSC 329 · BAYESIAN STUDY PLANNER</div>",
    unsafe_allow_html=True,
)
st.title("Make your next study session count")
st.write(
    "Describe your course, topics, and exam timeline to compare four study options "
    "with the Bayesian study model."
)

with st.form("study_plan_form"):
    st.subheader("Course and exam")
    course_name = st.text_input("Course name", "Biology 101", key="course_name")
    exam_date = st.date_input(
        "Exam date",
        value=date.today() + timedelta(days=14),
        min_value=date.today(),
        key="exam_date",
    )

    st.subheader("Your topics")
    topic_columns = st.columns(3)
    topic_defaults = ("Cell biology", "Genetics", "Ecology")
    topics, difficulties, masteries = [], [], []
    for index, (column, default) in enumerate(zip(topic_columns, topic_defaults), 1):
        with column:
            st.markdown(f"**Topic {index}**")
            topics.append(st.text_input(f"Topic {index} name", default, key=f"topic_{index}"))
            difficulties.append(st.selectbox(
                f"Topic {index} difficulty", ["easy", "hard"],
                index=1 if index == 2 else 0, key=f"difficulty_{index}",
            ))
            masteries.append(st.selectbox(
                f"Topic {index} mastery", ["unknown", "low", "high"],
                index=0, key=f"mastery_{index}",
            ))

    stress_level = st.selectbox("Current stress level", ["low", "high"], key="stress_level")
    submitted = st.form_submit_button("Get my study recommendation", type="primary", key="submit_plan")

if submitted:
    st.session_state.pop("calendar_proposal", None)
    try:
        st.session_state["latest_plan"] = plan_study(
            course_name, topics, difficulties, masteries, stress_level, exam_date
        )
    except ValueError as error:
        st.session_state.pop("latest_plan", None)
        st.error(str(error))

result = st.session_state.get("latest_plan")
if result:
    st.divider()
    st.subheader("Your study plan")
    action = result["recommended_action"]
    action_label = "Rest" if action == "rest" else f"{action.title()} study"
    duration_label = "No session" if result["duration_hours"] == 0 else f'{result["duration_hours"]} hours'
    st.success(
        f"Recommended action: **{action_label}** · "
        f"Suggested duration: **{duration_label}**"
    )

    course_col, exam_col, days_col = st.columns(3)
    course_col.metric("Course", result["course"])
    exam_col.metric("Exam date", result["exam_date"])
    days_col.metric("Days until exam", result["days_remaining"])

    st.markdown(
        f"The recommendation has the highest expected utility: **{result['expected_utilities'][action]:.2f}**. "
        "Expected utility balances estimated passing probability against the stress cost of each action; "
        f"your reported stress level is **{result['stress_level']}**."
    )

    actions = ("rest", "light", "moderate", "intense")
    comparison = [
        {
            "Action": item.title(),
            "Pass probability": result["pass_probabilities"][item],
            "Expected utility": result["expected_utilities"][item],
        }
        for item in actions
    ]

    st.dataframe(
        [
            {
                "Action": row["Action"],
                "Estimated pass probability": f'{row["Pass probability"]:.1%}',
                "Expected utility": f'{row["Expected utility"]:.2f}',
            }
            for row in comparison
        ],
        hide_index=True,
        width="stretch",
    )

    probability_chart = [
        {"Action": row["Action"], "Pass probability (%)": row["Pass probability"] * 100}
        for row in comparison
    ]

    probability_col, utility_col = st.columns(2)

    with probability_col:
        st.markdown("#### Estimated probability of passing")
        st.bar_chart(
            probability_chart,
            x="Action",
            y="Pass probability (%)",
            x_label="Study action",
            y_label="Estimated probability of passing (%)",
            color="#3f7b65",
            width="stretch",
        )

    with utility_col:
        st.markdown("#### Expected utility by action")
        st.bar_chart(
            comparison,
            x="Action",
            y="Expected utility",
            x_label="Study action",
            y_label="Expected utility",
            color="#547b9a",
            width="stretch",
        )

    _render_calendar_scheduler(result)
else:
    st.info("Submit your study information to see a personalised recommendation.")

st.caption(
    "These probabilities are illustrative model estimates based on handcrafted assumptions. "
    "They have not been validated against real student outcomes."
)

with st.expander("How the algorithm works"):
    st.markdown(
        """
        - **Ten-variable Bayesian network:** three topic difficulties, three corresponding mastery
          levels, stress, exam urgency, study action, and exam success. Your topic names label the
          three existing concepts; they do not add variables.
        - **Handcrafted conditional probability tables (CPTs):** the model uses explicit coursework
          assumptions rather than probabilities learned from student data. Unknown mastery is left
          unobserved so the model accounts for it probabilistically.
        - **Variable Elimination:** pgmpy computes the probability of passing under each of the four
          possible study actions using your information as evidence.
        - **Expected utility:** each action's estimated passing probability is balanced against its
          stress cost, with the cost adjusted for your reported stress. The highest-utility action is
          recommended.
        - **Available actions, in comparison order:** Rest (0 hours), Light review (1 hour),
          Moderate study (3 hours), and Intense study (5 hours).

        **Important:** these are illustrative estimates from handcrafted assumptions, not
        predictions validated using real student outcome data.
        """
    )
