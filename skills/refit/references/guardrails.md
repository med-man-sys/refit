# Guardrails for the lead and every agent

Refit runs agents for many hours on a real machine. These rules keep that safe. Copy
`templates/guardrails.md` to `refit/guardrails.md`, fill in the protected list with the owner, and paste it into
every brief. `render_brief.py` does this.

## Never, without the owner's explicit go for that specific action

- Touching anything on the protected list: production services or containers, databases, other people's projects,
  and system services. Do not stop, restart, remove or "clean up" them, even when a broad request seems to cover
  them. If the owner asks for a broad cleanup, list the protected items as excluded and say why.
- Reading, printing or copying secrets such as token files, .env files and keys. A script may use a token in-process;
  no agent reads it, and no saved result may contain it.
- Publishing or uploading anything: the report, screenshots, findings. They describe the owner's machine.
- Pushing to a remote, or rewriting history.
- Installing to the live copy. That is the lead's job, after the gate, and only for approved upgrades.

## Agents' working rules

- Write only in the DEV clone and the agent's own scratch folder.
- Edit product files with an edit tool, never with a script that rewrites them, and never with `sed -i`.
- No heredocs in the shell. Write scripts and commit messages to files, and use `git commit -F file`. Agents slip on
  this often, so say it explicitly in every brief.
- No recursive deletes (`rm -rf`).
- No state-changing system commands (`systemctl start/stop/restart`, `docker stop/rm`, package installs) unless the
  scope names one.
- Commit locally with named paths only, never `git add -A`, and end with the attribution line the session gives.
- Browser runs go through the project's harness, with one browser at a time, a throwaway profile, and never the
  owner's real profile.
- Leave no background job running at the end. Wait for background work through notifications, not polling loops.
- Report honestly: every skipped step, every rule slip, every claim that was not demonstrated.

## The lead's own rules

- Check every saved result for secrets before keeping it.
- Keep privacy in requests to outside services: do not send the owner's name, email, project or machine details.
- When an agent reports a rule slip, check the damage (`git status` everywhere it could reach), record it, and
  report it in the hand-over.
- Read the agents' "decisions for the lead" and make them. Do not let a visible change slip in unruled.
