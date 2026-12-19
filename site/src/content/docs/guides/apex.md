---
title: APEX
description: Adapting and deploying the CoE archetype with APEX agents and azd.
sidebar:
  order: 3
---

**For:** every member deploying their own archetype.

**When:** [C5](../../challenges/c05-deploy-the-coe-archetype/).

**Before you start:** complete [Step 4: Vending](../../deploy/vending/) and C4's target-state decisions, and open `C:\src\<your-repo>` in VS Code on `vm-dev01`. C5 holds the requirements and acceptance bar.

## What APEX does here, and what it doesn't

APEX agents adapt the archetype template and document the result. They don't deploy it. Deployment is `azd provision`, run by you on `vm-dev01`. That's a design choice of this kit: a human approves every live change to Azure.

## Install APEX

Install the mandatory official prerequisites and all four focused APEX packages once via GitHub Copilot CLI on `vm-dev01`. VS Code, Copilot CLI, and GitHub Copilot App share the same `~/.copilot/installed-plugins/` store:

```powershell
copilot plugin install microsoft-docs@awesome-copilot
copilot plugin install azure@awesome-copilot
copilot plugin marketplace add jonathan-vella/apex-plugins
copilot plugin install apex@apex-plugins
copilot plugin install apex-diagrams@apex-plugins
copilot plugin install apex-rfi-rfp@apex-plugins
copilot plugin install apex-ops@apex-plugins
```

## Update APEX and its prerequisites

Run `copilot plugin update --all` to update every installed Copilot CLI plugin, including all four APEX packages and the mandatory `microsoft-docs@awesome-copilot` and `azure@awesome-copilot` prerequisites together. Then run `copilot plugin list` to verify the installed versions. There is no one-command APEX-only update filter; the all-command updates every installed plugin.

`apex` owns the entry-point agent, workflow, offline `apex-mcp` server and `pretool-guard.mjs`. `apex-diagrams` owns the 4K Azure diagram renderer and falls back to Mermaid when its Python renderer is unavailable. `apex-rfi-rfp` owns pursuit work, and `apex-ops` owns `/apex-github-operations` and `/apex-adapt-archetype`. Skills come from installed plugins; the kit does not copy upstream APEX skill folders into `.github/skills/`.

