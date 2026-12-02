"""
widgets/task_cards.py

The look of the Dashboard's "Today's Tasks" list: a progress summary card, one card per task
(coloured edge by priority, goal and time chips, tidy "done" state) and small group labels.
Pure HTML/CSS strings -- the tick boxes themselves stay real Streamlit checkboxes
(see widgets/task_widgets.py), so nothing about how ticking works changes.
"""

import html

from utils.helper import format_duration

# priority -> (edge/pill colour, soft background, label)
_PRIORITY = {
    1: ("#E5484D", "#FDECEC", "High"),
    2: ("#F5A623", "#FEF3DC", "Medium"),
    3: ("#7B8099", "#EEF0F6", "Low"),
}

_CSS = (
    "<style>"
    ".lo-tsum{background:#FFFFFF;border:1px solid #E7E5F0;border-radius:16px;padding:14px 18px 14px 18px;"
    "margin:2px 0 14px 0;box-shadow:0 2px 10px rgba(101,88,224,.07);}"
    ".lo-tsum.all{background:linear-gradient(135deg,#F1FBF6,#E4F5EC);border-color:#BFE6D1;}"
    ".lo-tsum-top{display:flex;justify-content:space-between;align-items:baseline;gap:10px;}"
    ".lo-tsum-big{font-size:20px;font-weight:800;color:#14141F;letter-spacing:-.3px;}"
    ".lo-tsum-big small{font-size:13px;font-weight:600;color:#6B7084;letter-spacing:0;}"
    ".lo-tsum-pct{font-size:15px;font-weight:800;color:#6558E0;}"
    ".lo-tsum.all .lo-tsum-pct{color:#2FA36B;}"
    ".lo-tsum-bar{height:9px;border-radius:9px;background:#ECE9FD;margin:10px 0 9px 0;overflow:hidden;}"
    ".lo-tsum.all .lo-tsum-bar{background:#CDEBDB;}"
    ".lo-tsum-bar>i{display:block;height:100%;border-radius:9px;background:linear-gradient(90deg,#6558E0,#9B8CF7);"
    "transition:width .5s ease;}"
    ".lo-tsum.all .lo-tsum-bar>i{background:linear-gradient(90deg,#2FA36B,#5CC796);}"
    ".lo-tsum-line{font-size:12.5px;color:#6B7084;}"
    ".lo-tsum-line span{display:inline-block;margin:0 16px 2px 0;}"
    ".lo-tsum-line b{color:#3B4052;}"
    ".lo-tgrp{font-size:11px;font-weight:800;letter-spacing:1px;text-transform:uppercase;color:#6B7084;"
    "margin:12px 0 2px 2px;}"
    ".lo-tgrp i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:8px;}"
    ".lo-tgrp span{font-weight:700;color:#9A9EB2;letter-spacing:.4px;text-transform:none;margin-left:8px;}"
    ".lo-tk{display:flex;align-items:center;justify-content:space-between;gap:12px;background:#FFFFFF;"
    "border:1px solid #E7E5F0;border-left:5px solid var(--pc);border-radius:14px;padding:10px 14px;"
    "box-shadow:0 1px 3px rgba(20,20,31,.04);transition:box-shadow .15s ease,transform .15s ease;}"
    ".lo-tk:hover{box-shadow:0 4px 14px rgba(101,88,224,.13);transform:translateY(-1px);}"
    ".lo-tk.done{background:#F6FBF8;border-color:#D5EDE1;border-left-color:#2FA36B;box-shadow:none;}"
    ".lo-tk-main{min-width:0;}"
    ".lo-tk-title{font-size:15px;font-weight:700;color:#14141F;line-height:1.3;word-break:break-word;}"
    ".lo-tk.done .lo-tk-title{text-decoration:line-through;color:#8A8FA3;font-weight:600;}"
    ".lo-tk-chips{margin-top:6px;}"
    ".lo-chip{display:inline-block;font-size:11.5px;font-weight:600;padding:2px 9px;margin:0 6px 3px 0;"
    "border-radius:999px;background:#F1F2F7;color:#4A4F66;}"
    ".lo-chip.goal{background:#ECE9FD;color:#4A3FCF;}"
    ".lo-chip.ok{background:#DDF3E8;color:#1F7A50;}"
    ".lo-tk-pri{flex:0 0 auto;font-size:11.5px;font-weight:800;padding:3px 11px;border-radius:999px;"
    "background:var(--ps);color:var(--pc);letter-spacing:.3px;}"
    ".lo-tk.done .lo-tk-pri{background:#EEF0F6;color:#9A9EB2;}"
    "</style>"
)


