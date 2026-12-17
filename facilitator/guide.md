# Facilitator guide

This guide is the run-of-show and decision reference for the event owner, coaches and team leads. The
attendee challenges (`C1`–`C10`) define the work.

## Roles

| Role | Owns |
|---|---|
| Event owner | Copy and brand the kit, set dates and region, confirm each team's roster and member indexes, confirm access and logistics, handle escalations, lock the roster, own cleanup and the final record |
| Coach | On duty during the two event days (not during pre-hackathon setup, where support is best-effort). Support the kickoff's full-ALZ slides or recording, give the live APEX demo, help with blockers and handover, join the C7 cutover decision, hand out and apply lifelines, trigger and reverse the curveballs |
| Tech lead | A technical presenter designated by the event owner from the event delivery team, which may be Microsoft, a partner or another third party. Gives the 08:30 Day 1 kickoff |
| Team lead (called the platform lead in the workflow and scripts) | A colleague nominated for the platform hub and the **first point of contact** for teammates during pre-hackathon setup and the event. Keeps `roster.json`, assigns member indexes (`n >= 1`, lead is `1`), deploys ALZ-lite once for the hub in Step 2 (T-7), books a Privileged Role Administrator for the Graph grant, vends each member subscription in Step 4 (T-1, where the pipeline checks each member's datacenter and Arc status automatically), and coordinates policy exemptions and shared network changes. In **Path B (Lead-provisioned cohort)**, also creates the student repos with `Initialize-CohortRepos.ps1` and runs the `member` and `teardown` stages across the cohort. Also a member on their own workload subscription |
| Pod lead (multi-pod cohorts, `n > 5`) | One colleague nominated in each 3-to-5-person breakout pod when more than five attendees share one Azure hub. Owns that pod's canonical copy of the C1, C4 and C10 team deliverables |
| Member | Complete setup (Path A pre-event Steps 1, 3 and 4, or Path B Day 1 Student onboarding) and the challenges on `vm-dev01`, review AI changes, and commit deliverables on `main` in their own repository |

## Timeline and gates

### T-30 to T-14: event owner

Attendees need the answers below before they can run preflight at T-14, so settle them first.

- Choose the event dates, setup path (**Path A: Self-service teams**, typically 3 to 5 members per hub, or **Path B: Lead-provisioned cohort**, `n` attendees sharing one hub), breakout-pod layout (for `n > 5` on one hub, group attendees into **3-to-5-person breakout pods**, each nominating a **pod lead** for C1, C4 and C10 collaboration), and region (`swedencentral`; `germanywestcentral` is the fallback).
- Plan one Entra tenant per platform hub, with one shared services subscription plus one workload subscription per member (`n + 1` subscriptions in total; for example, five members need six subscriptions). Every subscription must be paid and pass `Test-Preflight.ps1`; trial, Azure Pass and sponsorship subscriptions are not supported. Each member needs an unconditional Owner assignment on their workload subscription: preflight fails without it, and there is no Contributor fallback.
- Check Azure and GitHub scale thresholds when planning a large single-hub cohort (`n` members):
  - **Azure VNet peerings (`325` members / `650` hub peerings):** each member adds two hub peerings (`vnet-datacenter` and `vnet-spoke`), so one `vnet-hub` supports at most 325 members (start a second hub/tenant above 325).
  - **Azure Firewall policy (`90` rule collection groups):** `afwp-hub` supports up to 90 RCGs per firewall policy (above 90 members, group member rules or split across policies).
  - **Serial spoke vending (`60–70` members per 360-minute Actions job):** `vending` updates `afwp-hub` sequentially (about 4 to 5 minutes per member); for larger cohorts, dispatch in batches such as `-f stage=vending -f members=1-50`, `-f members=51-100`.
  - **GitHub Actions matrix (`256` jobs per stage):** `whatif`, `member` and `teardown` fan out one matrix job per member; above 256 members, run member batches (`-f members=1-250`, `-f members=251-300`) and finish team teardown with `-f stage=teardown -f members=none -f confirm-team-teardown=true -f include-management=true`.
- Make sure each hub's roster exists. The team lead keeps it, in a private place and never in this public kit or any repo or issue:

  | Name | GitHub handle | Team / Pod | Role | Member index | Workload subscription ID | Entra object ID | Budget email |
  |---|---|---|---|---|---|---|---|

  In Path A, each member shares the last four columns with the team lead privately at T-14 (reading them from `factory/.local/settings.json` and `az ad signed-in-user show --query id -o tsv` once preflight is green). In Path B, the event owner or team lead assigns subscriptions and indexes in `roster.json` and collects each student's GitHub username (plus Entra object ID and email if not already known).
- The team lead assigns each member a distinct positive whole-number index starting at `1` (the lead is `1`) and tells them before T-14. `Initialize-Settings.ps1` accepts any integer `n >= 1`, and attendees are told to wait for their assigned number rather than pick one. Indexes `1..255` use `10.10.n.0/24` (datacenter) and `10.20.n.0/24` (spoke); indexes `256+` use non-overlapping `/24` blocks in `10.128.0.0/10` (`10.(127 + floor(n/256)).(n%256).0/24`) and `10.192.0.0/10` (`10.(191 + floor(n/256)).(n%256).0/24`). Don't confuse the member index with the six-character suffix that `Initialize-Settings.ps1` generates for resource names.
- Each platform hub nominates one team lead. They need a shared services subscription and Owner at Tenant Root, which a Global Administrator grants after elevating access (see the [ALZ-lite guide](../site/src/content/docs/guides/alz-lite.mdx) and `infra/foundation/README.md`, "Permissions").
- Check GitHub repository creation and collaborator policies in the partner org. Each attendee works in one clean private repo of their own with `factory/` and `.apex/defaults.json` imported via `scripts/Import-Kit.ps1` (created by each member in Path A, or pre-created in bulk by the team lead with `scripts/Initialize-CohortRepos.ps1` in Path B, which stamps out repos from the pre-imported template and invites each student by GitHub username). Attendees install the mandatory `microsoft-docs@awesome-copilot` and `azure@awesome-copilot` prerequisites plus all four `apex-plugins` packages once via GitHub Copilot CLI. `/apex-adapt-archetype` requires `apex-ops`; diagrams use `apex-diagrams` with Mermaid fallback; pursuits use `apex-rfi-rfp`. Confirm outside-collaborator invitations or org memberships are permitted and no `main` ruleset blocks direct student evidence pushes. Evidence is not collected in a shared repo.
- Give coaches read access to each member's private repo, so they can review evidence. Attendees keep their evidence, and their C5 and C6 work, in their own repos.
- Assign GitHub Copilot seats and check that organization policy allows agent mode, MCP servers and the models used by the APEX agents. Copilot CLI is optional and is needed only for the playbook's CLI path.
- The team lead books a Privileged Role Administrator (or Global Administrator) for each team for T-7, right after deploying ALZ-lite. The role holder runs `scripts/Grant-SqlMiDirectoryRead.ps1` once per team (see `infra/foundation/README.md`, "Event prep: SQL MI directory identity"). It can't happen earlier, because ALZ-lite creates `id-sqlmi-directory`, and it must be done before C7. If the team lead cannot find a role holder, they escalate to the event owner. The grant is tenant-wide and read-only, and members can attach the identity to other resources during the event, so the tenant owner approves it first and names who deletes the identity afterwards (see [Accepted lab risks and adopter obligations](https://github.com/jonathan-vella/apex-factory-hackathon/blob/main/archetype/README.md#accepted-lab-risks-and-adopter-obligations)).
- Decide the SQL MI start/stop schedule. It runs Monday to Friday, 07:30 to 18:30, `W. Europe Standard Time`, and applies only after cutover removes the link. For another time zone or for event days outside that window, set `sqlMiScheduleTimeZoneId`, `sqlMiScheduleStartTime`, `sqlMiScheduleStopTime` or `sqlMiScheduleDays` (day names such as `'Monday'`) before attendees deploy. `archetype/infra/bicep/university/main.bicepparam` doesn't set them today, so they take the defaults in `main.bicep`: either change those defaults, or add for example `param sqlMiScheduleStartTime = '08:00'` to the `.bicepparam` file. Attendees import that folder with `Import-Archetype.ps1`, so make the change in your event copy and have them import from it (see "Pointing the scripts at an event copy" below). If they import from upstream, they get the upstream schedule, and each attendee has to make the same change in their own `infra/bicep/university` before `azd provision`. Tell coaches that after cutover the MI can be stopped outside that window.
- Decide who owns the APEX demo subscription and its cleanup (see the [APEX demo](../coach/apex-demo.md)). The event owner also supplies two or three full-ALZ slides or a short recording for the tech lead's 08:30 kickoff; no separate live ALZ demo is scheduled.
- Get the tenant owner's approval for the Owner-at-Tenant-Root pipeline identity (the team lead's pipeline holds Owner at Tenant Root while it exists). Name the person who runs `scripts/Remove-PlatformPipeline.ps1` after the teardown stage, and the date (see [platform pipeline](platform-pipeline.md), "Accepted risk").
- Use a dedicated non-production tenant and dedicated, empty subscriptions. ALZ-lite and vending turn off paid Defender for Cloud plans subscription-wide, so don't point them at subscriptions that hold other workloads.
- Confirm the team lead has booked the Privileged Role Administrator for T-7. The role holder needs Reader on `rg-management` (or the shared services subscription), PowerShell 7 and the Azure CLI. Name a backup person.
- If a member is swapped or added after T-14, update the private roster and have the group owner [sync the reader group](../infra/foundation/README.md#prepare-and-sync-the-reader-group) before vending. If a workload subscription changes, re-run pipeline setup to update its allowlist first.
- Tell attendees that certifications follow the event: infra roles hold AZ-104, GH-300 and DP-300 within six months after it, and no exam is a gate for attending (see the [learning path](../site/src/content/docs/guides/learning-path.md)).

### Step 1 (T-14): team leads and members

- No coach is on duty during the pre-hackathon window; support is best-effort and the designated team lead is each member's first point of contact.
- Confirm each team has one shared-services subscription and each member has a separate workload subscription.
- In **Path A**, everyone creates their repo, imports the kit, sets up the pipeline, runs the `whatif` preflight ([Step 1: Repo and preflight](../site/src/content/docs/deploy/set-up-your-repo.mdx)) and fixes every FAIL. Each member shares their workload subscription ID, member index, Entra object ID and email privately with the team lead, who registers `roster.json` with `Initialize-PlatformPipeline.ps1 -RosterPath .local/roster.json`.
- In **Path B**, the team lead runs `Initialize-CohortRepos.ps1` to create and seed all private student repositories and send collaborator invitations, registers `roster.json` with `Initialize-PlatformPipeline.ps1 -RosterPath .local/roster.json`, and runs `whatif` across the cohort (batching `-f members=1-250` if `n > 256`). Students accept their GitHub invitations.
- Confirm the team lead has the rights described in the [ALZ-lite guide](../site/src/content/docs/guides/alz-lite.mdx), including rights at Tenant Root to create management groups and move subscriptions. The team lead deploys ALZ-lite a week later, so this is the last point to fix it.
- Confirm each team lead has booked the Privileged Role Administrator for T-7.
- Check member MFA, resource-provider registration, quota, Copilot policies (including the required agent models) and access to the APEX runtime. Copilot CLI is optional. Do not put tenant, subscription or object IDs in this public kit.
- Confirm the attendees can use the approved Copilot features and extensions on the dev VM. Escalate organizational Copilot policy issues before the event.
- Share [Connect to your VMs](../site/src/content/docs/guides/connect-to-vms.md) before attendees first connect. Recommend native RDP through Bastion on local Windows computers with Azure CLI and its Bastion extension; keep browser-based Bastion as the fallback. Check local tool installation is permitted and the event network allows the connection. Attendees still do all challenge work on `vm-dev01`.
- Confirm the draft roster and publish the agenda, room details and escalation channel. The roster stays open until kickoff, so you can still swap or drop a member who can't get ready.

### Step 2 (T-7): team lead and Privileged Role Administrator

- The team lead deploys ALZ-lite for the team: run 1 of the platform pipeline, the `foundation` stage in the lead's repo ([Step 2: Foundation and Graph grant](../site/src/content/docs/deploy/team-lead-steps.mdx)). It takes about 15 to 25 minutes and creates `id-sqlmi-directory`. The firewall bills about $1.30 an hour from here until cleanup.
- Before dispatch, have an authorized Entra operator [bootstrap the reader group](../infra/foundation/README.md#prepare-and-sync-the-reader-group). Before Step 4, the designated group owner syncs the complete roster. GitHub Actions gets no Graph permissions for this task.
- Right after it, the Privileged Role Administrator runs `scripts/Grant-SqlMiDirectoryRead.ps1` for the team. Check it with `-WhatIf`: it prints that the three permissions are already granted.

### Step 3 (T-3): everyone (members and team lead)

- In **Path A**, every member (team lead included) runs [Step 3: Datacenter and workstation](../site/src/content/docs/deploy/member-steps.mdx) in their own repo with the `whatif` and `member` stages: preflight, then the datacenter with Azure Hybrid Benefit on by default (a member without eligible licenses sets `no-hybrid-benefit`), then `Test-Datacenter.ps1` while both VMs are running, then Arc onboarding of `vm-app01`, all in one `member` run. In **Path B**, the team lead dispatches `stage=member` across the cohort from the lead repo (batching `-f members=1-250` if `n > 256`); attendees complete Student onboarding on Day 1 before starting C1. The order matters: Arc onboarding turns off the run commands that `Test-Datacenter.ps1` uses for its in-VM checks, so the stage tests before Arc. Students don't run the deploy scripts by hand; a coach does only as a repair (see [deploy with scripts](../coach/deploy-with-scripts.md)).
- There is no pre-event coach sign-off gate: instead, the `vending` stage in Step 4 automatically checks that each member's `vnet-datacenter` exists and `vm-app01` is `Connected` in Azure Arc before vending their spoke. Each member notifies their team lead when their Step 3 checklist is complete.
- Keep the datacenter ready for the event. Idle VMs can be stopped before the event (Bastion Standard, disks and networking still incur charges), but start both before Step 4 (`vending` at T-1), which restarts them and runs probes inside them. During the event, never stop `vm-dev01`: it's each member's workstation.
- A `vm-dev01` deployed before the sparse-checkout change still has the full kit clone, with `coach/`, `facilitator/`, `docs/`, `site/` and `test/` in it, and the documentation and lint tooling at the repo root. Apply the "Slim an existing clone" block in `infra/datacenter/README.md` on that VM with the member. `Test-Datacenter.ps1` reports the full clone as a failed check until you do.
- Check the private-network path and the exact region and naming values before the event. No availability zones are pinned or enabled.

### Step 4 (T-1): everyone starts VMs, team lead vends

- Every member's `vm-app01` and `vm-dev01` must be running (started by each member in Path A, or across the cohort by the team lead in Path B). Then the team lead runs [Step 4: Vending](../site/src/content/docs/deploy/vending.mdx), the `vending` stage in the lead's repo (in batches such as `-f members=1-50` when `n > 60` so each job stays under 360 minutes). For each member in `roster.json`, `Invoke-PipelineVending.ps1` verifies that `vnet-datacenter` exists and `vm-app01` is `Connected` in Azure Arc, vends the spoke, restarts both VMs, records the datacenter exemptions and runs the connectivity probes. A coach repairs a failed run by hand only with the commands in [deploy with scripts](../coach/deploy-with-scripts.md).
- Vending comes after each member's Step 3 datacenter and `vm-dev01` preparation on purpose. In Path B the team lead prepares the VMs and sends collaborator invites first; students receive their Handoff Cards and complete their workspace onboarding on Day 1 before C1. Vending needs ALZ-lite, the verified reader roster, and each member's Arc-connected datacenter. Run `Test-Datacenter.ps1` before Arc. The datacenter still exists before the subscription moves under the Corp group, so the exemptions lesson stays.
- A restart ends a member's Bastion session, so tell members first. A member whose datacenter is redeployed after vending is vended again.
- Post "vended" with each member's name and the shared services subscription ID in the team channel so members can save `sharedSubscriptionId` with `Initialize-Settings.ps1 -SharedSubscriptionId`.

### Kickoff and event days

- Lock the roster at kickoff, after the T-3 review and the T-1 vending. Explain the single-clone `vm-dev01` workflow (`C:\src\<your-repo>` on `main`) and team deliverables (`C1`, `C4`, `C10` committed once in the team/pod lead's repo). Don't announce lifelines: coaches decide when to use them.
- Follow the [two-day agenda](agenda.md). The foundation and MI work deliberately overlap other challenges. Time boxes are pacing: coaches flex on the day.
- Staff at least one coach for every six attendees.
- Day 1 starts with a 30-minute PowerPoint introduction by the tech lead at 08:30, then C1 at 09:00 and C2 at 09:45: the foundation already exists, so each member uses C2 on `vm-dev01` to test an AI coding agent against the repository baseline and ALZ-lite `Deny` policies in `rg-spoke`. In **Path B**, distribute the private Handoff Cards on Day 1 morning and allow 20 to 30 minutes for students to complete [Student onboarding (Day 1)](../site/src/content/docs/deploy/lead-setup/student-onboarding.mdx) before starting C1. On Day 2 at 08:30, check both VMs are running and the Graph grant is done (`Grant-SqlMiDirectoryRead.ps1 -WhatIf` prints "already granted"), then the members start the MI link.
- Give the [curveballs](../coach/curveballs.md) only at their scheduled triggers. Reverse the Day 1 policy after the exercise; use the [MI link guide](../site/src/content/docs/guides/arc-mi-link.md#abort-before-cutover) abort path for the Day 2 curveball.

### T+2: event owner and team lead

- Verify that members have pushed their final commits on `main` from `vm-dev01` and saved private settings backups, then give the owner's cleanup go. Follow [cleanup.md](cleanup.md). In Path A, each member runs `teardown` in their repo first; in both paths, the lead runs `gh workflow run platform.yml -f stage=teardown -f members=all -f confirm-team-teardown=true -f include-management=true` (for `n > 256`, batch member teardowns first and finalize team cleanup with `-f members=none -f confirm-team-teardown=true -f include-management=true`). Omit only `include-management` for agreed tenant reuse. The full run includes absent roster members and waits for every Member scope before Team scope. Allow up to about 2 hours with SQL MI; do not cancel during subnet release.
- A named admin runs `scripts/Remove-PlatformPipeline.ps1` right after the `teardown` stage, on the date agreed at T-30: the lead profile in the team lead's repo, and `-Profile Member` in each member's repo. The workflow never removes its own identity or roles.
- Confirm that the named kit resource groups and subscription-level artifacts are gone. The team cleanup preserves `rg-management`, `id-sqlmi-directory` and its Graph grant by default (the `include-management` input removes them). The event owner decides: delete them unless the tenant is reused for another event (see the cleanup page).
- Remove access that was only needed for the event: the team lead's Owner at Tenant Root, any Global Administrator elevation used to give it, and the Privileged Role Administrator's activation or Reader grant.
- Record costs and unresolved follow-ups for the event report.

### Verify after cleanup

- `rg-datacenter`, `rg-spoke` and `rg-university-<suffix>` are gone in every member subscription, and the shared `rg-hub` is gone.
- `rg-cicd`, the `id-factory-pipeline` identity and its role assignments are gone (in the shared services subscription for the lead profile, and in each member's workload subscription), and the `gh-lab` environment and the `ROSTER_JSON` secret are gone from the repo.
- `id-sqlmi-directory` and its Graph grant are gone, unless the tenant is reused.
- The elevated access in the list above has been removed.

## Room and tenant logistics

- Use a room with reliable internet, power at each seat, a projector for the coach demos, and space for teams to work without exposing one another's credentials or private evidence.
- Prepare one shared-services subscription per team and one workload subscription per member. Keep attendees in their assigned subscriptions; never share Azure or GitHub credentials.
- `labadmin` on both VMs and the `contosoapp` SQL login use a documented lab password (see `infra/datacenter/README.md`, "Credentials"). The `member` stage always uses the documented password, and `Get-PipelineEvidence.ps1` saves it in `.local/<subscription-id>/datacenter.json` for the later challenges. That is acceptable because the VMs have no public IPs and are reachable only through Bastion. If the event isn't a throwaway or other tenants' users can reach the subscriptions, a coach deploys the datacenter by hand with `-AdminPassword` and `-SqlAppPassword` (see [deploy with scripts](../coach/deploy-with-scripts.md)).
- Use Bastion Standard only. Do not pin availability zones or enable zone redundancy. Azure Hybrid Benefit is on by default and assumes eligible partner licences.
- Keep the web app's public HTTPS front end and Application Insights ingestion as the documented exceptions. Backends remain private and use their standard host names.
- Do not use the SQL Managed Instance free offer. The event path uses the paid General Purpose configuration in the archetype.
- The [cost estimate](cost-estimate.md) is a planning estimate, not an authorization to deploy.

## Pointing the scripts at an event copy

An event copy of this repository doesn't change what attendees run by default. `Import-Kit.ps1`, the datacenter script download and the clone on `vm-dev01` all fetch the upstream `jonathan-vella/apex-factory-hackathon` repository at `main`, and coaches fetch lifelines from the same place. Keep technical changes upstream, or point the scripts at your copy. The copy must be public: the VMs read `raw.githubusercontent.com` without signing in, and the imports run without signing in too. Tell attendees which flags to use:

- `scripts/Deploy-Datacenter.ps1 -Repository <owner>/<name>` makes the VMs download `infra/datacenter/scripts` and `db/perf-kit/sql` from your copy. `-ScriptsRef` picks a branch or commit; it defaults to `main`. The `member` stage sets both from the workflow's `KIT_REPOSITORY` and `KIT_REF`, which `Import-Kit.ps1` writes into the attendee's repo, so students need no flag. A coach repair by hand needs them.
- `scripts/Import-Kit.ps1 -KitRepository <owner>/<name>` imports the kit from your copy, and passes the same value on to `Import-Archetype.ps1`. `-Ref` picks a branch or commit.
- `archetype/Import-Archetype.ps1 -KitRepository <owner>/<name>` is the same flag for importing the archetype alone.
- `Deploy-Datacenter.ps1` has its own `-Repository`, which `Import-Kit.ps1` doesn't pass on, so a coach repair needs both.
- The kit clone on `vm-dev01` and the lifelines still come from upstream.

## Lifeline handout

Lifelines are coach-only. Students do not fetch branches or copy checkpoints themselves. Give a lifeline when a member has tried the documented hot-spot fixes and is blocked with the time box at risk; choose the earliest checkpoint that unblocks them. Save the member's work, apply the checkpoint with them, and confirm the member can continue from the next task (and note the lifeline in C10's AI-readiness gap register). The [lifeline index](../coach/lifelines.md) has the exact steps. The pre-cloned `C:\src\factory` folder on `vm-dev01` leaves out `coach/`, `facilitator/`, `docs/`, `site/` and `test/` (sparse checkout) so members can't browse the answer keys there, while lifeline branches remain available from its `origin`.

For challenge review, inspect the working artifacts in `C:\src\<your-repo>` on `main` (and live Azure resources where applicable) and ask the member or team to explain their decisions. Do not put secrets or tenant, subscription or object IDs into this public repository.

## Escalation

| Blocker | First response | Escalate to |
|---|---|---|
| Quota, provider registration or region availability | Check the preflight output, region and member subscription; do not change the golden-path region silently | Team lead, then the event owner or CSP |
| Missing CSP or Tenant Root permissions | Confirm the role and scope; Owner on the workload subscription is required, with no fallback; vending is run by the team lead | Event owner and the partner's CSP administrator |
| Copilot feature or model blocked by policy | Verify the approved client and organization policy; do not bypass controls | Event owner and the organization's Copilot administrator |
| SQL MI cannot create the web app's database user | Confirm cutover is complete and the MI's primary identity is `id-sqlmi-directory` with its event-prep Graph grant | Team lead and the Privileged Role Administrator |
| Private DNS, firewall or connectivity failure | Capture the failing probe and resource name; check vending and the private endpoint DNS registration | Team lead |
| A challenge cannot finish within its time box | Preserve current work and evidence, then ask the coach to assess the next coach-only lifeline | Coach, then event owner |

Never work around a deny policy, make an unapproved public endpoint, or share an identity's credentials to get past a blocker.
