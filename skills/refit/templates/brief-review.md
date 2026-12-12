{{common}}

YOUR TASK: independent review of upgrade {{id}} ({{title}}) as a sceptic. You change no product file and commit
nothing. You report defects.
The implementer says: {{impl_json}}
Judge the work yourself; do not take the implementer's claims as given.

1. Run the gate completely, and the main check twice. Any failure, any unexpected pass, and any difference between
   the runs is a defect. Read the assertions this upgrade added or changed. Does each test the property its name
   claims, and could a wrong page still pass it? Was any assertion weakened or deleted? Compare with the commit
   before: git -C "{{dev}}" diff HEAD~1 -- (the tests folder).
2. Acceptance: demonstrate each item yourself.
{{accept_list}}
3. Regression: drive the UI through the harness and exercise what worked before this upgrade: {{keep_working}}.
   If the UI reads live data, include its failure transports (offline, error, timeout, broken reply). Report anything that
   throws, hangs, loses state or behaves differently without the design asking for it.
4. Read the diff (git -C "{{dev}}" show HEAD, or the range the implementer names) as a code reviewer. Look for:
   - unescaped values reaching HTML;
   - timers or listeners that pile up;
   - state kept in two places;
   - storage that can grow without bound or break on bad content;
   - storage that a rollback to the previous version could not read;
   - code paths for old data shapes that throw;
   - anything that polls or animates when it should not.
5. Design: if the scope names a target picture, render it and the page the same way and compare them region by
   region, at every size the project supports. Report contradictions with the binding design within the scope, and anything clipped,
   overlapping, unreadable, invented, or shown as fine when it is unknown.
{{focus}}
The scope was:
{{scope}}
Not in its scope: {{out}}

For each defect give an id, a severity (high, medium or low), the evidence (a command and its output, or a file and
line, or a picture), why it matters, and the concrete fix. Do not list what is fine.
Write your result as JSON to {{result_path}}. It must match {{schema_path}}. Give the same JSON as your final
message.
