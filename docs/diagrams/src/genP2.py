"""OIDC trust, environment guard and pipeline profile scopes."""

import os
import sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *([Path(root) / "skills/apex-python-diagrams/scripts",
       Path(root) / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
       Path(root).parent / "apex-diagrams/skills/apex-python-diagrams/scripts"] if root else []),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot/installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins/apex-diagrams/skills/apex-python-diagrams/scripts",
    repo / ".github/skills/apex-python-diagrams/scripts",
]
scripts = next((p for p in candidates if (p / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("APEX diagrams skill not found")
sys.path.insert(0, str(scripts))

from dlib import add, dataflow_key, finish, flow, reset, tile, zone

reset()
add(zone(30, 72, 1860, 330, "OIDC sign-in chain", kind="group", zone_id="oidc-chain"))
add(tile(160, 200, "gh", "GitHub job", node_id="github-job", parent_id="oidc-chain",
         sublabel="Read contents; request OIDC", max_w=220))
add(tile(520, 200, "gh", "gh-lab environment", node_id="environment", parent_id="oidc-chain",
         sublabel="Branch policy; review gate", max_w=240))
add(tile(880, 200, "entra", "Microsoft Entra ID", node_id="issuer", parent_id="oidc-chain",
         sublabel="Trusts GitHub OIDC subject", max_w=220))
add(tile(1600, 200, "pol", "Fail-closed guard", node_id="guard", parent_id="oidc-chain",
         sublabel="Allowlist, denylist and MG prefix", max_w=240))
add(tile(1240, 200, "mi", "Federated UAMI", node_id="uami", parent_id="oidc-chain",
         sublabel="Short-lived; no stored secret", max_w=220))

add(flow([(160, 200), (520, 200)], step=1, style="sync",
         source_id="github-job", target_id="environment", label="OIDC subject"))
add(flow([(520, 200), (880, 200)], step=2, style="sync",
         source_id="environment", target_id="issuer", label="token request"))
add(flow([(880, 200), (1240, 200)], step=3, style="sync",
         source_id="issuer", target_id="uami", label="federated trust"))
add(flow([(1240, 200), (1600, 200)], step=4, style="sync",
         source_id="uami", target_id="guard", label="validate scope"))

add(zone(30, 420, 900, 430, "Member profile", kind="sub", zone_id="member-profile",
         subtitle="Own private repo; own workload subscription"))
add(tile(220, 550, "user", "Member", node_id="member", parent_id="member-profile",
         sublabel="Runs whatif and member stages", max_w=220))
add(tile(520, 550, "rg", "rg-cicd", node_id="member-rg", parent_id="member-profile",
         sublabel="id-factory-pipeline", max_w=200))
add(tile(760, 550, "sub", "Workload subscription", node_id="member-sub", parent_id="member-profile",
         sublabel="Owner only; no management groups", max_w=240))
add(tile(520, 720, "pol", "Member teardown", node_id="member-teardown", parent_id="member-profile",
         sublabel="Removes datacenter and spoke", max_w=230))

add(zone(990, 420, 900, 430, "Platform lead profile", kind="sub", zone_id="lead-profile",
         subtitle="Team lead repo; shared and member subscriptions"))
add(tile(1180, 550, "user", "Platform lead", node_id="lead", parent_id="lead-profile",
         sublabel="Runs foundation and vending", max_w=220))
add(tile(1480, 550, "rg", "rg-cicd", node_id="lead-rg", parent_id="lead-profile",
         sublabel="id-factory-pipeline", max_w=200))
add(tile(1760, 550, "sub", "Shared subscription", node_id="lead-sub", parent_id="lead-profile",
         sublabel="Root or sandbox parent Owner", max_w=250))
add(zone(1360, 650, 250, 140, "Private roster", kind="group", zone_id="roster",
         parent_id="lead-profile", subtitle="Environment secret only"))

add(flow([(220, 550), (520, 550)], step=5, style="async",
         source_id="member", target_id="member-rg", label="profile"))
add(flow([(520, 550), (760, 550)], step=6, style="async",
         source_id="member-rg", target_id="member-sub", label="scope"))
add(flow([(1180, 550), (1480, 550)], step=7, style="async",
         source_id="lead", target_id="lead-rg", label="profile"))
add(flow([(1480, 550), (1760, 550)], step=8, style="async",
         source_id="lead-rg", target_id="lead-sub", label="scope"))
add(flow([(1480, 616), (1480, 635), (1640, 635), (1640, 720), (1610, 720)], step=9, style="sync",
         source_id="lead-rg", target_id="roster"))

add(dataflow_key(
    30, 918, 1860,
    [
        (1, "GitHub requests a short-lived OIDC token for the repository/environment."),
        (2, "The gh-lab environment applies branch policy and optional human approval."),
        (3, "Azure trusts the repository/environment subject and federates the UAMI."),
        (4, "The guard fails closed before scripts touch any subscription."),
        (5, "The member selects the member pipeline profile."),
        (6, "Member UAMI is Owner in one workload subscription only."),
        (7, "The team lead selects the platform lead profile."),
        (8, "Lead scope: Tenant Root or sandbox parent plus assigned subscriptions."),
        (9, "Tenant, subscription, client, roster and object values stay in environment secrets."),
    ],
    title="Trust and scope (identifiers are omitted)",
    cols=3,
))

out = Path(os.environ.get("DIAGRAM_OUT", repo / "diagram-out"))
finish("diagram-14-pipeline-sign-in",
       "OIDC trust, environment guards and pipeline profile scopes",
       out_dir=out, footer="Partner Modernization Factory",
       description="No stored secret: GitHub OIDC federates a UAMI and the guard validates the requested scope.",
       style="aac")
