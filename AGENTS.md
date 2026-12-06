# agents

this file describes the kinds of work an ai coding agent is expected to help with in the c-beam workspace. it is a statement of intent, not configuration: none of the roles below exists as an agent definition (there is no `.claude/agents/` directory), and no tool reads this file to create them. whichever agent works here takes on the role the task calls for.

the conventions every one of them follows are in `DEVELOPMENT.md`.

## roles

- **general** — everyday coding tasks, refactoring and development work.
- **django** — models, views, templates and django rest framework. both api surfaces, json-rpc and rest, stay available.
- **testing** — writing and maintaining tests; `pytest` from the repository root is the check before a commit.
- **documentation** — `README.md`, api docs and code comments, in the lowercase style `DEVELOPMENT.md` asks for.
- **security** — security analysis and secure coding. `DEBUG` being on and the json-rpc surface being open on the crew network are decisions, not oversights.
