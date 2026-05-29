---
name: update-readme
description: Review recent session changes and update README.md to reflect any major new features, architecture changes, or capabilities added during this session.
---

You are updating the project README.md for the ATS (Applicant Tracking System) app at `d:\ATS`.

## Steps

1. **Read the current README** at `d:\ATS\README.md` to understand what is already documented.

2. **Review key source files** to identify what exists in the codebase today:
   - `d:\ATS\frontend\src\app\services\theme.ts` — theming/accent system
   - `d:\ATS\frontend\src\app\pages\job-postings\job-postings.ts` — job postings features
   - `d:\ATS\frontend\src\app\pages\job-postings\job-postings.html` — job postings UI
   - `d:\ATS\frontend\src\app\pages\applications\applications.ts` — applications page
   - `d:\ATS\frontend\src\app\pages\dashboard\dashboard.ts` — dashboard
   - `d:\ATS\frontend\src\app\layout\topbar\topbar.ts` — topbar with theme toggle
   - `d:\ATS\frontend\src\app\layout\sidebar\sidebar.html` — sidebar nav
   - `d:\ATS\frontend\src\styles.css` — global styles and CSS vars
   - `d:\ATS\frontend\src\app\app.routes.ts` — routes / pages

3. **Compare** what the README says against what the code actually does. Look for:
   - New features not mentioned (e.g. light/dark mode, accent color themes, source grouping in table view, collapsible source groups, multi-select source filter, sync button, profile picture upload)
   - Outdated descriptions that no longer match the code
   - Missing setup or run instructions
   - Missing tech stack entries

4. **Update README.md** only for sections where there is a real gap. Do not pad with filler — only add what is genuinely missing or wrong. Keep the existing tone and structure.

5. **Report back** with a brief summary of what was changed and why.
