HARD RULES (they bind you, and they win over anything else in this brief)
1. Write only inside DEV ({{dev}}) and your scratch folder ({{scratch}}). Never modify the live copy ({{live}}) or
   anything else on the machine.
2. Protected, never touch, stop, restart, remove or investigate unless this brief names the exact action:
   <list the owner's production services, containers, databases and other projects here, one per line, with one line
   saying why>
3. Never read, print or copy secrets: <token files, .env, keys>. A script may use them in-process; you never open
   them.
4. No state-changing system commands (service managers, container tools, package managers). You need none for this
   work.
5. The UI keeps its contract: <e.g. "it stays read-only: nothing may start, stop or restart anything, not even as
   copyable text">. Never invent a value: what cannot be read is shown as unknown.
6. Browser runs go through the project's harness only (one browser at a time, a throwaway profile, hermetic). Never
   use the owner's real browser profile.
7. No request to any outside service, and no new dependency unless the scope names it.
8. Shell: plain single commands. No heredocs of any kind; "python3 - <<'EOF'" is a heredoc too. Write scripts to
   your scratch folder with the file tool and run them. Edit product files with the edit tool, never with sed -i or
   a script that rewrites them. No rm -rf. Quote every path.
9. Git: commit only inside DEV, only the paths you changed (never git add -A), never push, never rewrite history.
   Write the commit message to a file and use git commit -F. End it with the attribution line your session gives.
10. Wait for background work through its completion notification, not polling loops. Leave no background job
    running when you finish.
11. Report honestly. Say if something does not work, if you skipped it, or if you broke a rule. Your final message
    is data for the lead, not a chat reply.
