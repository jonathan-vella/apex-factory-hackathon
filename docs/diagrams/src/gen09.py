"""Generate the identities, secrets and telemetry diagram in AAC style."""

import os
import sys
from pathlib import Path

root = os.environ.get("APEX_DIAGRAMS_ROOT") or os.environ.get("APEX_PLUGIN_ROOT") or os.environ.get("PLUGIN_ROOT")
copilot_home = Path(os.environ.get("COPILOT_HOME", Path.home() / ".copilot"))
repo = Path(__file__).resolve().parents[3]
candidates = [
    *(
        [
            Path(root) / "skills" / "apex-python-diagrams" / "scripts",
            Path(root) / "plugins" / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
            Path(root).parent / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
        ]
        if root else []
    ),
    *sorted((copilot_home / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    *sorted((Path.home() / ".copilot" / "installed-plugins").glob("*/apex-diagrams/skills/apex-python-diagrams/scripts")),
    repo / "plugins" / "apex-diagrams" / "skills" / "apex-python-diagrams" / "scripts",
    repo / ".github" / "skills" / "apex-python-diagrams" / "scripts",
]
scripts = next((path for path in candidates if (path / "dlib.py").is_file()), None)
if scripts is None:
    raise SystemExit("APEX diagrams skill not found.")
sys.path.insert(0, str(scripts))

from dlib import add, dataflow_key, finish, flow, reset, tile, zone


reset()

add(zone(
    30, 82, 1860, 810,
    "Microsoft Entra tenant",
    kind="group", zone_id="tenant",
    subtitle="Separate identities, credentials and execution locations",
))

add(zone(
    55, 145, 570, 360,
    "App Service workload identity",
    kind="sub", zone_id="app-zone", parent_id="tenant",
    subtitle="Cloud application; AZURE_CLIENT_ID selects this UAMI",
))
add(tile(170, 260, "app", "App Service", node_id="app", parent_id="app-zone", sublabel="Public HTTPS; no Easy Auth", max_w=210))
add(tile(430, 260, "mi", "id-university-<suffix>", node_id="app-identity", parent_id="app-zone", sublabel="User-assigned managed identity", max_w=240))
add(tile(170, 390, "kv", "Key Vault", node_id="kv", parent_id="app-zone", sublabel="DB connection secret", max_w=210))
add(tile(430, 390, "sqlmi", "SQL Managed Instance", node_id="sqlmi", parent_id="app-zone", sublabel="Contained app database user", max_w=230))

add(flow([(280, 260), (320, 260)], step=1, style="sync", source_id="app", target_id="app-identity", label="Uses UAMI"))
add(flow([(430, 324), (430, 350), (170, 350), (170, 362)], step=2, style="sync", source_id="app-identity", target_id="kv", label="Secrets User"))
add(flow([(458, 260), (590, 260), (590, 390), (458, 390)], step=3, style="sync", source_id="app-identity", target_id="sqlmi"))
add(flow([(280, 390), (320, 390)], step=4, style="sync", source_id="kv", target_id="sqlmi", label="DB target"))

add(tile(170, 590, "acr", "ACR", node_id="acr", parent_id="tenant", sublabel="AcrPull", max_w=210))
add(tile(430, 590, "blob", "Blob Storage", node_id="blob", parent_id="tenant", sublabel="Storage Blob Data Contributor", max_w=230))
add(tile(170, 730, "sb", "Service Bus", node_id="sb", parent_id="tenant", sublabel="Sender + Receiver", max_w=210))
add(tile(430, 730, "ai", "Application Insights", node_id="ai", parent_id="tenant", sublabel="Monitoring Metrics Publisher", max_w=230))


add(zone(
    665, 145, 590, 330,
    "SQL MI directory lookup identity",
    kind="sub", zone_id="directory-zone", parent_id="tenant",
    subtitle="Shared team infrastructure identity; not the app UAMI",
))
add(tile(790, 260, "mi", "id-sqlmi-directory", node_id="directory-identity", parent_id="directory-zone", sublabel="Shared in rg-management", max_w=240))
add(zone(970, 220, 220, 110, "Microsoft Graph", kind="group", zone_id="graph", parent_id="directory-zone", subtitle="Directory read permissions"))
add(tile(790, 390, "sqlmi", "SQL Managed Instance", node_id="sqlmi-directory", parent_id="directory-zone", sublabel="Primary user-assigned identity", max_w=230))
add(flow([(900, 260), (970, 260)], step=9, style="sync", source_id="directory-identity", target_id="graph"))
add(flow([(762, 260), (675, 260), (675, 390), (762, 390)], step=10, style="sync", source_id="directory-identity", target_id="sqlmi-directory"))

add(zone(
    665, 505, 590, 330,
    "Local development on vm-dev01",
    kind="onprem", zone_id="dev-zone", parent_id="tenant",
    subtitle="Development only",
))
add(tile(790, 620, "dev", "Contoso University", node_id="dev-app", parent_id="dev-zone", sublabel="Local ASP.NET app", max_w=230))
add(tile(1080, 620, "cli", "Member Azure CLI", node_id="azure-cli", parent_id="dev-zone", sublabel="Uses AzureCliCredential", max_w=250))
add(tile(790, 750, "sqls", "Source SQL Server", node_id="source-sql", parent_id="dev-zone", sublabel="vm-app01; SQL user secrets", max_w=230))
add(flow([(900, 620), (970, 620)], step=11, style="sync", source_id="dev-app", target_id="azure-cli", label="Member sign-in"))
add(flow([(790, 686), (790, 722)], step=12, style="private", source_id="dev-app", target_id="source-sql", label="Development only"))

add(zone(
    1295, 145, 595, 690,
    "Observability and public exceptions",
    kind="rg", zone_id="exceptions", parent_id="tenant",
))
add(tile(1470, 260, "ai", "Application Insights", node_id="appi", parent_id="exceptions", sublabel="Entra-authenticated", max_w=220))
add(tile(1700, 260, "law", "log-management", node_id="law", parent_id="exceptions", sublabel="Central Log Analytics", max_w=220))
add(tile(1470, 430, "app", "Public website", node_id="public-app", parent_id="exceptions", sublabel="HTTPS exception", max_w=220))
add(tile(1700, 430, "mon", "Azure Monitor", node_id="monitor", parent_id="exceptions", sublabel="Public ingestion/query", max_w=220))
add(flow([(1470, 232), (1470, 210), (1700, 210), (1700, 232)], step=13, style="tel", source_id="appi", target_id="law", label="Workspace binding"))
add(flow([(1498, 430), (1585, 430), (1585, 260), (1498, 260)], step=14, style="tel", source_id="public-app", target_id="appi", label="OpenTelemetry"))
add(flow([(1728, 260), (1830, 260), (1830, 430), (1728, 430)], step=15, style="tel", source_id="law", target_id="monitor"))

add(dataflow_key(
    30, 918, 1860,
    [
        (1, "The cloud app uses its UAMI."),
        (2, "The UAMI reads Key Vault secrets."),
        (3, "DefaultAzureCredential obtains SQL access."),
        (4, "The Key Vault secret identifies the target DB."),
        (9, "A separate UAMI performs SQL MI Graph lookup."),
        (10, "SQL MI uses the shared directory identity."),
        (11, "Development uses the member Azure CLI identity."),
        (12, "SQL login in user secrets is used only in Development."),
        (13, "Application Insights uses log-management."),
        (14, "The public app exports Entra-authenticated telemetry."),
        (15, "Monitor endpoints are public; local auth is off."),
    ],
    title="Identity and credential boundaries",
    cols=4,
))

out = Path(os.environ.get("DIAGRAM_OUT", "diagram-out"))
finish(
    "diagram-09-identities-secrets-telemetry",
    "Application identity, SQL MI directory identity and local development",
    out_dir=out,
    footer="Partner Modernization Factory | C7",
    description="Distinguishes app managed identity, shared SQL MI directory lookup identity, local Azure CLI identity and Development-only SQL login.",
    style="aac",
)
