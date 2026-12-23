# Writing annotations and outcomes

Notes on images and outcome sentences are read by reviewers who haven't read
the code and may not have read the test plan. Write each one as a short,
complete sentence that says who does what and what they see.

- Good: "After signing in, they're back on the page they first opened."
- Good: "Clicking Sign out shows "Signing out…" until the session ends, then
  the page reloads to the sign-in form."
- Bad: "Back lands on /products, not Loading…". It's a fragment, it names an
  internal state, and it only makes sense if you already know the bug.
  Better: "Pressing Back returns to the product list instead of a page stuck
  loading."

Keep notes to one or two lines on the image. Name a route or URL only when it
is the point, as with `return_to`. No "NEW:" prefix, no step numbers in the
note (the outcome line carries them), and no component or test-id names.
Outcome sentences follow the same style and can run slightly longer. No em
dashes, few parentheses.

Clip frame notes (`annotate.frame_notes`) get 10 words or fewer, not counting
the frame number. annotate.py times each frame from its note's length, so
longer notes make the clip drag, and it warns about them. "1. Opens
the store with an expired session." reads in one glance; "1. A customer whose
session has expired on the server but not in the browser opens the store." doesn't.

The rest of the ledger is for your verdicts, not for the report, except that
observed items show up in the collapsed row for steps without screenshots. `how` notes and reviewer `notes` show up in the
collapsed row, one short line each, only for real substitutes, what the run
did not exercise, and unrelated artifacts visible in screenshots, like a
dev-tools badge. Environment faults, reruns and setup mistakes go in chat.
