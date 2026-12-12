# First external tester round

Target: 3–5 people trying **Refit 1.4.0** for the first time. Start with the CLI and the bundled
fictional fixtures; Claude Code and a model subscription are optional. Allow about ten minutes after
setup; downloading and installing the browser may take longer.

## Invitation to copy

> Could you try Refit, a tool I've been working on for checking and improving existing web UIs?
>
> For this first trial, its CLI captures screenshots and produces a local HTML report without changing
> your page or making model calls. The bundled examples use fictional data, so you don't need to share
> your own application.
>
> Follow the [first-run guide](https://github.com/med-man-sys/refit/blob/main/docs/first-run.md)
> using [version 1.4.0](https://github.com/med-man-sys/refit/releases/tag/v1.4.0).
> It takes roughly ten minutes after setup. If something fails, stopping there and telling us where
> is useful feedback too.
>
> Please submit the [short feedback form](https://github.com/med-man-sys/refit/issues/new?template=first_run.md):
> what worked, what was confusing, and whether the report helped you understand a finding.
> The issue is public; share only material you are comfortable publishing. A text-only response is enough.

This is prepared invitation text. Publishing this page does not mean invitations have been sent.

## Same small task for everyone

1. Follow the first-run guide from the public release ZIP. Record your environment and approximate
   time to the first report, separating download/setup time where possible.
2. Run both bundled fixtures. Record their actual exit codes, including any setup failure.
3. Open both HTML reports. Find a screenshot at phone width and one finding's evidence. Explain in
   your own words what the corrected fixture's result tells you, and what still needs checking.
4. Submit the feedback form even if you stopped early. Note whether you worked independently or
   needed help, and the first step where help was needed.

Trying your own UI or the Claude Code plugin is optional. The first round does not ask testers to
repair a page or install changes into a live application. Linux has internal verification; macOS and
WSL results would add coverage but must be recorded separately, not counted as already supported by tests.
Native Windows is outside this round's documented browser-harness setup.

## Record and triage responses

As of 2026-12-12, no external responses have been collected. A repository issue search found none.
The earlier supervised trial is internal evidence and is excluded from this round's count.

Record one row per actual tester response. Use the public issue number rather than copying contact
information. If someone replies privately, keep their response private and obtain consent before
publishing an attributed summary.

| Response | Version / OS | Independent or assisted | First report / setup time | Fixture exit codes | Report understood? | Blocker or confusion | Follow-up |
| --- | --- | --- | --- | --- | --- | --- | --- |

For each problem, preserve the reported command, expected and observed behavior, and a shareable
reproduction where available. Mark the follow-up as needs information, reproduced, fixed, or deferred
with a reason. A report of success is still useful; do not fill missing answers by inference.

Review after three independent responses, or sooner if a setup blocker appears. Fix reproducible
failures in the documented path before adding features. If two people misunderstand the same instruction
or result, clarify it and ask a subsequent tester to try the revised wording. Record assisted runs too,
but keep them distinct from independent first runs.

The decision after this round is whether to improve setup/report wording, fix a specific defect, or
proceed to a broader trial. Three to five responses do not establish a general success rate. Keep
splitting Refit Check into a separate package and launching other candidate plugins deferred until
this evidence gives a concrete reason to do so.
