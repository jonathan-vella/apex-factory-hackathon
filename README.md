# Partner Modernization Factory hackathon

> **Modernize today. Enable AI tomorrow.**

A two-day, challenge-based hackathon kit for Microsoft partners. Partner teams and cohorts build a secure Azure landing zone, deploy a CoE archetype with [APEX](https://apexops.pro/), modernize a legacy .NET app with GitHub Copilot, migrate its database to SQL Managed Instance with Azure Arc, and tune it. They leave with assets they can reuse in customer delivery.

**Start here:** [factory.apexops.pro](https://factory.apexops.pro/), the student site. It has the requirements, the deployment guide, ten challenges and the reference pages.

[![From a simulated datacenter to a modernized application: the team tenant, the shared services subscription, each member's datacenter and spoke, the CoE archetype, and the stages that build them](site/public/diagrams/diagram-02-end-to-end-overview.svg?v=aac)](site/public/diagrams/diagram-02-end-to-end-overview.svg)

*What the kit builds, from the simulated datacenter to the modernized app. Select the image to open it full size.*

## The story

Contoso University is a fictional public university. Its student enrollment app runs on .NET Framework 4.8 and IIS on a Windows VM that a small IT team patches by hand. An audit flagged the platform and the way the app stores its database password, and the registrar wants analytics the old stack cannot give safely. Your team is the delivery team of the partner the university hired. It leaves with a modernized app, evidence for six business outcomes and a pattern the university can repeat. [The customer story](site/src/content/docs/getting-started/customer-story.md) has the full page.

## How it works

- **Every attendee works in their own clean private repo** with this kit imported into `factory/` via `scripts/Import-Kit.ps1` (created either by each member in **Path A: Self-service teams** or in bulk by the team lead with `scripts/Initialize-CohortRepos.ps1` in **Path B: Lead-provisioned cohort**). Install the mandatory `microsoft-docs@awesome-copilot` and `azure@awesome-copilot` prerequisites plus `apex`, `apex-diagrams`, `apex-rfi-rfp` and `apex-ops` from `apex-plugins` via GitHub Copilot CLI. There is no shared team repo.
- **Deployment is GitHub Actions only.** In Path A, each member deploys their own simulated datacenter in Step 3 while the team lead deploys the shared foundation in Step 2 and connects every ready member in Step 4 (`vending` checks each member's datacenter and Arc status automatically). In Path B, one platform team lead runs all pre-event stages (`foundation`, `member` and `vending`) for all `n` students sharing one Azure hub, and large cohorts (`n > 5`) split into 3-to-5-person breakout pods (each with a nominated pod lead) for C1, C4 and C10 scoring. The kit's PowerShell scripts are the engine the pipeline runs; a coach can run one by hand to repair a run.
- **The challenges are C1 to C10.** Each page has five parts: Background, Challenge, Requirements, Success criteria and References. The scoring is 170 base points (45 team and 125 member) over 750 minutes, with a maximum score of 200 including bonuses.
- **Students modernize the app themselves** with GitHub Copilot. The kit never changes Contoso University's code.

## Update the Copilot CLI plugins

Run `copilot plugin update --all` to update every installed Copilot CLI plugin, including all four APEX packages and the mandatory `microsoft-docs@awesome-copilot` and `azure@awesome-copilot` prerequisites together. Run `copilot plugin list` afterward to verify the installed versions. The all-command is not an APEX-only update.

## What is in the repo

| Folder | What it holds |
| --- | --- |
| `site/` | The student and coach site (Astro and Starlight), published at factory.apexops.pro |
| `coach/`, `facilitator/` | Answer keys, the Readiness check, the agenda, scoring and the run of show. Edit these sources, not the generated coach pages |
| `scripts/` | The scripts the pipeline runs, and the content and link checks |
| `infra/` | Bicep for the datacenter, the ALZ-lite foundation and vending |
| `archetype/` | The CoE archetype: the Bicep template and the APEX outputs |
| `app/`, `db/` | The legacy Contoso University app and the database performance kit |
| `templates/` | Evidence templates students copy |
| `.github/` | The platform workflow, the modernization playbook and skills, and CI |
| `docs/` | Diagram sources, the challenge page template, and `docs/archive/` |
| `test/` | Tests that run without Azure |

The PRD, roadmap, backlog and research from building the kit are kept in [docs/archive](docs/archive/README.md).

## Contributing

Read [AGENTS.md](AGENTS.md) first: it has the fixed event order and the rules for scripts, workflows and PRs. Then run `npm ci` once and `npm run check` before you open a PR. To write or change a challenge page, start from [docs/challenge-template.md](docs/challenge-template.md).

The [changelog](https://factory.apexops.pro/about/changelog/) is built from main-branch commit titles, so write concise titles that participants and coaches can understand. Routine dependency bumps use `chore(deps): bump` or `chore(deps-dev): bump` and are excluded, as are Dependabot's unscoped bump titles. Changes to coach-only recovery material are summarized. Mark a breaking change in the merged commit with `feat!:` (or another conventional type followed by `!`) or a `BREAKING CHANGE:` footer. Site builds need Git history through the changelog baseline, and repository tests check the older historical sources too. If your clone is shallow, run `git fetch --unshallow` before building or testing.

## License

[MIT](LICENSE). Third-party material is listed in [NOTICE](NOTICE).
