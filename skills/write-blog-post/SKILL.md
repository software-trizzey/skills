---
name: write-blog-post
description: Write a blog post for the local Next.js site at ~/Projects/site by scanning recent git history across ~/Projects repos, then draft or publish an MDX post in the existing voice. Supports post types like dev-update, builders-note, and build-story.
metadata:
  blog_repo: ~/Projects/site
  github_profile: https://github.com/software-trizzey
  posts_dir: app/posts
  post_file: page.mdx
  permalink_format: /posts/:slug
  supported_post_types:
    - dev-update
    - builders-note
    - build-story
---

# Write a Blog Post

Use this skill when the user asks to write, draft, or publish a blog post, dev log, project update, recap, builders note, or build story for the local site repo at `~/Projects/site`.

## Preconditions

- `~/Projects/site` exists, is a git repo, and contains `app/posts/`.
- Project repos are under `~/Projects/`.
- `git`, `pnpm`, and Node are available.
- If the user asks to publish, ensure push access to `origin`.

## Post Type Selection

- Resolve `post_type` from user input.
- Supported values:
  - `dev-update` (default when not specified)
  - `builders-note`
  - `build-story`
- If user asks for a "builders note" explicitly, always choose `builders-note`.
- If user asks for a "build story", "why I built it", "learning journey", or "project narrative", choose `build-story`.

## Behavior Defaults

- If user says "draft" or does not explicitly ask to publish, create or update the post file only.
- If user explicitly asks to publish, run `pnpm build`, then commit and push after showing a short summary of what will be pushed.
- Never invent repository URLs; verify with `git remote get-url origin`.

## Workflow

1. Determine shared post details
   - Gather `slug`, `title`, and short `description`.
   - Target file path: `~/Projects/site/app/posts/<slug>/page.mdx`.
   - If file exists and user intent is update, edit in place.

2. Branch by `post_type`

   **A) `dev-update` path**
   - Prefer the site generator command:
     - `pnpm new:dev-update -- --slug <slug> --title "<title>" --description "<description>"`
   - For preview without writing, use:
     - `pnpm new:dev-update -- --slug <slug> --title "<title>" --description "<description>" --dry-run`
   - If the post already exists, edit it in place instead of regenerating.
   - Find latest post in `~/Projects/site/app/posts/**/page.mdx`.
   - Read it to infer tone and metadata shape.
   - Build source activity across `~/Projects/*/`:
     - skip `site`
     - keep remotes containing `software-trizzey` (case-insensitive)
     - collect commit count + notable `feat:`/`fix:` + recent tags
   - Choose focus:
     - prioritize user-specified project/theme
     - otherwise use highest meaningful activity repo
   - Draft post with concise sections and verified links.

   **B) `builders-note` path**
   - Prefer the site generator command:
     - `pnpm new:builders-note -- --slug <slug> --title "<title>" --description "<description>"`
   - For preview without writing, use:
     - `pnpm new:builders-note -- --slug <slug> --title "<title>" --description "<description>" --dry-run`
   - If the post already exists, edit it in place instead of regenerating.
   - Fill/update these sections exactly:
     - `## Problem`
     - `## Assumption`
     - `## Attempt`
     - `## Result`
     - `## Takeaway`
     - `## Next`
   - Keep content direct and experiential; avoid marketing tone.

   **C) `build-story` path**
   - Prefer the site generator command:
     - `pnpm new:build-story -- --slug <slug> --title "<title>" --description "<description>"`
   - For preview without writing, use:
     - `pnpm new:build-story -- --slug <slug> --title "<title>" --description "<description>" --dry-run`
   - If file already exists, edit it in place instead of regenerating.
   - For new posts, use `~/Projects/site/templates/build-story.mdx` as the scaffold shape.
   - Fill/update these sections:
     - Required:
       - `## Context`
       - `## MVP`
       - `## Iteration`
       - `## What Changed`
       - `## Current State`
       - `## Takeaways`
     - Optional:
       - `## Side Quest (Optional)`
       - `## Next Steps (Optional)`
   - Keep tone conversational, candid, and first-person.
   - Prefer concrete implementation details and tradeoffs over generic abstractions.
   - Avoid marketing voice, hype language, and over-polished copy.

3. Ensure final MDX shape
   - Keep `export const metadata = { ... }` near the top.
   - Ensure metadata includes `title`, `publishedAt`, `updatedAt`, `description`.
   - Ensure canonical path uses `${ROUTES.POSTS}/<slug>`.
   - Keep `<BackLink href="/posts" label="Back to writing" />` near the top.
   - Keep `<PrevNextNav slug="<slug>" />` at the end.

4. Validate
   - Confirm links reference real repos/remotes.
   - Confirm `publishedAt` and `updatedAt` are valid ISO 8601 strings.
   - Confirm MDX compiles in Next.js.
   - If publish was requested, run `pnpm build` in `~/Projects/site`.

5. Publish (only when requested)
   - Ensure `pnpm build` passed.
   - Stage post file(s).
   - Commit with: `Add post: <short title>`
   - Push to `origin main`.

## Command Patterns

```bash
# latest post
find ~/Projects/site/app/posts -name page.mdx -print | sort | tail -1

# activity scan (replace YYYY-MM-DD)
for d in ~/Projects/*/; do
  name=$(basename "$d")
  [ "$name" = "site" ] && continue
  remote=$(git -C "$d" remote get-url origin 2>/dev/null || true)
  echo "$remote" | grep -qi "software-trizzey" || continue
  echo "=== $name ==="
  git -C "$d" log --oneline --since="YYYY-MM-DD" | head -20
  git -C "$d" tag --sort=-v:refname | head -10
  git -C "$d" log --oneline --since="YYYY-MM-DD" | wc -l
done
```

```bash
# dev update scaffold via generator (replace values)
cd ~/Projects/site
pnpm new:dev-update -- --slug my-dev-update --title "My Dev Update" --description "One sentence summary."

# builders note scaffold via generator (replace values)
cd ~/Projects/site
pnpm new:builders-note -- --slug my-builders-note --title "My Builders Note" --description "One sentence summary."

# dry run preview (prints rendered MDX only)
pnpm new:dev-update -- --slug my-dev-update --title "My Dev Update" --description "One sentence summary." --dry-run
pnpm new:builders-note -- --slug my-builders-note --title "My Builders Note" --description "One sentence summary." --dry-run
pnpm new:build-story -- --slug my-build-story --title "My Build Story" --description "One sentence summary." --dry-run

# build story scaffold via generator (replace values)
pnpm new:build-story -- --slug my-build-story --title "My Build Story" --description "One sentence summary."
```

```bash
# publish flow (only when user asked to publish; replace SLUG)
cd ~/Projects/site
pnpm build
git add app/posts/SLUG/page.mdx
git commit -m "Add post: <short title>"
git push origin main
```

## Gotchas

- This site uses MDX metadata (`export const metadata`), not YAML front matter.
- Post route comes from folder slug: `app/posts/<slug>/page.mdx` -> `/posts/<slug>`.
- Keep metadata title and H1 aligned unless intentional.
- `PrevNextNav` uses index ordering from metadata dates; keep `publishedAt` accurate.
- Dev updates should keep the template section headers unless user explicitly asks for a custom structure.
- Builders notes should keep the six section headers exactly to preserve consistency.
- Build stories should keep the required narrative headers, but can include optional sections when they improve flow.
- Do not fabricate repo links; verify remotes first.
