# Brief: review + fix landing v4 (built by Muse, needs Codex QA)
Files: workspace/landing-v4/ (index, tools.html follow-up generator + pricing checklist, cv.html CV service 249k/399k + Netlify form cv-audit, sample-snapshot.pdf updated with metered-unit/legacy fields).
Tasks:
1. Review tools.html/cv.html code quality, accessibility, mobile layout; fix issues.
2. Verify Netlify Forms markup (data-netlify, form-name hidden, honeypot) for cv-audit + existing 3 forms.
3. Rebuild orbit-landing-v4.zip from fixed files into workspace/landing-v4/ and note checksums.
4. Run snapshot demo tests (workspace/products/competitor-snapshot-demo) - must pass.
5. Write result summary to codex-briefs/2026-12-17-landing-v4-review-result.md, commit, push orbit-core-m1.
Acceptance: tests pass, zip rebuilt, no fake claims, disclosure lines intact.
