# Short path — a small code change

Only for the "Short path" class from `SKILL.md`. `pilot.py`, `.pilot/`, the dashboard, the launch prompt and the
Requirements / Plan / Acceptance gates are not used here. The user's word is needed once — for the merge.

1. **Requirements.** Write the brief down as `R-1…R-n` in the PR description. Anything not in the brief is a line
   marked "proposal"; it does not go into code without the user's word.
2. **Branch and change.** A branch from the main branch following the repository rules. Read only the affected files
   and their direct neighbours. Repository rules (PR-only, UI standard, UI languages) outrank this skill.
3. **Check.** The tests and the build the repository requires; a test for the changed behaviour if the affected area
   already has tests. A screenshot — one, and only for a visible UI change.
4. **One PR, one review.** The PR description holds the table `R-n → what was done → how it was checked`. Review is
   one pass along the axes "standards" and "compliance with `R-n`" using the `review` role skill if there is one;
   no subagents. Fix the findings in the same PR.
5. **Merge** — only on the user's word. In the message: the PR link, the `R-n` table, what was not checked.
6. **Trace.** After the merge — one line in the changelog the repository keeps; delete the branch. If the repository
   rules require a check after rollout — one check of the affected scenario, the outcome in one line.

## Stop conditions

Stop, tell the user the reason in one line and switch to the full pilot if it turns out along the way that:

- a migration or a change to the database schema, access rights, policies or roles is needed;
- a server function, authorization or secrets change;
- more than one section is affected, or there are now more than five requirements;
- the review found an issue outside the affected files.
