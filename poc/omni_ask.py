"""Ask a silicon-omni agent one thing and get its reply back as a string.

    from omni_ask import ask
    ask("rewrite this in my voice: ...", system=node_instructions, model="writing")

Pass `session` to keep a named conversation alive between calls (a node that
remembers what it has seen); leave it out for a throwaway one.
"""

import threading
import uuid

from omni import Event, Inference


def ask(prompt, *, system=None, model="writing", provider=None, effort="", session=None, cwd=None, timeout=900):
    """`model` is an omni key ("writing") unless `provider` is given; then it is the exact model."""
    chat = Inference.load_or_create_session(session or f"gw-{uuid.uuid4().hex[:8]}")
    if provider:
        chat.model(model=model, provider=provider, effort=effort)
    else:
        chat.model(model)
    if system:
        chat.system_prompt(system)
    if cwd:
        chat.cwd(str(cwd))

    replies, errors, done = [], [], threading.Event()

    @chat.on_event
    def collect(event):
        if event.type == Event.TEXT:
            replies.append(event.text)
        elif event.type == Event.ERROR:
            errors.append(f"{event.kind}: {event.error}")
        elif event.type == Event.END:
            done.set()

    chat.start(since=-1)
    chat.send(prompt)
    finished = done.wait(timeout)
    if session:
        chat.detach()  # stays warm and resumable under the same id
    else:
        chat.stop()

    if not finished:
        raise TimeoutError(f"no reply within {timeout}s")
    if not replies and errors:
        raise RuntimeError("; ".join(errors))
    return replies[-1] if replies else ""
