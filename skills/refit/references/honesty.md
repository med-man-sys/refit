# Honest UI: rules for pages that show live or uncertain data

Dashboards, status pages and admin tools lie most often by **looking fine when they do not know**. These rules came
out of real audits. Put the ones that apply into decisions.md, and turn each into a gate assertion.

1. **Unknown is never green.** A value that could not be read gets its own look (for example a grey "?"), never the
   ok look. An unknown never downgrades a known critical.
2. **Three different absences, three different words:**
   - the read failed: "no reading";
   - the value was never measured: "no data";
   - the span was never recorded: "not recorded".

   Use one wording everywhere.
3. **Never invent a value.** Show an example value from a mockup only when the real data has it. A number that would
   have to come from memory after a failed read is not printed as a reading.
4. **Stale data says so.** Keep the last good value and show it in a stale look with its age, so it is not taken
   for fresh. Each panel dates what it draws: its age stamp shows the age of the oldest part the panel reads.
5. **One fact, one number, one level.** A number that appears in two places is the same number with the same mark in
   both, and it is the reading itself, not a sample from a chart.
6. **State is shape plus word, never colour alone.** For example: filled square ok, triangle warning, cross
   critical, "?" unknown, hollow for "known to exist, nothing more".
7. **Numbers add up.** "12 checked · 11 up · 1 down" adds up to the rows shown, on every fixture.
8. **The all-clear is earned.** "All clear" appears only when every part was read and nothing is wrong.
   Otherwise the page says what it could not check, for example "all clear, except 2 parts not read".
9. **No guessing about causes.** Do not explain why a service is down unless the data says so. A fix hint points to
   where the fix lives ("fix: the X repo"), never to a command that starts or stops something.
10. **A read-only tool stays read-only.** No buttons that change state, and no copyable commands that do. That is
    the line between a dashboard and a remote control.
11. **A failure to save is said out loud**, for example "not saved: storage full" in warning ink. Never fail
    silently.
12. **Nothing destructive on one key.** Reset, clear and delete are never preselected, never the default of Enter,
    and are locked while something runs or is paused.
13. **Rollback-safe storage.** A new storage format must still read correctly on the previous version of the page,
    or the owner loses data on the way back.
