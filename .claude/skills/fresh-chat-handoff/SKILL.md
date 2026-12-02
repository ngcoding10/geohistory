---
name: "fresh-chat-handoff"
description: "Use when the user says handoff, new chat or wrap this up, or when a chat has grown long, to write a compact summary for continuing in a new conversation."
---

# Fresh chat handoff

Every message in a long chat reprocesses the whole history, and long chats that trigger automatic context management cost more. A clean restart with a tight summary keeps quality and cuts cost.

Write one copy-paste block the user can send as the first message of a new chat. Keep it under 300 words unless the project truly needs more. Include only:

1. Goal: what we are making and for whom (class, teacher, deadline if stated).
2. Decisions made, in the user's own words where possible. Mark anything Claude proposed that the user did not confirm as "proposed, not confirmed".
3. Constraints: format, style rules, citation style, length limits.
4. Current state: what is finished, with links or file names for any artifacts or files.
5. Next step: the single next thing to do.
6. Open questions.

Leave out back-and-forth history, rejected drafts, explanations already understood, and anything re-findable from a linked artifact.

Before finishing, check the block against the conversation. Every decision and constraint that would change the next output must be in it. If something is ambiguous, ask the user rather than guessing.

End the reply with one line: "Paste this into a new chat to continue."