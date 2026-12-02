"""
utils/flash.py

Makes sure you SEE the "saved / done" messages.

Many actions do `st.success("Logged 1h of ML")` and then `st.rerun()`. A rerun redraws the
whole page from scratch, which wipes that message before you can read it (so you can't tell
whether the save worked). And on pages with tabs, a message drawn inside one tab is invisible
if the view jumps back to the first tab.

install() wraps st.success / st.rerun once, so EVERY existing success message in the app:
  1. still appears where it always did, and ALSO pops up as a toast (a small notice in the
     corner of the screen that shows whatever tab/scroll position you are on), and
  2. if a rerun follows, is shown again as a toast right after the rerun, so it can't be lost.

begin_run() must be called at the top of each page run (require_login() and app.py do it).
"""

import streamlit as st

_MARK = "_lifeos_flash_installed"


def _toast(message: str, icon: str = "✅") -> None:
    try:
        st.toast(message, icon=icon)
    except Exception:
        pass  # a missing toast must never break a save


def install() -> None:
    if getattr(st, _MARK, False):
        return

    original_success = st.success
    original_rerun = st.rerun

    def success(body, *args, **kwargs):
        result = original_success(body, *args, **kwargs)
        try:
            message = str(body)
            st.session_state.setdefault("_flash_run", []).append(message)
            _toast(message)
        except Exception:
            pass
        return result

    def rerun(*args, **kwargs):
        try:
            waiting = st.session_state.pop("_flash_run", [])
            if waiting:
                st.session_state["_flash_carry"] = waiting
        except Exception:
            pass
        return original_rerun(*args, **kwargs)

    st.success = success
    st.rerun = rerun
    setattr(st, _MARK, True)


def begin_run() -> None:
    """Call once at the top of every page run: shows messages carried over from a rerun."""
    try:
        st.session_state["_flash_run"] = []
        for message in st.session_state.pop("_flash_carry", []):
            _toast(message)
    except Exception:
        pass
