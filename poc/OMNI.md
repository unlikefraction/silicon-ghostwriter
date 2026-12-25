# silicon-omni: what we need from it

Source: `../../silicon-omni` (v0.10.3, installed in `.venv`). The three providers it drives
(Claude Code, Codex, Antigravity) are installed and signed in on this machine.

## Calling an agent

`omni_ask.ask(prompt, system=..., model=..., session=...)` returns the reply text.

```python
from omni_ask import ask
ask("…idea…", system=open("nodes/structure.md").read(), model="writing")
```

Under the hood: `Inference.load_or_create_session(id)` → `chat.model(...)` →
`chat.system_prompt(...)` → `chat.start()` → `chat.send(...)` → collect `Event.TEXT`
until `Event.END`.

## Choosing the model

- **A word:** `model="writing"` currently resolves to `claude-sonnet-5-5` at max effort,
  falling back to `gpt-6.1-sol`, then `gemini-4-argon-high`. Other words: `fast`, `code`,
  `design`, `research`, `cost`, `general`. `omni best writing --json` shows the current pick.
- **A number:** `chat.model(intelligence=0..10)`.
- **An exact model:** `chat.model(model="claude-opus-5-5", provider="claude-code-cli")`.

## What matters for nodes

- **Every chat starts clean.** No CLAUDE.md, no memory files, no MCP, no subagents.
  A node's behaviour comes only from what we pass it, so runs are reproducible.
- **Node memory can live in two places:**
  1. Files we inject into the system prompt or message (explicit and diffable).
  2. A named, persistent session. `ask(..., session="node-voice")` keeps the
     conversation in `~/.omni/sessions/node-voice.jsonl`, so it survives restarts.
     When the context fills, the session is compacted or reseeded automatically. Tested:
     a second call remembered the first.
- **Settings apply at the next turn boundary.** Never mid-turn.
- **Agents have tools.** They can read files in the session's `cwd`, which is pinned
  when the session is created; pass `cwd=` to change it. A node can be pointed at a
  folder of writing samples instead of having them pasted in.
- **Provider failover is automatic.** If one vendor rate-limits or loses auth, the same
  conversation continues on another vendor's model.
- **Speed:** about 5s for a trivial reply on `fast` and about 10s on `writing`.
