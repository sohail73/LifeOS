"""
widgets/task_widgets.py

Shared "task checklist" row, used both on the Goals & Tasks page
(full controls: reschedule, delete) and the Dashboard (compact: just
see and check off what's due today, so it's visible the moment you
land on the app). Both share the same completion popup (duration +
subject), which logs a real study session -- see
database.queries.complete_task_with_session.
"""

from datetime import date

import streamlit as st

from database.queries import (
    delete_task,
    reschedule_task,
    set_task_priority,
    uncomplete_task,
)
from utils.ui import priority_badge
from widgets.complete_popup import apply_pending_untick, render_complete_popup
from widgets.task_cards import card_html, group_label_html, group_of, order_for_display, summary_html, tasks_css

_PRIORITY_NAMES = {1: "High", 2: "Medium", 3: "Low"}


def _checkbox_and_card_columns():
    """Tick box on the left, task card on the right, centred on each other when Streamlit supports it."""
    try:
        return st.columns([1, 14], vertical_alignment="center")
    except TypeError:  # older Streamlit without vertical_alignment
        return st.columns([1, 14])


def render_task_checklist(
    user_id: int,
    tasks: list[dict],
    subject_names: list[str],
    subject_lookup: dict,
    key_prefix: str,
    task_date: date,
    compact: bool = False,
) -> None:
    """
    compact=True (Dashboard) shows just a checkbox + title (with a
    priority badge, so you can see at a glance what to do first) --
    no reschedule/delete/priority-change controls, keeping those
    management actions on the Goals & Tasks page as the single place
    to manage tasks. Tasks are always passed in already sorted by
    priority (see database.queries.get_tasks_for_date), so this
    function doesn't re-sort them.

    Order within a priority tier comes from each goal's position (set
    once with Up/Down on the goal card in Goals & Tasks), so there are
    no per-task reorder buttons here.
    """
    if not tasks:
        st.caption("No tasks for this date.")
        return

    priority_options = {"High": 1, "Medium": 2, "Low": 3}
    priority_labels = {1: "High", 2: "Medium", 3: "Low"}

    last_group = None
    show_groups = False
    group_counts: dict = {}
    if compact:
        # Progress card on top; open tasks first (by priority), finished ones under "Completed".
        st.markdown(tasks_css() + summary_html(tasks), unsafe_allow_html=True)
        tasks = order_for_display(tasks)
        for t in tasks:
            group_counts[group_of(t)] = group_counts.get(group_of(t), 0) + 1
        show_groups = len(group_counts) > 1

    for task in tasks:
        if compact and show_groups and group_of(task) != last_group:
            last_group = group_of(task)
            if last_group == "done":
                st.markdown(group_label_html("Completed", count=group_counts[last_group]), unsafe_allow_html=True)
            else:
                st.markdown(
                    group_label_html(f"{_PRIORITY_NAMES.get(last_group, 'Medium')} priority", priority=last_group, count=group_counts[last_group]),
                    unsafe_allow_html=True,
                )
        row_key = f"{key_prefix}_{task['id']}"
        pending_key = f"pending_complete_{row_key}"
        reschedule_key = f"show_reschedule_{row_key}"

        was_done = bool(task["is_done"])
        priority = task.get("priority", 2)

        if compact:
            col_check, col_title = _checkbox_and_card_columns()
            col_priority = col_reschedule = col_delete = None
        else:
            col_check, col_title, col_priority, col_reschedule, col_delete = st.columns([1, 3, 2, 1, 1])

        check_key = f"check_{row_key}"
        apply_pending_untick(row_key, check_key)  # Cancel in the popup un-ticks the box
        new_done = col_check.checkbox("", value=was_done, key=check_key)

        if compact:
            col_title.markdown(card_html(task), unsafe_allow_html=True)
        else:
            label = task["title"]
            if task.get("planned_start_time") and task.get("planned_end_time"):
                label += f"  ·  🕐 {task['planned_start_time']}–{task['planned_end_time']}"
            if task.get("goal_title"):
                label += f"  ·  🏁 {task['goal_title']}"
            if was_done:
                col_title.markdown(f"~~{label}~~")
            else:
                col_title.write(label)

        if not compact:
            if task.get("goal_id"):
                # Priority is inherited from the goal (set once there,
                # not per day) -- show it read-only here, change it on
                # the goal itself to affect every task under it.
                col_priority.markdown(priority_badge(priority), unsafe_allow_html=True)
            else:
                new_priority_label = col_priority.selectbox(
                    "Priority", ["High", "Medium", "Low"],
                    index=["High", "Medium", "Low"].index(priority_labels.get(priority, "Medium")),
                    key=f"priority_{row_key}", label_visibility="collapsed",
                )
                if priority_options[new_priority_label] != priority:
                    set_task_priority(user_id, task["id"], priority_options[new_priority_label])
                    st.rerun()

        if col_reschedule is not None and col_reschedule.button(
            "📅", key=f"resched_btn_{row_key}", help="Reschedule this task"
        ):
            st.session_state[reschedule_key] = not st.session_state.get(reschedule_key, False)

        if col_delete is not None and col_delete.button("🗑️", key=f"del_task_{row_key}"):
            delete_task(user_id, task["id"])
            st.rerun()

        # Just unticked a completed task -- undo it (and remove the
        # study session that was auto-logged when it was completed).
        if was_done and not new_done:
            uncomplete_task(user_id, task["id"])
            st.rerun()

        # Just ticked an incomplete task -- ask how long/which subject first.
        if was_done:
            st.session_state.pop(pending_key, None)  # a finished task never shows the box
        if not was_done and new_done:
            st.session_state[pending_key] = True

        if st.session_state.get(pending_key):
            render_complete_popup(
                user_id=user_id,
                task=task,
                row_key=row_key,
                pending_key=pending_key,
                subject_names=subject_names,
                subject_lookup=subject_lookup,
                task_date_str=task_date.isoformat(),
                goal_title=task.get("goal_title") or "",
            )

        if not compact and st.session_state.get(reschedule_key):
            with st.container(border=True):
                new_date = st.date_input("Move to", value=task_date, key=f"new_date_{row_key}")
                if st.button("Confirm Reschedule", key=f"confirm_resched_{row_key}"):
                    reschedule_task(user_id, task["id"], new_date.isoformat())
                    del st.session_state[reschedule_key]
                    st.success(f"Moved to {new_date.strftime('%d %b %Y')}.")
                    st.rerun()
