# Accepted Lab Security Risks

These findings were reviewed in the context of the isolated hackathon lab and accepted by the repository owner as intentional. This is not a production security baseline. Do not add credentials, tokens, or other secret values to this record.

| Finding | Scope and acceptance | Revisit when |
|---|---|---|
| Roster-derived workflow output handling in `.github/actions/platform-session/action.yml`, `.github/workflows/platform.yml`, and `scripts/Initialize-PlatformPipeline.ps1`. | Accepted for the lab workflow and its roster-driven setup. | The workflow is reused outside the lab or roster/output trust boundaries change. |
| Shared lab credential defaults in `scripts/Deploy-Datacenter.ps1` and `db/perf-kit/PerfKit.psm1`. | Accepted only for isolated lab resources; this does not accept or exempt actual secrets. | Credentials are reused outside the lab or the resources are exposed beyond the intended lab access boundary. |
| Mutable tool downloads in the elevated bootstrap `infra/datacenter/scripts/Install-DevTools.ps1`. | Accepted for the lab bootstrap and its intended execution environment. | The script is used outside the lab or its privilege, download, or trust boundaries change. |
| Current Azure CLI ARM token passed to `vm-app01` during Arc onboarding in `scripts/Connect-DatacenterArc.ps1` and `infra/datacenter/scripts/Connect-AppArc.ps1`. | Accepted only for isolated lab onboarding. The token carries the current Azure CLI principal's permissions; it is not inherently the GitHub Actions pipeline identity. No token value is recorded here. | The identity, its permission scope, the VM administrator trust boundary, or the onboarding environment changes. |

Any real secret or credential discovered remains actionable. A changed scope or environment requires reassessing the relevant finding.
