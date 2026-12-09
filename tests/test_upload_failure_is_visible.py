"""A rejected attachment must be VISIBLE, and must not be swallowed.

THE DEFECT
----------
The chat client uploads each pending file and, on failure, did this:

    } catch (e) { console.error('upload failed', e); }

and then carried on: the message was sent with the text and whatever
attachments had succeeded, and the file that had been REJECTED was
simply gone.

That is the worst possible failure for an attachment.  The operator
picks a document, the server refuses it with a 415 and a list of the
types it accepts, and the client throws that list into the console
where nobody reads it.  The message goes out looking complete.  The
operator is told nothing, and the agent is handed a conversation with
no file in it.

It is not hypothetical.  This repository's own chat has lost two
uploads this way, both of them markdown files, both of them on a
turn where the operator was handing the agent something to read.  The
operator's message went out; the file did not.

THE FIX
-------
Two parts, and the second is the one that matters:

  1. The client must NOT send the message when an upload failed.  It
     must keep the pending files, tell the operator which file was
     refused and why, and let them send it again.

  2. The server's accept list and the client's ``accept`` attribute
     must agree, so the file picker offers what the server accepts.

The first is the fix.  The second is the courtesy.
"""

import re
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
APP_JS = (REPO / "app" / "static" / "app.js").read_text()
API_PY = (REPO / "app" / "routes" / "api.py").read_text()
CHAT_HTML = (REPO / "app" / "templates" / "chat.html").read_text()


def _strip_js_comments(text: str) -> str:
    """The source with its comments removed.

    A test that reads the source must read the CODE.  A comment that
    quotes the old broken line -- which is exactly what a good fix
    does, to say what it replaced -- must not read as the defect.
    String literals are respected, so a URL in a string is not
    mistaken for a comment.
    """
    out: list[str] = []
    i = 0
    n = len(text)
    quote = None
    while i < n:
        c = text[i]
        if quote:
            out.append(c)
            if c == "\\" and i + 1 < n:
                out.append(text[i + 1])
                i += 2
                continue
            if c == quote:
                quote = None
            i += 1
            continue
        if c in "'\"":
            quote = c
            out.append(c)
            i += 1
            continue
        if text.startswith("//", i):
            while i < n and text[i] != "\n":
                i += 1
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            i = n if end == -1 else end + 2
            continue
        out.append(c)
        i += 1
    return "".join(out)


def _submit_handler() -> str:
    """The body of the chat form's submit handler in app.js."""
    start = APP_JS.find("form.addEventListener('submit'")
    assert start >= 0, "app.js must have a chat form submit handler"
    rest = APP_JS[start:]
    nxt = rest.find("\n  if (attachBtn && attachInput)")
    return rest if nxt < 0 else rest[:nxt]


def _allowed_mimes() -> set[str]:
    """The content types the upload endpoint accepts."""
    block = re.search(
        r"_ALLOWED_MIME\s*=\s*frozenset\(\{(.*?)\}\)", API_PY, re.S
    )
    assert block, "api.py must define _ALLOWED_MIME"
    return set(re.findall(r'"([^"]+)"', block.group(1)))


def _pickers_accept() -> set[str]:
    """The content types the file picker offers."""
    block = re.search(r'id="attachInput"[^>]*accept="([^"]*)"', CHAT_HTML)
    assert block, "chat.html must have the attach input with an accept list"
    return {m for m in block.group(1).split(",") if m.strip()}


# --- the client must not swallow the failure ------------------------------

def test_the_client_does_not_swallow_an_upload_failure():
    """The console is not a place to tell the operator anything.

    ``console.error('upload failed', e)`` and then carry on is the
    defect: the message goes out without the file and nobody is told.
    """
    handler = _strip_js_comments(_submit_handler())
    assert "console.error('upload failed'" not in handler, (
        "the client must not swallow an upload failure -- the operator "
        "has to be told which file was refused and why"
    )


def test_the_client_reports_the_refused_file():
    """The report has to name the file, or the operator cannot fix it."""
    handler = _strip_js_comments(_submit_handler())
    assert "alert(" in handler or "showError(" in handler or "setError(" in handler, (
        "the client must show the operator that an attachment was refused"
    )
    # ... and it must not send the message in that case.
    assert re.search(
        r"catch\s*\([^)]*\)\s*\{[^}]*(alert|showError|setError)", handler
    ), "the refusal must be reported from the catch that saw it"


def test_the_client_keeps_the_file_after_a_refusal():
    """The refused file stays pending, so the operator can send it again.

    Dropping it on the floor is the other half of the defect: even
    with a message, the operator cannot retry without re-picking the
    file.
    """
    handler = _strip_js_comments(_submit_handler())
    # The pending list is cleared once, further down, on the way to
    # sending the message.  When an upload has failed the handler must
    # RETURN before reaching it -- so the refused file is still
    # pending and the operator can send it again.
    guard = handler.find("if (uploadFailed)")
    assert guard != -1, (
        "the handler must check whether an upload failed"
    )
    clear = handler.find("pendingFiles = [];")
    assert clear != -1, "the handler must clear the pending list"
    assert guard < clear, (
        "the failure guard must come BEFORE the pending list is "
        "cleared, or the refused file is dropped on the floor"
    )
    # ... and the guard must actually return.
    between = handler[guard:clear]
    assert re.search(r"if\s*\(uploadFailed\)[^}]*\breturn\b", between, re.S), (
        "the failure guard must return without sending the message"
    )


# --- the picker and the server must agree ---------------------------------

def test_the_picker_offers_what_the_server_accepts():
    """A file picker that hides an accepted type is a trap.

    The operator is told "unsupported content type" for a type the
    server would have taken, because the picker never offered it.
    """
    offered = _pickers_accept()
    accepted = _allowed_mimes()
    missing = {m for m in accepted if m not in offered}
    assert not missing, (
        "the file picker does not offer every type the server accepts: "
        f"{sorted(missing)}"
    )


def test_the_server_accepts_a_plain_text_document():
    """A markdown or text file is a document, and it must be attachable.

    It is the type an operator reaches for when handing an agent
    something to read, and it was refused: the uploads were lost
    silently because of it.
    """
    accepted = _allowed_mimes()
    assert "text/markdown" in accepted, (
        "a markdown document must be attachable"
    )
    assert "text/plain" in accepted, (
        "a plain-text document must be attachable"
    )


def test_the_server_still_refuses_an_executable_type():
    """Widening the list must not widen it into a hole.

    SVG is a script payload and stays out; the served copy of a
    text-ish file is forced to a download, so a document cannot
    execute in the browser either.
    """
    accepted = _allowed_mimes()
    assert "image/svg+xml" not in accepted, (
        "svg is a script payload and must not be accepted"
    )
    # A served text file is a download, not a document that runs.
    assert "as_attachment=not is_image_ext" in API_PY, (
        "a served attachment must not render inline"
    )
