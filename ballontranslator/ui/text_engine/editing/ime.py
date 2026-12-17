"""Qt input-method handling shared by the canvas and paired editors."""

from typing import Tuple

from qtpy.QtGui import QInputMethodEvent, QTextCursor


def prepare_input_method_events(
    event: QInputMethodEvent, cursor: QTextCursor, pending_selection: bool,
) -> Tuple[QInputMethodEvent, ...]:
    """Publish a commit before starting the next transient composition.

    Qt can deliver both in one event. During preedit the editors suppress
    change propagation, so each part must run with its own cursor range.

    >>> event = QInputMethodEvent('ㄴ', [])
    >>> event.setCommitString('안')
    >>> events = prepare_input_method_events(event, QTextCursor(), False)
    >>> [(e.commitString(), e.preeditString()) for e in events]
    [('안', ''), ('', 'ㄴ')]
    """
    if not (event.commitString() or event.replacementLength()):
        return (event,)
    # A replacement separated from the old selection by untouched text
    # is a distinct edit. Finish the deletion without rewriting that gap,
    # which can contain rich formatting in the other editor.
    start = event.replacementStart()
    parts: Tuple[QInputMethodEvent, ...] = ()
    if start > 0 or start + event.replacementLength() < 0:
        if pending_selection:
            parts = (QInputMethodEvent(),)
        elif cursor.hasSelection():
            cursor.removeSelectedText()
    if not event.preeditString():
        return (*parts, event)
    commit = QInputMethodEvent()
    commit.setCommitString(event.commitString(), start, event.replacementLength())
    preedit = QInputMethodEvent(event.preeditString(), event.attributes())
    event.accept()
    return (*parts, commit, preedit)


def replacement_span(cursor: QTextCursor, event: QInputMethodEvent) -> Tuple[int, int]:
    """Return the UTF-16 replacement span after Qt removes a selection."""
    position = cursor.selectionStart()
    selected = cursor.selectionEnd() - position
    end = cursor.document().characterCount() - 1 - selected
    start = max(0, min(end, position + event.replacementStart()))
    return start, min(end, start + event.replacementLength())
