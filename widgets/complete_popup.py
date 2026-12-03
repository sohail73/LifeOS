"""
widgets/complete_popup.py

The box that appears when you tick a task: how long did you study, and for which subject?
Shared by Today's Tasks (Dashboard + Goals & Tasks page) and the goal task lists, so they
behave identically.

- A task that belongs to a long-term goal logs its time to the subject named like the goal
  (matched ignoring capital letters, spaces and - _ .). If no such subject exists yet it is created
  automatically when you save. The Subject box is still there, already filled in, so a goal
  like "Data Science" can be switched to "ML" for one task when you want that.
- A task without a goal asks for a subject like before.
- Save and Cancel make the box disappear straight away (before the page reloads), and
  Cancel also un-ticks the task, so the box does not come back.
"""

import streamlit as st

from database.queries import add_subject, complete_task_with_session, toggle_task
from utils.helper import format_duration
from utils.ui import duration_input


def _norm(name: str) -> str:
    """Lower-case and drop spaces, dashes, underscores and dots, so 'Fast API', 'fast-api' and 'FastAPI' match."""
    return "".join(ch for ch in (name or "").lower() if ch not in " -_.\t")


def find_subject(name: str, subject_names: list):
    """The existing subject that is the same name ignoring case, spaces and - _ . (else None)."""
    wanted = _norm(name)
    if not wanted:
        return None
    for candidate in subject_names:
        if _norm(candidate) == wanted:
            return candidate
    return None


def untick_flag(row_key: str) -> str:
    return f"untick_{row_key}"


def apply_pending_untick(row_key: str, check_key: str) -> None:
    """Call BEFORE the row's checkbox is created: carries out an un-tick requested by Cancel."""
    if st.session_state.pop(untick_flag(row_key), False):
        st.session_state[check_key] = False


def _default_minutes(task: dict) -> float:
    minutes = 30
    if task.get("planned_start_time") and task.get("planned_end_time"):
        try:
            sh, sm = map(int, task["planned_start_time"].split(":"))
            eh, em = map(int, task["planned_end_time"].split(":"))
            computed = (eh * 60 + em) - (sh * 60 + sm)
            if computed > 0:
                minutes = computed
        except (ValueError, AttributeError):
            pass
    return minutes


def render_complete_popup(
    user_id: int,
    task: dict,
    row_key: str,
    pending_key: str,
    subject_names: list,
    subject_lookup: dict,
    task_date_str: str,
    goal_title: str = "",
) -> None:
    """Draws the box (call only while st.session_state[pending_key] is set)."""
    goal_title = (goal_title or "").strip()
    slot = st.empty()
    gen_key = f"popup_gen_{row_key}"
    gen = st.session_state.get(gen_key, 0)  # new number after every close -> the next popup starts fresh
    wkey = f"{row_key}_{gen}"

    def close(untick: bool = False) -> None:
        # Order matters: clear the flag FIRST so that even if a rerun interrupts us right here,
        # the box can't come back for a task that is already saved.
        st.session_state.pop(pending_key, None)
        st.session_state[gen_key] = gen + 1
        if untick:
            st.session_state[untick_flag(row_key)] = True
        slot.empty()  # the box vanishes at once, before the page reloads

    with slot.container(border=True):
        st.caption(f"Mark **{task['title']}** complete")

        no_subject = st.checkbox(
            "Just mark it done -- don't log study time for a subject",
            key=f"no_subject_{wkey}",
        )

        if no_subject:
            if st.button("✅ Mark Complete", key=f"quick_complete_{wkey}"):
                toggle_task(user_id, task["id"], True)
                close()
                st.balloons()
                st.success(f"Done: '{task['title']}' marked complete.")
                st.rerun()
            return

        options = list(subject_names)
        default_name = None
        if goal_title:
            default_name = find_subject(goal_title, options)
            if default_name is None:
                options.append(goal_title)  # created automatically when you save
                default_name = goal_title
        elif not options:
            st.warning("Add a subject on the Study page first, or tick the box above.")
            return
        default_index = options.index(default_name) if default_name else 0

        with st.form(f"complete_form_{wkey}"):
            if goal_title:
                st.caption(
                    f"Time goes to the subject **{default_name}** (this goal's subject). "
                    "Change it below only if this task belongs to a different subject."
                )
            subject_choice = st.selectbox(
                "Subject",
                options,
                index=default_index,
                key=f"subj_{wkey}",
                format_func=lambda name: f"{name}  (new subject)" if name not in subject_lookup else name,
            )
            minutes_spent = duration_input(
                "Time studied", key=f"complete_dur_{wkey}", default_minutes=_default_minutes(task)
            )
            notes_input = st.text_input("Notes", value=task["title"], key=f"note_{wkey}")
            confirm_col, cancel_col = st.columns(2)
            confirmed = confirm_col.form_submit_button("✅ Save & Complete")
            cancelled = cancel_col.form_submit_button("Cancel")

    if confirmed:
        subject_id = subject_lookup.get(subject_choice) or add_subject(user_id, subject_choice)
        complete_task_with_session(
            user_id=user_id,
            task_id=task["id"],
            subject_id=subject_id,
            duration_minutes=minutes_spent,
            task_date=task_date_str,
            notes=notes_input,
        )
        close()
        st.balloons()
        st.success(f"Done: '{task['title']}' completed and {format_duration(minutes_spent)} logged to {subject_choice}.")
        st.rerun()
    if cancelled:
        close(untick=True)
        st.rerun()
