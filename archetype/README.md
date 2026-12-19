# The CoE archetype: Contoso University platform

> **Status:** APEX output from a build tenant, deployed with both `azd` and the `deploy.ps1` fallback
> and torn down there. `agent-output/university/` and `infra/bicep/university/` are that output, with
> the two governance files redacted as described below. The output was regenerated on 2026-10-20 from
> `apex-factory-coe` commit `db65758` (APEX Step 5 complete): the deployer now gets Monitoring Metrics
> Publisher on Application Insights ([#60](https://github.com/jonathan-vella/apex-factory-hackathon/issues/60)),
> and the handoff matches the packaged tree ([#52](https://github.com/jonathan-vella/apex-factory-hackathon/issues/52)).
>
> **Read before you deploy:** an independent APEX review still reports two `must_fix` findings on
> this archetype. The kit's maintainer accepted both as risks for a non-production lab. They are not
> fixed. See [Accepted lab risks and adopter obligations](#accepted-lab-risks-and-adopter-obligations).

## What this is

An [APEX](https://apexops.pro/) project that designs and deploys the
private-by-default Azure platform for the modernized Contoso University web app: App Service, a
container registry, a SQL Managed Instance, Blob storage, Service Bus, Key Vault and Application
Insights, in a Corp landing zone spoke that already exists (your team lead runs the `vending` stage at T-1). It does not deploy or
modernize the app itself: that is the separate app- and database-modernization work (C6 to C9).

As a member you need only **Deploy it**, **Inputs**, **Cost** and **Public-endpoint exceptions**. The sections
from **Accepted lab risks and adopter obligations** on are reference for the people who run the kit.

Provenance: the archetype was originally generated on APEX commit `c209d8b` (with `BRIEF.md` drafted at
`bc96b7284eb116ab5c2ee71b9ba9510f4c22d99a`), regenerated on 2026-10-20 in `apex-factory-coe` (`db65758`,
synced to `jonathan-vella/apex` `c1755e1`), and updated with `scripts/write-deployment-summary.ps1` from
`apex-factory-coe` (`2fab712`, removing the bare `apex-recall` PATH dependency). Attendees run it with
APEX (`apex@apex-plugins`, `apex-diagrams@apex-plugins`, `apex-rfi-rfp@apex-plugins` and `apex-ops@apex-plugins` from [`jonathan-vella/apex-plugins`](https://github.com/jonathan-vella/apex-plugins), plus the mandatory `microsoft-docs@awesome-copilot` and `azure@awesome-copilot` prerequisites).

**App Service plan `P0v3` VNet integration:** confirmed supported (regional VNet integration is a
Premium-tier App Service Plan feature, and P0v3 is a Premium v3 SKU); the Bicep wires
`virtualNetworkSubnetResourceId` into `snet-app` accordingly.

## Layout

```text
archetype/
  BRIEF.md                           the brief pasted into APEX step 1
  README.md                          this file
  deploy.ps1                         no-agent fallback deploy
  agent-output/university/           APEX's artifacts (about 95 files), copied in with
                                      04-governance-constraints.json and
                                      04-policy-property-map.json redacted
  infra/bicep/university/            APEX's generated Bicep, copied in as-is (main.bicep,
                                      main.bicepparam, azure.yaml, modules/, scripts/)
```

The `/apex-adapt-archetype` skill is provided by `apex-ops@apex-plugins`, not copied into the repo.
This layout mirrors APEX's own repo layout (`agent-output/{project}/`, `infra/bicep/{project}/`), so a
member can copy the contents of `archetype/` straight into the matching paths of their own repo and
continue from there.

## Deploy it

### With APEX + azd (primary)

1. Create a clean private repo as described on the site's [Set up your repo](https://factory.apexops.pro/deploy/set-up-your-repo/) page, then install `microsoft-docs@awesome-copilot`, `azure@awesome-copilot`, and all four `apex-plugins` packages. To update later, run `copilot plugin update --all`, which updates every installed plugin, including the APEX packages and both mandatory `awesome-copilot` prerequisites together. Verify versions with `copilot plugin list`; this is not an APEX-only update. There's no pinned kit tag or release: the kit always imports from `main`.
2. Import this folder into that repo. Members normally don't run this by hand:
   `scripts/Import-Kit.ps1` (see the site's [Set up your repo](https://factory.apexops.pro/deploy/set-up-your-repo/) page) imports the kit into `factory/`, writes `.apex/defaults.json` and `.github/copilot/settings.json`, and
   then runs this script for them. To redo only the archetype import, run this from your repo root
   on `vm-dev01`:

   ```powershell
   ./factory/archetype/Import-Archetype.ps1
   ```

   This downloads `archetype/` at `-Ref` (default `main`) straight from GitHub (no git clone, no
   auth needed for the public repo) and copies `agent-output/university/` and `infra/bicep/university/`
   into the matching paths of `-Destination` (default: the current repo; `/apex-adapt-archetype` comes
   from `apex-ops@apex-plugins`). It refuses to overwrite an existing `university`
   project unless you pass `-Force`, which loses your changes to it. It prints a file count and
   content hash for `infra/bicep/university/` so you can sanity-check the copy (the script's own byte
   check, not APEX's `tree_hash`). Without a repo checked out (for example, to import into another folder), download the
   script first:

   ```powershell
   iwr "https://raw.githubusercontent.com/jonathan-vella/apex-factory-hackathon/main/archetype/Import-Archetype.ps1" -OutFile Import-Archetype.ps1; ./Import-Archetype.ps1 -Destination <path to the repo>
   ```

   Or copy the two paths by hand if you'd rather not run a script from the kit repo.
3. Run the `/apex-adapt-archetype` skill in VS Code's **built-in agent mode** (not the `APEX` entry-point agent,
   which would route on to Step 6 Deploy), after signing in to both `az` and `azd` (`azd auth login
   --use-device-code`; `azd` keeps its own sign-in, separate from `az login`). Complete both sign-ins
   with MFA if your tenant enforces MFA on Azure writes and deletes (`RequestDisallowedByPolicy`
   otherwise). It's self-contained:
   it reads the tenant ID, subscription ID and suffix from `factory/.local/settings.json` and asks
   you to confirm them (it asks for them if the file is missing), checks that a spoke is already
   vended (your team lead runs the `vending` stage at T-1; if it isn't, ask them to run it), runs a lightweight governance check
   (live Deny-effect discovery, compared against the packaged policy set by policy definition and
   resource type, stopping only on a genuinely new resource-property deny while tolerating
   caller-identity `requestContext().identity` MFA policies and unreadable ancestor management
   groups above `mg-factory`; never overwriting the tracked
   `04-governance-*` files or running drift routing/Step 4-5 re-emission), creates the `azd`
   environment, sets the three inputs, sets `AZURE_LOCATION` from the hub's region (a core azd
   value azd needs before it will provision at all), runs `./scripts/preflight.ps1` with the three
   inputs in the same shell session to derive the other required values, then stops at
   `azd provision --preview`.
   The preview only lists resource types azd has display names for: expect it to omit the SQL
   Managed Instance, the UAMI, role assignments, diagnostic settings and the maintenance schedule
   even though they're all in the template and will be created. It never runs `azd provision`,
   `azd down`, APEX Deploy (Step 6), or anything else that writes to Azure: running the deployment
   is the member's own decision. `azd` stores the tenant and subscription IDs it was given in the
   gitignored `.azure/<env>/.env`: expected, not a leak.
4. Review the preview, then run `azd provision` yourself (from the co-located `infra/bicep/university/`, same
   shell session) to deploy. It takes about 20 minutes. The `preprovision`/`postprovision` hooks run `preflight.ps1` and
   `postdeploy-tests.ps1` automatically. Because `azd` bypasses APEX Deploy (Step 6), which would
   otherwise write the Step 6 artifact, `postprovision` also runs `write-deployment-summary.ps1`:
   it writes `agent-output/university/06-deployment-summary.md` from the live deployment record
   (name, timing, outcome, resource types/names -- no tenant, subscription or full ARM resource
   ID) and the post-deploy test results. It does not touch APEX workflow state.
5. Reconcile the external deployment with the `APEX` entry-point agent. APEX must verify the live
   result and record Step 6 complete with `apex_session(action="complete_step")`. Only after that
   handoff, run `/apex-resume` so Step 7 As-Built produces the evidence-led
   `agent-output/university/07-*.md` documentation suite; do not select `apex:as-built` directly.

### With APEX Deploy (optional advanced path)

A member who prefers APEX to drive the deployment itself, instead of standalone `azd provision`, can
hand off to **`apex:deploy`** (Step 6, routed through the `APEX` entry-point agent) against
`infra/bicep/university/` after the governance refresh, the same way `/apex-adapt-archetype` used
to. This path works, but it is unsupported during the event and coaches do not support it. Use the
standalone `azd` path above for the hackathon (Option A: redacted CoE governance in the public kit,
standalone `azd provision`, and evidence-led Step 7 via `APEX` / `/apex-resume` -> `apex:as-built`).

**Tree hash ([#52](https://github.com/jonathan-vella/apex-factory-hackathon/issues/52), closed):** the
packaged `infra/bicep/university/` tree hash matches the handoff APEX Step 5 re-emitted on 2026-10-20
(`node tools/scripts/validate-iac-handoff.mjs --tree-hash infra/bicep/university`: 19 files). The earlier
hand-patched scripts are now APEX output. A deploy through `apex:deploy` wasn't run on this tree; the owner confirms that path works.

### Fallback (no agent, no azd)

On `vm-dev01`, run it from the `factory/` folder of your repo so the script and `.local/settings.json` resolve. In the kit repo itself, run it from the repo root.

```powershell
cd factory
$s = Get-Content .local/settings.json | ConvertFrom-Json
./archetype/deploy.ps1 -TenantId $s.tenantId -SubscriptionId $s.subscriptionId -Suffix $s.suffix -WhatIf
./archetype/deploy.ps1 -TenantId $s.tenantId -SubscriptionId $s.subscriptionId -Suffix $s.suffix
```

`deploy.ps1` takes the same three inputs and discovers everything else the same way APEX does: the
hub from the spoke's peering, the region from the hub, the Log Analytics workspace by its ALZ-lite
name, and the SQL MI Entra admin from the signed-in user. It runs a plain `az deployment sub
create` of `infra/bicep/university/main.bicep` (subscription-scope; the template creates its own
`rg-university-<suffix>`).

## Inputs

Only three: **tenant ID**, **subscription ID**, **suffix**. Everything else (region, spoke,
subnets, Log Analytics workspace, SQL MI Entra admin) is derived or discovered by both the APEX
path and the fallback script, by the kit's naming conventions.

## Cost

The archetype adds about **$1.83/hour** while deployed: SQL MI General Purpose Standard-series (Gen5)
4 vCores with AHB about $0.68, Service Bus Premium about $0.93, App Service P0v3 about $0.10, ACR
Premium about $0.07, private endpoints about $0.05. The foundation it runs on (ALZ-lite about $1.30
plus the datacenter about $1.55) is about **$2.85/hour** on its own, so the kit total while both the
foundation and the archetype are deployed is about **$4.68/hour** (the $1.30 foundation, $1.55 datacenter and $1.83 archetype added up). The SQL MI can't be
stopped while an MI link is active.

## Public-endpoint exceptions

The archetype is private-only apart from two documented public endpoints, both required for the
app to function:

1. **The web app's front end**: the only public inbound endpoint; it's the point of the exercise.
2. **Application Insights ingestion**: stays public; there is no private-endpoint-only ingestion
   path for the workspace-based resource this kit uses.

Separately, the container registry allows **trusted Azure services** to bypass its network rules
(while `publicNetworkAccess` stays off and no other public access is granted), so `az acr import`
of the placeholder image works after the deploy. This is a deliberate, documented exception to "private
backends," not a public endpoint -- it does not open the registry to the internet.

## Accepted lab risks and adopter obligations

An independent APEX review of this archetype's plan reports two `must_fix` findings. They are
**accepted risks, not fixes**: the kit's maintainer chose to keep the design (including SQL Managed
Instance and the shared identity) and accepted both for a **non-production lab**. The review still
reports them as unresolved. Read this section before you deploy the archetype in a tenant.

### The two risks

1. **The shared identity can be attached to other resources.** `id-sqlmi-directory` is a
   user-assigned managed identity in `rg-management` that every member's SQL Managed Instance uses.
   It holds the Microsoft Graph application permissions `User.Read.All`, `GroupMember.Read.All` and
   `Application.Read.All`, granted once per team. Each member is Owner of their workload
   subscription and holds Managed Identity Operator on this identity. That role doesn't limit which
   kind of resource the identity is attached to, so a member can attach it to another resource they
   control, request a Graph token and read user, group and application data across the tenant.
   - The permissions are read-only. On their own they don't allow directory changes or access to
     mailboxes, files or SQL data.
   - The access isn't limited to the member's subscription, and the identity stays in place after
     the event unless someone deletes it (team cleanup keeps it by default).
   - Removing the grant or the identity doesn't cancel tokens that were already issued. The effect
     can take hours.
2. **The public web app has no end-user authentication.** The web app's front end is the one public
   inbound endpoint (see above). It has no App Service authentication and no IP restrictions, and the
   kit leaves end-user sign-in to the application. Its managed identity holds
   Storage Blob Data Contributor, Service Bus Data Sender and Receiver, and Key Vault Secrets User.
   If the application you deploy exposes an operation that uses those roles, anyone on the Internet
   can call it. The archetype deploys a placeholder image, so the exposure depends on the
   application the team puts on it.

These risks come from the design, so a modernized app on this archetype doesn't remove them. For
the second one, the adopting team decides how to protect the app (for example, sign-in in the
application or App Service authentication) and tests that a caller who isn't signed in can't reach
an operation that uses the identity.

### What the kit's acceptance does and doesn't cover

- It covers the maintainer building and publishing the archetype for a lab.
- It does **not** authorize a deployment in your tenant, and it does not cover production use.
- Reusing the archetype in production needs its own security review.

### Obligations of the adopting team

The adopting team is the partner or event owner who runs the kit in their own tenant. These belong
to them, not to the kit:

- **Before you deploy:** the tenant owner approves the Graph grant and the deployment, and the team
  names the event expiry date, the person who owns cleanup and the teardown deadline.
- **After the event:** remove every SQL Managed Instance that uses the identity, delete
  `id-sqlmi-directory` (deleting `rg-management` also removes its Graph grant, see
  `scripts/Grant-SqlMiDirectoryRead.ps1`) and remove the public web app. Then check that each one
  is gone. Collect that evidence after teardown, not before. The steps are in the facilitator's
  [cleanup guide](https://github.com/jonathan-vella/apex-factory-hackathon/blob/main/facilitator/cleanup.md#post-event-access).

The options considered for removing the first risk are in
[the SQL MI identity research](https://github.com/jonathan-vella/apex-factory-hackathon/blob/main/docs/archive/coe-correction/research/sqlmi-identity-options.md).

## Governance files and APEX's hash chain

`agent-output/university/04-governance-constraints.json` and `04-policy-property-map.json` are
packaged with every build-tenant identifier redacted: the workload subscription's `subscription_id`
field (2 occurrences), the tenant-root management-group ID (335 + 9 occurrences across the two
files), and the **shared services subscription ID** embedded in `/subscriptions/<id>/...` resource
paths for the hub's private DNS zones and `log-management` (22 occurrences, `04-governance-
constraints.json` only) -- and `discovery_status: "PARTIAL"` set, not because the CoE build
tenant's policies don't apply, but because they're specific to that tenant and wouldn't exist in a
member's. `04-policy-property-map.json`'s `constraints_ref.sha256` (an internal cross-reference
between the two packaged files) is recomputed against the redacted `04-governance-constraints
.json`, so that check still passes.

This redaction, verified against this package with the real validators:

- `validate-policy-property-map.mjs`: **passes** (22 policies, `constraints_ref` recomputed).
- `validate-governance-refs.mjs`: **passes**, unaffected.
- `validate-governance-trace.mjs --through L3`: the L0 gate **fails on `discovery_status: PARTIAL`
  by design** -- this is exactly the mechanism that forces `/apex-adapt-archetype` to re-run live
  discovery in the member's tenant before Deploy. The L1 matrix (20 rows) still passes: redaction
  doesn't corrupt the policy-compliance content, only the subscription/tenant identifiers.
- `validate-iac-handoff.mjs` (no `--skip-tree-hash`): `governance_attestation.l1m_ref.sha256`
  mismatches the redacted `04-policy-property-map.json`, and `tree_hash` over
  `infra/bicep/university/` reflects `apex-factory-coe` `db65758` until the handoff is re-emitted
  after the updates to `scripts/preflight.ps1`, `scripts/write-deployment-summary.ps1`, and
  `infra/bicep/university/README.md` ([#230](https://github.com/jonathan-vella/apex-factory-hackathon/issues/230),
  [#231](https://github.com/jonathan-vella/apex-factory-hackathon/issues/231), `apex-factory-coe` `2fab712`).
- `validate-challenger-findings.mjs --verify-cache`: **already fails on the unmodified source**
  (41 errors, intermediate `-pass*`/base sidecar files going stale as later passes revised the
  underlying documents -- normal APEX multi-pass history, not a redaction effect). Redaction adds
  12 more `supporting bytes changed` errors, for intermediate sidecars whose `supporting_inputs`
  hash the two governance files. The sidecars that actually matter -- the final `-decisions.json`
  files -- carry no `cache_inputs`/`supporting_inputs` hash fields at all, so none of them are
  affected either way.

There is no sanctioned way to refresh `l1m_ref` or the sidecar hashes without re-running the owning
APEX step (Step 6 re-emits `05-iac-handoff.json`; a fresh Step 3.5 Challenger pass refreshes a
sidecar), and this kit never hand-edits a hash to force a check to pass. **These files, and APEX's
whole hash chain, are the CoE's own review evidence** -- proof that this archetype's plan and Bicep
passed a real governance review in the build tenant. They are not, and never become, a per-member
deployment gate (a design choice of this kit). A member's `/apex-adapt-archetype` run does a lighter check
instead: live Deny-effect discovery in the member's own tenant, written only to a gitignored
scratch folder, diffed against the packaged policy set by policy definition and resource type. It
stops only if the member's tenant has a genuinely new deny on a resource type this archetype
deploys; it never overwrites these tracked files and never re-emits `05-iac-handoff.json`. The real
gate for a member's deployment is that check plus `preflight.ps1` (read-only) and
`azd provision --preview`.

### ID scan

Before every commit touching `archetype/`, grep it for the tenant ID, the workload and shared
services subscription IDs (`.local/settings.json`) and the signed-in deployer's object ID; expect
zero hits. Built-in Azure policy/role definition GUIDs (public, not tenant-specific) are expected
and fine.

### Preserve Bicep parameter file line endings

`Import-Kit.ps1` sets `*.bicepparam text eol=lf` in the member repository before it is cloned on
`vm-dev01`. Keep the rule: changing `main.bicepparam` to CRLF changes its APEX `tree_hash`.
For standalone APEX repositories outside the event, check that the same rule is present before
cloning on Windows and verify `tree_hash` before relying on it.

## Azure Hybrid Benefit

SQL MI deploys with `licenseType: 'BasePrice'`, which assumes the subscription has Software
Assurance-eligible SQL Server core licenses to cover it (Azure Hybrid Benefit). This is the kit-wide
default (the cost figures above assume it). To turn AHB off and pay full license-included pricing
instead, change `licenseType` to `'LicenseIncludedPrice'` in `infra/bicep/university/main.bicep`
(or override it as a deployment parameter) before deploying.

## Validation

What was run in the build tenant, quoted from `docs/archive/backlog/B09-archetype.md` (B09) and the B10 pull
request ([#53](https://github.com/jonathan-vella/apex-factory-hackathon/issues/53)). `TODO` marks a
row with no evidence in the repo.

| What | Result | Source |
|---|---|---|
| `/apex-adapt-archetype` skill, then `azd provision`, then As-Built (environment `m18f06`) | Deployment `m18f06-1791436413` reported `Succeeded` (22m59s, started 05:13:45 UTC) on 2026-10-08, with all 17 expected resources. As-Built ran 17:11 to 17:41 UTC | B09, item 18 |
| `deploy.ps1` fallback | Validated end to end. TODO: no timing is recorded | B09, "Done when" |
| Post-deploy checks (public endpoints, policy compliance, private DNS, MI name resolution, image push, pull and restart, telemetry) | Pass, with two non-blocking gaps: the `alzl-diag-appinsights` compliance-reporting gap and a false negative on the SQL MI port-11000 check | B09, "Done when" |
| Web app on the archetype, after the B10 cutover test | 13 of 13 front-end checks passed with the L5 image and again with the known-good image | #53 |
| Teardown | Done on 2026-10-08 and checked with fresh queries; `rg-management` kept | B09, "Done when"; #53 |
| Previous package, on the Copilot harness (2026-10-20): `/apex-adapt-archetype`, then `azd provision` | Provisioned 12 resource types in 20m 2s, first run in a fresh repo | Owner's run |
| Re-emitted handoff (2026-10-20) | `az deployment sub validate` at provider level against a live spoke: exit 0. Both handoff validators pass and the tree hash matches | CoE PR 19; [#52](https://github.com/jonathan-vella/apex-factory-hackathon/issues/52) |
| APEX Deploy (`apex:deploy`) against the packaged tree | Not run on this tree. The owner confirms it works (2026-10-21) | Owner |
| Re-packaged archetype, incremental `azd provision` over the existing environment (2026-10-21) | Preflight passes on a re-run (your own MI is recognised). The what-if showed one create, the deployer role assignment. Provisioned in 5m 35s, hooks about 15 min more. Post-deploy tests 21 passed, 2 pending, 0 failed. The deployer now holds Monitoring Metrics Publisher on Application Insights ([#60](https://github.com/jonathan-vella/apex-factory-hackathon/issues/60)) | Owner's run |
| `write-deployment-summary.ps1` (re-emitted version) | Ran live in that `azd provision`: wrote `06-deployment-summary.md`, redacted every identifier, and skipped `apex-recall` because it wasn't on PATH. Recording Step 6 to 7 in `apex-recall` wasn't run in this test; the owner confirms it works (2026-10-21) | [#52](https://github.com/jonathan-vella/apex-factory-hackathon/issues/52) |
