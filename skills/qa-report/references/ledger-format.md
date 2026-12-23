# ledger.json

The run log the report is built from. Write each step as you go, so nothing
depends on memory at the end; add the `demo` list and the notes on images in
section 7. Paths are relative to the ledger's directory.

```json
{
  "viewport": [1280, 900],
  "demo": [
    {
      "steps": [1],
      "outcome": "Signed-out visitors land on sign-in, and the return path keeps the page they asked for.",
      "media": ["shots/01-redirect.png"]
    },
    {
      "steps": [8],
      "outcome": "When the session is no longer valid, the app returns to sign-in once and stops there.",
      "media": ["shots/08-loop.gif"]
    }
  ],
  "steps": [
    {
      "n": 1,
      "title": "Sign out and open /orders?status=open\nConfirm it lands on /login with return_to=/orders?status=open.",
      "status": "pass",
      "observed": ["Landed on /login?return_to=%2Forders%3Fstatus%3Dopen."],
      "shots": [
        {
          "file": "shots/01-redirect.png",
          "caption": "Sign-in page after redirect, with a message that they'll return to their orders.",
          "viewport": [1280, 900],
          "annotate": {"box": [24, 180, 420, 228], "note": "Signed-out visitors land on sign-in, and the return path keeps the page they asked for"}
        }
      ]
    },
    {
      "n": 7,
      "title": "Disable the test user with POST /api/users/42/disable\nConfirm it returns 200.",
      "status": "pass",
      "observed": ["`POST /api/users/42/disable` returned 200."]
    },
    {
      "n": 8,
      "title": "Reload the page as the disabled user\nConfirm the app goes to sign-in once and stops.",
      "status": "pass",
      "observed": ["One navigation to /login, then no further requests for 5 seconds."],
      "how": "Optional. How a step was driven when it used a substitute.",
      "shots": [
        {
          "file": "shots/08-loop.gif",
          "frames": ["shots/08a.png", "shots/08b.png", "shots/08c.png"],
          "frame_ms": 900,
          "annotate": {"frame_notes": ["1. Opens the store with an expired session", "2. Sent to sign-in once", "3. Stops here instead of looping"]}
        }
      ]
    }
  ],
  "notes": [
    {"lead": "The red \"1 Issue\" badge", "text": "is the framework's dev overlay counting an unrelated console warning."}
  ]
}
```

Top level:
- `viewport`: default `[innerWidth, innerHeight]` for shots that don't record
  their own.
- `demo`: the report, in order. `steps` labels the item ("Steps 4–5."),
  `outcome` is one sentence (see `references/annotation-style.md`), `media`
  lists shot files and is optional for outcomes with nothing to show. The
  annotated copy is used when it exists. List only steps that passed. Leave
  `demo` out when every step was skipped.
- `notes`: reviewer notes, one line each, shown in the collapsed row.

Steps, for your verdicts:
- `title`: the step text from the plan, verbatim.
- `status`: `pass`, `fail` or `skipped`. The builder refuses if any step is
  `fail`. `skipped` is only for steps the user chose to skip, and needs a `reason`.
- `observed`: short sentences answering the step's "Confirm" clauses, required
  for every pass. For a step without shots they appear in the collapsed row, so
  put raw output, HTML and @names in backticks. For a step with shots they stay
  in the ledger, and the annotation carries the visible claim.
- `how`: a substitute, shown in the collapsed row.
- `shots`: optional for steps with no screen of their own.

Shots:
- `file`, `caption` (used in the collapsed row), `alt` (defaults to the caption).
- `viewport`: `[innerWidth, innerHeight]` at capture time.
- `capture`: `"viewport"` (default), or `"window"` for a capture that includes
  the browser toolbar above the page.
- `annotate.box`: `[left, top, right, bottom]` in CSS pixels from the
  element's bounding box, measured from the page's top-left corner. In a window
  capture the toolbar is above the page, so a box there has negative y values.
- `annotate.note`: the note. `annotate.note_at` ([x, y] CSS) and
  `annotate.plate` (true) override the automatic placement.
- `frames` + `frame_ms`: screenshots to turn into the GIF named by `file`.
  `frame_ms` only times frames without a note: annotated frames get reading
  time from their note's length, set by annotate.py.
  `annotate.frame_notes` gives each frame its own note, 10 words at most;
  `annotate.frame_boxes` gives each frame its own box when the page changes
  between frames.

At most 50 files are attached per report: every demo media file plus every
shot left for the collapsed row.
