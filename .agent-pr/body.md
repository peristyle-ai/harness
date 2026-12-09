The chat client uploaded each pending file and, on failure, did this:

    } catch (e) { console.error('upload failed', e); }

and then carried on.  The message was sent with the text and whatever
attachments had succeeded; the refused file was gone, and the operator
was told nothing.

That is the worst failure an attachment can have.  The operator picks
a document, the server refuses it with a 415 and a list of the types
it accepts, and the client throws that list into the console where
nobody reads it.  The message goes out looking complete.  The agent
is handed a conversation with no file in it.

It is not hypothetical.  This repository's own chat has lost two
uploads this way, both markdown files, both on a turn where the
operator was handing the agent something to read.

Two fixes:

  1. The client must NOT send the message when an upload failed.  It
     names the refused file and the reason, keeps the files pending
     so the operator can send them again, and stops.  A message that
     arrives without its attachment is worse than one that does not
     arrive.

  2. The server accepts a plain-text document (`text/markdown` and
     `text/plain`), and the file picker offers exactly what the
     server accepts.  A markdown file is what an operator reaches for
     when handing an agent something to read.

SVG is still refused: it is a script payload.  A served text file is
forced to a download, so a document cannot execute in the browser
either.

`app/static/sw.js` -- the cache name moves to `harness-v16`, because
the service worker is cache-first and a changed static bundle that
keeps its cache name never reaches an installed page.

`tests/test_upload_failure_is_visible.py` -- 6 cases, 5 of which fail
against the old code.