def tasks_css() -> str:
    return _CSS


def _esc(text) -> str:
    return html.escape(str(text or ""), quote=True)


def _planned_minutes(task: dict) -> float:
    if task.get("planned_start_time") and task.get("planned_end_time"):
        try:
            sh, sm = map(int, task["planned_start_time"].split(":"))
            eh, em = map(int, task["planned_end_time"].split(":"))
            return max((eh * 60 + em) - (sh * 60 + sm), 0)
        except (ValueError, AttributeError):
            return 0
    return 0


def summary_html(tasks: list) -> str:
    """Progress card: 'x of y done', a bar, and a one-line status."""
    total = len(tasks)
    done = sum(1 for t in tasks if t.get("is_done"))
    percent = round(100 * done / total) if total else 0
    pending = [t for t in tasks if not t.get("is_done")]
    high_left = sum(1 for t in pending if t.get("priority") == 1)
    planned = sum(_planned_minutes(t) for t in pending)

    if total and done == total:
        top = '<div class="lo-tsum-big">All done for today &#127881;</div>'
        line = f'<span><b>{total}</b> of <b>{total}</b> tasks completed - great work!</span>'
        klass = "lo-tsum all"
    else:
        top = f'<div class="lo-tsum-big">{done} <small>of {total} done</small></div>'
        parts = [f"<span><b>{len(pending)}</b> to go</span>"]
        if high_left:
            parts.append(f"<span><b>{high_left}</b> high priority left</span>")
        if planned:
            parts.append(f"<span>about <b>{format_duration(planned)}</b> planned</span>")
        line = "".join(parts)
        klass = "lo-tsum"

    return (
        f'<div class="{klass}"><div class="lo-tsum-top">{top}<div class="lo-tsum-pct">{percent}%</div></div>'
        f'<div class="lo-tsum-bar"><i style="width:{percent}%;"></i></div>'
        f'<div class="lo-tsum-line">{line}</div></div>'
    )


def group_label_html(text: str, priority: int | None = None, count: int | None = None) -> str:
    dot = ""
    if priority in _PRIORITY:
        dot = f'<i style="background:{_PRIORITY[priority][0]};"></i>'
    extra = f"<span>{count}</span>" if count is not None else ""
    return f'<div class="lo-tgrp">{dot}{_esc(text)}{extra}</div>'


def card_html(task: dict) -> str:
    """One task as a card. (The tick box is a separate Streamlit widget placed beside it.)"""
    done = bool(task.get("is_done"))
    colour, soft, label = _PRIORITY.get(task.get("priority", 2), _PRIORITY[2])

    chips = []
    if task.get("goal_title"):
        chips.append(f'<span class="lo-chip goal">&#127937; {_esc(task["goal_title"])}</span>')
    if task.get("planned_start_time") and task.get("planned_end_time"):
        chips.append(f'<span class="lo-chip">&#128336; {_esc(task["planned_start_time"])}&ndash;{_esc(task["planned_end_time"])}</span>')
    if done:
        chips.append('<span class="lo-chip ok">&#10003; Done</span>')
    chip_row = f'<div class="lo-tk-chips">{"".join(chips)}</div>' if chips else ""

    return (
        f'<div class="lo-tk{" done" if done else ""}" style="--pc:{colour};--ps:{soft};">'
        f'<div class="lo-tk-main"><div class="lo-tk-title">{_esc(task.get("title"))}</div>{chip_row}</div>'
        f'<span class="lo-tk-pri">{label}</span></div>'
    )


def order_for_display(tasks: list) -> list:
    """Open tasks first (keeping their priority order), finished ones after them."""
    return [t for t in tasks if not t.get("is_done")] + [t for t in tasks if t.get("is_done")]


def group_of(task: dict):
    """Which group label a task sits under: its priority while open, 'done' once finished."""
    return "done" if task.get("is_done") else task.get("priority", 2)
