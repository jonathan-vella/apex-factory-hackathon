"""Generate the MI link migration and cutover diagram in AAC style."""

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
    30, 82, 480, 735,
    "1  Prepare and seed",
    kind="onprem", zone_id="source",
    subtitle="Before cutover",
))
add(tile(155, 210, "sqls", "Source SQL Server", node_id="source-sql", parent_id="source", sublabel="vm-app01; read/write", max_w=220))
add(tile(155, 350, "app", "Legacy IIS app", node_id="legacy-app", parent_id="source", sublabel="Writes to source", max_w=220))
add(tile(155, 490, "vm", "vm-dev01", node_id="dev-vm", parent_id="source", sublabel="Modernization and validation", max_w=220))
add(tile(155, 630, "arc", "Azure Arc", node_id="arc", parent_id="source", sublabel="Assessment and migration portal", max_w=220))

add(zone(
    540, 82, 840, 735,
    "2  Replicate and validate",
    kind="sub", zone_id="replication",
    subtitle="MI link; read-only replica",
))
add(tile(680, 210, "fw", "Hub firewall", node_id="firewall", parent_id="replication", sublabel="Replication policy", max_w=210))
add(tile(930, 210, "sqlmi", "SQL Managed Instance", node_id="sqlmi-replica", parent_id="replication", sublabel="Read-only replica", max_w=240))
add(tile(1180, 210, "mi", "Directory identity", node_id="directory-identity", parent_id="replication", sublabel="id-sqlmi-directory", max_w=220))

add(flow([(265, 210), (540, 210), (540, 210), (590, 210)], step=1, style="sync", source_id="source-sql", target_id="firewall", label="TCP 5022 / 11000-11999"))
add(flow([(790, 210), (930, 210)], step=2, style="sync", source_id="firewall", target_id="sqlmi-replica", label="Real-time replication"))
add(flow([(1040, 210), (1180, 210)], step=3, style="sync", source_id="sqlmi-replica", target_id="directory-identity", label="Directory lookup"))

add(zone(
    570, 330, 780, 160,
    "Validation gate",
    kind="rg", zone_id="validation", parent_id="replication",
))
add(tile(700, 400, "sqls", "Compare source", node_id="compare-source", parent_id="validation", sublabel="Row counts and checksums", max_w=220))
add(tile(930, 400, "sqlmi", "Check replica", node_id="check-replica", parent_id="validation", sublabel="Objects and lag", max_w=220))
add(tile(1160, 400, "mon", "Go / no-go", node_id="go-no-go", parent_id="validation", sublabel="Counts, objects and lag", max_w=220))
add(flow([(810, 400), (930, 400)], step=4, style="sync", source_id="compare-source", target_id="check-replica"))
add(flow([(1040, 400), (1160, 400)], step=5, style="sync", source_id="check-replica", target_id="go-no-go"))

add(zone(
    570, 520, 780, 220,
    "Pre-cutover abort",
    kind="onprem", zone_id="abort", parent_id="replication",
))
add(tile(720, 620, "arc", "Cancel migration", node_id="cancel", parent_id="abort", sublabel="No source rollback required", max_w=220))
add(tile(990, 620, "sqlmi", "Delete MI copy", node_id="delete-copy", parent_id="abort", sublabel="Only when a copy remains", max_w=220))
add(tile(1220, 620, "sqlmi", "Restart MI link", node_id="reseed", parent_id="abort", sublabel="Source stays read/write", max_w=220))
add(flow([(830, 620), (990, 620)], step=6, style="async", source_id="cancel", target_id="delete-copy", label="Abort before cutover"))
add(flow([(1100, 620), (1220, 620)], step=7, style="async", source_id="delete-copy", target_id="reseed", label="Clean reseed"))

add(zone(
    1390, 82, 500, 735,
    "3  Planned cutover and go live",
    kind="rg", zone_id="cutover",
    subtitle="C7, after validation",
))
add(tile(1500, 210, "sqls", "Stop source writers", node_id="stop-writers", parent_id="cutover", sublabel="Legacy app and vm-dev01", max_w=220))
add(tile(1500, 350, "sqlmi", "Cut over SQL MI", node_id="sqlmi-live", parent_id="cutover", sublabel="Sole live read/write copy", max_w=220))
add(tile(1500, 490, "kv", "Write database secret", node_id="kv-secret", parent_id="cutover", sublabel="DB connection secret", max_w=180))
add(tile(1500, 630, "app", "App Service app", node_id="app-service", parent_id="cutover", sublabel="Modernized image; C7", max_w=220))

add(flow([(1188, 400), (1325, 400), (1325, 310), (1370, 310), (1370, 210), (1472, 210)], step=8, style="sync", source_id="go-no-go", target_id="stop-writers"))
add(flow([(1528, 210), (1670, 210), (1670, 350), (1528, 350)], step=9, style="sync", source_id="stop-writers", target_id="sqlmi-live"))
add(flow([(1528, 350), (1670, 350), (1670, 490), (1528, 490)], step=10, style="sync", source_id="sqlmi-live", target_id="kv-secret"))
add(flow([(1528, 490), (1670, 490), (1670, 630), (1528, 630)], step=11, style="sync", source_id="kv-secret", target_id="app-service"))

add(dataflow_key(
    30, 918, 1860,
    [
        (1, "Prepare source; start the MI link."),
        (2, "The real-time replica seeds through the hub firewall."),
        (3, "SQL MI uses the shared directory identity."),
        (4, "Validate counts, checksums, objects and lag."),
        (5, "Proceed only when validation passes."),
        (6, "A pre-cutover abort cancels and cleans the MI copy."),
        (7, "Restart the link to reseed; source stays read/write."),
        (8, "Stop all writers and confirm no lag."),
        (9, "The portal cutover removes the link."),
        (10, "Create the app DB user; write the Entra DB secret."),
        (11, "Switch App Service to the C6 image."),
    ],
    title="C7 cutover sequence (abort before cutover is not post-cutover rollback)",
    cols=4,
))

out = Path(os.environ.get("DIAGRAM_OUT", "diagram-out"))
finish(
    "diagram-10-migration-cutover",
    "MI link: prepare, replicate, validate and cut over",
    out_dir=out,
    footer="Partner Modernization Factory | C7",
    description="Separates pre-cutover abort and reseed from post-cutover go-live: C6 publishes the image, C7 makes the app live.",
    style="aac",
)
