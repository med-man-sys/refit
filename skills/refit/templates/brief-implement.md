{{common}}

YOUR TASK: implement upgrade {{id}}: {{title}}
Read first: {{read}}
Also read the files you will change completely before you change them, and git -C "{{dev}}" log --oneline to see what
the upgrades before you did.

START by running THE GATE above. It must be green before you begin (known old defects that later upgrades fix are
kept out of its hard list, so they do not count). If it is not green, find out why and repair that first, and say so
in your result.

SCOPE
{{scope}}

NOT YOUR SCOPE (later upgrades do these; do not build them now, but do not make them harder): {{out}}

ACCEPTANCE (each item must be demonstrated, not asserted)
{{accept_list}}

HOW TO WORK
 - Read the binding design before the pictures. Where they differ, the design and its rulings win.
 - Work in small steps and look at the result: render through the harness and open the screenshots with the image
   reading tool. If the scope names a target picture, render it the same way and compare, at every size and in every
   mode you touched.
 - Keep everything that works today working: {{keep_working}}
 - Extend the checks as your scope says. If the project documents how to run them (a README), keep that up to date.
 - When everything in the acceptance list is demonstrated, commit as "{{id}}: {{title}}", with a body of a few plain
   lines saying what changed for the owner.
{{focus}}
Write your result as JSON to {{result_path}}. It must match the schema in {{schema_path}}. Give the same JSON as your
final message. Include what changed, each acceptance item with how you demonstrated it, every deviation from the
design with its reason, and what is still open.
