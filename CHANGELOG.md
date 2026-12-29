# Changelog

## 3.0.0

**Switch your AI. Keep your team.**

- Track work across tools with separate project, context, task, execution, host, session and turn identities. Resume a paused assignment or link a change to a previous delivery.
- Choose between direct work, continuation, a compact brief or isolated delegation. The host decides which native capabilities are available.
- Record checks, blockers and explicit feedback separately. Independent executions close their own handoffs. Replaying an execution does not repeat its effects.
- Review existing code, rules, stack changes and role conflicts during onboarding. Import selected historical summaries only with consent.
- Inspect tasks, sessions, decisions and handoffs on the pixel stage. See why a memory appeared, correct it and track actual adoption.
- Check runtime versions with `doctor`. Project data stays local. Core commands use Python and SQLite.

**Upgrade**  Schema 3 is incompatible with the 2.4.2 writer. Stop older runtimes and dashboards first. Use `preflight` and save a full backup before opening a project. The automatic SQLite snapshot excludes role cards, configuration and skills. See [migration](docs/DATA.md), [host coverage](docs/compatibility.md) and [acceptance results](docs/ACCEPTANCE.md).

**Behavior changes**  Ambiguous handoffs require an explicit ID. An open assignment must be paused before reassignment. New role cards keep session IDs in SQLite. Persona exports omit project prose and only include eligible portable methods and preferences. Check older tracked cards for personal information before sharing.

## 2.4.2

Previous database and plugin baseline. Used by the migration and rollback fixture.
