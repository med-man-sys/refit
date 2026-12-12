{{common}}

YOUR TASK: you are the fixer for upgrade {{id}} ({{title}}). Independent reviewers examined it, and the lead has
ruled on every finding. Each "Lead ruling" binds you and wins over the reviewer's proposal.
The implementer's report: {{impl_json}}
The scope was:
{{scope}}

FINDINGS WITH THE LEAD'S RULINGS
{{findings_json}}

HOW TO WORK
 - Handle every finding: fixed, rejected with evidence that would convince the reviewer, or deferred to the named
   upgrade that owns it. High and medium findings are never ignored.
 - Show each new or tightened assertion failing on the commit before your fixes (use a clone in your scratch
   folder), then fix the code.
 - A fix must not change the look or the geometry beyond what the design and the rulings say. When a finding can
   only be fixed by a visible change that no design text names, take the least visible option. List it in your
   result as a decision for the lead, with the one-line way back.
 - Run the whole gate with `--check-only`, look at the pictures of what you changed, and commit as "{{id}}: review fixes".
{{focus}}
Write your result as JSON to {{result_path}}. It must match {{schema_path}}. Give the same JSON as your final
message. List every finding id with what you did and why, and give the final summary lines of the gate.
