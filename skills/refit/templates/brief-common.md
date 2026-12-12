PROJECT
{{project_intro}}

PATHS (quote every path; it may contain spaces)
DEV       = {{dev}}        the development clone. The only place you write besides SCRATCH.
LIVE      = {{live}}       the installed copy. Off limits: the lead installs verified work.
DECISIONS = {{decisions}}  the BINDING design: rulings R.. and build rulings B.. win over everything, including the mockups.
REPORT    = {{report}}     the audit report and the mockups (static pictures, the visual target).
FINDINGS  = {{findings_file}}  the verified findings of the audit.
SCRATCH   = {{scratch}}    your temporary files (make your own sub-folder).

{{guardrails}}

ARCHITECTURE AND CONVENTIONS (binding, so every upgrade builds the same product)
{{architecture}}

THE GATE (every command must exit 0 before you commit, and again after every fix)
{{gate_text}}
 - Never weaken an assertion to make it pass. An expected failure may only be removed by making it pass.
 - Every new assertion gets self-test cases that include a wrong page which must fail, and you must have seen it
   fail on the code as it was before your change.
 - While you work, run only the checks you touch. Run the whole gate with `--check-only` before you commit; the lead reruns it on the clean commit.
{{common_after}}