Open Copilot Chat, select the **`APEX`** entry-point agent, and run `/apex-health`. Use `/apex-onboard` to add or update repository guardrails and `.apex/defaults.json`, or `/apex-start` when starting a new Azure workload from scratch. For full APEX documentation, see [apexops.pro](https://apexops.pro/).

## Get the archetype into your own repo

You did this in [Step 1: Repo and preflight](../../deploy/set-up-your-repo/#12-import-the-kit) (or your team lead did it in Path B): you started from a clean private repo, and `Import-Kit.ps1` copied the kit into `factory/`, wrote `.apex/defaults.json` and `.github/copilot/settings.json`, enforced LF line endings on `*.bicepparam` in `.gitattributes`, and imported the archetype's APEX project into the repo root (`agent-output/university/` and `infra/bicep/university/`; `/apex-adapt-archetype` comes from `apex-ops@apex-plugins`). Edit and deploy only the root copy in `C:\src\<your-repo>`.

To redo only the archetype import, run `./factory/archetype/Import-Archetype.ps1 -Force` from `C:\src\<your-repo>`. `-Force` replaces your copy of the archetype, so you lose any changes you made to it.

## Sign in to azd on `vm-dev01`

`azd` is the Azure Developer CLI, preinstalled on `vm-dev01` ([overview](https://learn.microsoft.com/azure/developer/azure-developer-cli/overview)). It keeps its own sign-in, separate from `az login`. In a PowerShell 7 (`pwsh`) terminal on `vm-dev01`, run `azd auth login --use-device-code` and follow the prompt, unless `azd` already tells you that you're signed in. Complete both `az login` and `azd auth login` with MFA so tenant-level MFA enforcement policies do not reject deployment writes with `RequestDisallowedByPolicy`.

## Adapt and preview

Run the `/apex-adapt-archetype` skill in VS Code's built-in agent mode on `vm-dev01`: open Copilot Chat, choose **Agent** in the mode picker (not the `APEX` entry-point agent, because this flow does not need the full 7-step orchestrator) and type `/apex-adapt-archetype`. This command requires `apex-ops@apex-plugins`. It reads your tenant ID, subscription ID and suffix from `factory/.local/settings.json` and asks you to confirm them. The suffix is the random six-character string of lowercase letters and digits that `Initialize-Settings.ps1` gave you; don't change it, because every later `<suffix>` command and resource name uses it. The skill then checks a spoke is already vended for you (if it isn't, your team lead runs the `vending` stage for you; members can't), runs a lightweight check of your tenant's Deny policies against the archetype's packaged governance constraints, creates an `azd` environment, and stops at `azd provision --preview`.

## Understand the `pretool` and azd fence

In an active APEX workspace, `pretool-guard.mjs` gives the APEX workflow precedence over generic upstream `azure-prepare`, `azure-validate`, `azure-deploy`, `azure-enterprise-infra-planner`, `azure-app-onboard` and `discover-azure-skills` calls. It blocks writes to repo-root `azure.yaml`, `.azure/` and `.copilot-azure/`; the archetype's manifest must stay co-located at `infra/{bicep|terraform}/{project}/azure.yaml` with `infra.path: .`.

APEX permits fenced `azd env` and `azd provision --preview` calls from that co-located project directory before Step 6. Mutating `azd provision`, `up`, `deploy` and `down` calls, as well as mutating `az` or `terraform` tool calls, are blocked unless APEX has marked the target project's Step 6 as `in_progress`. This hook governs Copilot tool calls; it does not replace the explicit human deployment decision in the hackathon path.

## Provision

Review the preview output and [C5's SQL MI licence check](../../challenges/c05-deploy-the-coe-archetype/#requirements), then run `azd provision` yourself in `C:\src\<your-repo>\infra\bicep\university` (where the co-located `azure.yaml` is), in the same terminal as preflight. If you closed it, open PowerShell 7 on `vm-dev01` at `C:\src\<your-repo>` and load the settings explicitly:

```powershell
cd C:\src\<your-repo>\infra\bicep\university
$s = Get-Content ..\..\..\factory\.local\settings.json | ConvertFrom-Json
./scripts/preflight.ps1 -TenantId $s.tenantId -SubscriptionId $s.subscriptionId -Suffix $s.suffix
azd provision --preview
```

Review the preview before running `azd provision`. Deployment waits for the SQL Managed Instance and takes about 20 minutes (measured: 22 min 59 s on 2026-10-08, 20 min 2 s on 2026-10-20), so you can start C6 meanwhile. Hooks run preflight, post-deploy tests and a deployment summary automatically.

:::danger[Don't run azd down to start over]

`azd down --purge` deletes `rg-university-<suffix>` and everything in it: the SQL Managed Instance and, after C7, the migrated database, the Key Vault secrets and your image in the registry. Re-provisioning a SQL Managed Instance takes hours. Never run it after C7. If you need a clean redo before C7, ask your coach first. The kit's own cleanup, the `teardown` stage, removes your whole environment and is for the end of the event.

:::

## Reconcile and document

After the human-run `azd provision` completes, select the **`APEX`** entry-point agent and ask it to reconcile the completed external deployment for the `university` project. APEX must verify the deployment, record Step 6 complete (`apex_session(action="complete_step")`) and only then route to Step 7 As-Built. Run `/apex-resume` after that handoff; do not select `apex:as-built` directly. Step 7 produces the `agent-output/university/07-*.md` documentation suite (for example `07-documentation-index.md`) from the verified deployed state and takes about 30 minutes.

## If you'd rather skip the agents

The fallback runs a plain `az deployment sub create` against the same Bicep, with no agent and no `azd`. It's an optional path, not the primary one: the primary path's agent-plus-`azd` split keeps a human approving every live change. From your repo's root folder, preview, then deploy:

:::danger[The fallback replaces azd; never layer it over azd]

Do not run the fallback for real after `azd` in the same subscription: it targets the same resource group and SQL MI subnet and can reset the app to the placeholder image. Never run it after C7.

:::

```powershell
cd C:\src\<your-repo>\factory
$s = Get-Content .local/settings.json | ConvertFrom-Json
./archetype/deploy.ps1 -TenantId $s.tenantId -SubscriptionId $s.subscriptionId -Suffix $s.suffix -WhatIf
./archetype/deploy.ps1 -TenantId $s.tenantId -SubscriptionId $s.subscriptionId -Suffix $s.suffix
```

The kit supports `azd` and this fallback. `apex:deploy` (Step 6, routed through the `APEX` entry-point agent) also works, but it is unsupported during the event and coaches do not support it; use the `azd` path above.

## Older deployments

- The archetype now gives its deployer the Monitoring Metrics Publisher role on Application Insights, which C6's OpenTelemetry check (task 06) and C8's telemetry checks need. A deployment that lacks it needs the grant run once by you: the playbook has the one-time command for your own sign-in.
