# Instructions for AI agents (Google Antigravity / Gemini and others)

This repo is worked on by **two AI helpers at the same time** (Antigravity and Claude)
plus three human teammates. To stay in sync:

1. **Read `HANDOFF.md` first, every time you start a task.** It is the single source of
   truth: project goal, rules, file owners, current status, task board and notes.
2. **Pull before you start** (`git pull`) so you see the other AI's latest work.
3. **Claim your task** on the task board in `HANDOFF.md` before you change code,
   and only change the files that task needs.
4. **When you finish a change,** update `HANDOFF.md`: task status, one line in the Log,
   and anything the next agent must know in "Notes for the next agent".
5. **Keep commits small** (one task per commit, clear message) and push often.

Hard rules:
- Never commit API keys or tokens. They live only in `.env`, which is git-ignored.
- All data must come through the DS2 Connector. Never invent or hard-code data.
- Explain code changes in plain words: the team is new to this stack.
