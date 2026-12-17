# APEX demo script (coach)

- **Length:** 30 minutes
- **Audience:** event attendees, event owner and coaches
- **Presenter:** coach, live (no recording)

## Before the demo

- Use a prepared private repo with the kit imported via `Import-Kit.ps1` and the two official prerequisites plus all four APEX packages installed, verified with `/apex-health`. Keep `archetype/BRIEF.md` and `agent-output/university/` ready.
- Have a disposable demo setup ready, owned by the event owner: a shared services subscription with ALZ-lite deployed and a workload subscription vended into it, using the same `foundation` and `vending` stages from the pre-hackathon setup. Confirm the `azd` environment is the intended one and the preview is understood.
- Plan the cost and the cleanup. A live deployment adds the archetype rate (about $1.83 per hour, of which the SQL MI is about $0.67) to the [cost estimate](../facilitator/cost-estimate.md). Remove it afterwards with the `teardown` stage (see [cleanup](../facilitator/cleanup.md)), using the demo subscription's member index and suffix.
- Close terminals and browser tabs that could reveal credentials, tenant or subscription IDs, private email addresses or unrelated resources. Use placeholders when narrating inputs.
- Do not run `apex:deploy` (Step 6, routed through `APEX`) as the default deployment path. The member path is `apex-ops` for adaptation and review, then human-run `azd provision --preview` and `azd provision`, followed by APEX reconciliation of the external deployment.
- SQL MI provisioning can outlast this presentation. Start the live deployment during the demo; never start a second deployment to make the timing look better.

## Run of show

| Time | Section | Presenter actions and talking points |
|---|---|---|
| 00:00–03:00 | What APEX is | Describe APEX as an accelerator for turning a workload brief into reviewed architecture and deployment artifacts. The accelerator does not replace human decisions, challenger reviews or validation. |
| 03:00–07:00 | This workload | Open `archetype/BRIEF.md`. Explain the existing Corp spoke, private backends, public HTTPS web front end, managed identity, Entra-only SQL and the two documented public exceptions. The archetype creates the platform; C6/C7 modernize and go live with the application. |
| 07:00–15:00 | Steps 1–5 and challenger reviews | Walk the audience through the APEX run: **1.** turn the brief into explicit requirements; **2.** assess the workload and constraints; **3.** compare architecture choices and record ADRs; **4.** plan the implementation and validate governance; **5.** produce the implementation reference and Bicep. At each stage, show the challenger review, the question it tested, and the resulting decision or correction. Show the corresponding requirements, assessment, ADRs, plan and implementation reference in `agent-output/university/`. |
| 15:00–18:00 | Adapt, preview and explain | Show the `/apex-adapt-archetype` skill in built-in agent mode. It asks only for tenant ID, subscription ID and suffix, checks the vended spoke and governance, creates the `azd` environment, runs preflight and stops at `azd provision --preview`. Explain that the preview omits some resource types even though the template deploys them. |
| 18:00–20:00 | Start the live deployment | From `infra/bicep/university/`, run `azd provision`. Say: “The preview is the review gate; this command is the explicit deployment.” Point out that the pre- and post-provision hooks run their checks and write the deployment summary. |
| 20:00–28:00 | Read the deployment while it runs | Walk through the expected resource groups: App Service, ACR, SQL MI, Blob, Service Bus, Key Vault and monitoring. Explain that the MI may still be provisioning after the other resources are ready. Review the identities, private endpoints, central DNS, diagnostics, AHB and zone settings from the reviewed artifacts. |
| 28:00–30:00 | Verify and hand off | Show the deployment result if it has completed, have APEX reconcile and record Step 6 completion, then run `/apex-resume` for As-Built. If MI provisioning is still in progress, say so, leave the one deployment running, and show a previously verified deployment record rather than claiming success. Hand off to C6 and the modernization playbook. |

## Presenter notes

- Keep the distinction clear: APEX produced and reviewed the archetype; `azd` applies it. The default event path is not an autonomous agent deployment.
- Show the reviewer feedback and how the team resolved it; do not present generated output as correct merely because it was generated.
- The app is not modernized or deployed by this demo. The kit's application code remains the attendee's responsibility.
- The live demo must use an approved, disposable environment. Nothing in this repository deploys it for you.
