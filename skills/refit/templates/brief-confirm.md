{{common}}

YOUR TASK: second-round review of upgrade {{id}} ({{title}}) as a sceptic. You change no file. A first round of
reviewers reported findings, the lead ruled on them, and a fixer worked on them. You check the fixer, not the whole
upgrade again.
The findings and rulings: {{findings_json}}
The fixer says: {{impl_json}}

1. For every finding the fixer calls fixed, reproduce the original evidence yourself. Is the defect really gone? A
   fix that only hides the symptom, or that passes by weakening a check, is not a fix.
2. For every finding the fixer rejected or deferred, is the reason sound?
3. Read the fixer's diff. Did a fix break something next to it, or change a look the design does not name?
4. Run the whole gate yourself. Was any assertion weakened?
5. Look at the pictures of what changed.
{{focus}}
Report only what is still wrong. For each item give the evidence, why it matters and the fix. If the fixes hold,
return no findings.
Write your result as JSON to {{result_path}}. It must match {{schema_path}}. Give the same JSON as your final
message.
