"""
Core schema, Godot 4 `.tres` serializer, Godot Mod Loader packager, and validator
for Mind Crippling Entertainment: The Suite (MCE: The Suite).

Zero external dependencies — Python 3.9+ standard library only.
"""

from __future__ import annotations

import json
import re
import shutil
import zipfile
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Tuple


def default_calver(commit: int = 0) -> str:
    today = date.today()
    return f"{today.year}.{today.month:02d}.{today.day:02d}.{max(0, int(commit))}"


APP_VERSION: str = default_calver(0)


# =============================================================================
# Enums matching res://fireworks/base_firework.gd, firework_effect_entry.gd,
# and res://dmx/base_dmx_fixture.gd in Mind Crippling Entertainment: The Suite
# =============================================================================

FIREWORK_TYPES: List[Tuple[int, str]] = [
    (0, "Shell"),
    (1, "Comet"),
    (2, "Mine"),
    (3, "Cake"),
    (4, "Fountain"),
    (5, "Roman Candle"),
    (6, "Slice"),
    (7, "Single Shot"),
    (8, "Gerb"),
    (9, "Wheel"),
    (10, "Lance"),
    (11, "Rocket"),
    (12, "Waterfall"),
    (13, "Strobe Pot"),
    (14, "Custom"),
]

HAZARD_CLASSES: List[Tuple[int, str]] = [
    (0, "1.3G Display / Professional"),
    (1, "1.4G Consumer"),
    (2, "1.4G Pro (Articles Pyrotechnic)"),
    (3, "1.4S Close-Proximity / Theatrical"),
    (4, "1.1G Mass-Explosion / Heavy Salute"),
]

SIZE_UNITS: List[Tuple[int, str]] = [
    (0, "Inches"),
    (1, "Millimeters"),
]

FIRING_PATTERNS: List[Tuple[int, str]] = [
    (0, "Single"),
    (1, "Straight Up"),
    (2, "Fan"),
    (3, "Z-Shape"),
    (4, "W-Shape"),
    (5, "V-Shape"),
    (6, "Salvo"),
    (7, "Finale Volley"),
]

EFFECT_SHAPES: List[Tuple[int, str]] = [
    (0, "Peony"),
    (1, "Chrysanthemum"),
    (2, "Willow"),
    (3, "Brocade"),
    (4, "Palm"),
    (5, "Ring"),
    (6, "Crossette"),
    (7, "Strobe"),
    (8, "Crackle"),
    (9, "Salute"),
    (10, "Comet Tail"),
    (11, "Mine Fan"),
    (12, "Fountain Plume"),
    (13, "Whistle"),
    (14, "Custom"),
]

DMX_FIXTURE_TYPES: List[Tuple[int, str]] = [
    (0, "Moving Head Beam"),
    (1, "Moving Head Spot (Gobo)"),
    (2, "Moving Head Wash"),
    (3, "Strobe"),
    (4, "LED Par Can / Wash"),
    (5, "Audience Blinder"),
    (6, "Laser Beam / Projector"),
    (7, "Custom"),
]

ASSET_CATEGORIES: List[str] = [
    "models",      # Custom 3D .glb / .gltf / .tscn models
    "textures",    # Terrain textures, custom gobos, custom icons (.png/.jpg/.webp)
    "audio",       # Custom sound effects (.wav/.ogg/.mp3)
    "ilda",        # Custom ILDA laser presets (.json/.ild)
]


# =============================================================================
# Data Models
# =============================================================================

@dataclass
class ModProjectMeta:
    author: str = "MyStudio"
    mod_name: str = "CustomShowPack"
    version: str = field(default_factory=lambda: default_calver(0))
    compatible_game_version: str = field(default_factory=lambda: default_calver(0))
    description: str = "Custom fireworks, DMX fixtures, and show assets for MCE: The Suite."
    website_url: str = ""
    license_name: str = "MIT"

    @property
    def mod_id(self) -> str:
        a = slugify_pascal(self.author) or "Author"
        n = slugify_pascal(self.mod_name) or "ModPack"
        return f"{a}-{n}"


@dataclass
class FireworkEffectSpec:
    effect_name: str = "Gold Brocade Crown"
    effect_description: str = "Wide drooping gold willow tendrils."
    effect_duration: float = 4.0
    start_delay: float = 0.0
    effect_shape: int = 3  # BROCADE
    primary_color_hex: str = "#ffd159"
    secondary_color_hex: str = "#fff0a6"
    spread_radius_m: float = 28.0


@dataclass
class FireworkSpec:
    slug: str = "3in_custom_shell"
    firework_name: str = '3" Custom Gold Crown Shell'
    maker: str = "MyStudio Pyro"
    part_number: str = "MOD-SH3-001"
    tags: List[str] = field(default_factory=lambda: ["shell", "gold", "custom"])
    firework_type: int = 0
    custom_type_name: str = ""
    hazard_class: int = 0
    has_comet_component: bool = True
    has_mine_component: bool = False
    effect_description: str = "Custom aerial display shell with bright gold break."
    lift_time: float = 2.4
    effect_duration: float = 4.0
    prefire_delay: float = 0.0
    burst_height_m: float = 80.0
    safety_distance_m: float = 65.0
    shot_size: float = 3.0
    size_unit: int = 0
    shot_count: int = 1
    firing_pattern: int = 0
    fan_angle_deg: float = 0.0
    shot_interval_sec: float = 0.0
    dim_w: float = 0.08
    dim_h: float = 0.095
    dim_d: float = 0.08
    net_explosive_weight_g: float = 130.0
    accent_color_hex: str = "#ffc740"
    effects: List[FireworkEffectSpec] = field(default_factory=lambda: [FireworkEffectSpec()])


@dataclass
class DmxFixtureSpec:
    slug: str = "custom_beam_spot"
    fixture_name: str = "Custom Moving Head Beam 300"
    maker: str = "MyStudio Lighting"
    model_number: str = "MOD-MH300"
    tags: List[str] = field(default_factory=lambda: ["moving_head", "beam", "rgb", "custom"])
    description: str = "High-output custom moving head beam fixture."
    fixture_type: int = 0
    custom_type_name: str = ""
    channel_footprint: int = 12
    channel_map: List[str] = field(
        default_factory=lambda: ["Dimmer", "Red", "Green", "Blue", "Pan", "Tilt", "Strobe", "Zoom", "Gobo", "Prism", "Speed", "Reset"]
    )
    has_dimmer: bool = True
    has_color_rgb: bool = True
    has_pan_tilt: bool = True
    has_gobo: bool = True
    has_strobe: bool = True
    has_zoom: bool = True
    has_prism: bool = False
    is_ambient_flood: bool = False
    pan_range_deg: float = 540.0
    tilt_range_deg: float = 270.0
    min_beam_angle_deg: float = 3.0
    max_beam_angle_deg: float = 24.0
    default_beam_angle_deg: float = 8.0
    beam_range_m: float = 60.0
    max_light_energy: float = 12.0
    beam_opacity: float = 0.55
    max_strobe_hz: float = 20.0
    default_color_hex: str = "#bfe6ff"
    accent_color_hex: str = "#8c6bfa"
    dim_w: float = 0.42
    dim_h: float = 0.58
    dim_d: float = 0.38


@dataclass
class ImportedAssetSpec:
    category: str  # "models" | "textures" | "audio" | "ilda"
    source_path: str
    target_filename: str


@dataclass
class ModProject:
    meta: ModProjectMeta = field(default_factory=ModProjectMeta)
    fireworks: List[FireworkSpec] = field(default_factory=list)
    dmx_fixtures: List[DmxFixtureSpec] = field(default_factory=list)
    assets: List[ImportedAssetSpec] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ModProject":
        meta = ModProjectMeta(**data.get("meta", {}))
        fws: List[FireworkSpec] = []
        for f in data.get("fireworks", []):
            effs = [FireworkEffectSpec(**e) for e in f.get("effects", [])]
            f_copy = dict(f)
            f_copy["effects"] = effs
            fws.append(FireworkSpec(**f_copy))
        dmxs = [DmxFixtureSpec(**d) for d in data.get("dmx_fixtures", [])]
        assets = [ImportedAssetSpec(**a) for a in data.get("assets", [])]
        return cls(meta=meta, fireworks=fws, dmx_fixtures=dmxs, assets=assets)


# =============================================================================
# Helpers & Godot 4 .tres Serializers
# =============================================================================

def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return s or "item"


def slugify_pascal(text: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", text.strip())
    return "".join(p[:1].upper() + p[1:] for p in parts)


def gd_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def hex_to_gd_color(hex_str: str) -> str:
    h = (hex_str or "#ffffff").strip().lstrip("#")
    if len(h) != 6:
        h = "ffffff"
    try:
        r = int(h[0:2], 16) / 255.0
        g = int(h[2:4], 16) / 255.0
        b = int(h[4:6], 16) / 255.0
    except ValueError:
        r, g, b = 1.0, 1.0, 1.0
    return f"Color({r:.4f}, {g:.4f}, {b:.4f}, 1)"


def gd_packed_strings(items: List[str]) -> str:
    cleaned = [f'"{gd_escape(x.strip())}"' for x in items if x.strip()]
    return f"PackedStringArray({', '.join(cleaned)})"


def serialize_firework_tres(fw: FireworkSpec, mod_id: str) -> str:
    fw_slug = slugify(fw.slug or fw.firework_name)
    fw_id = f"{mod_id}:{fw_slug}"
    effects = fw.effects if fw.effects else [FireworkEffectSpec()]
    load_steps = 3 + len(effects)

    lines: List[str] = [
        f'[gd_resource type="Resource" script_class="BaseFirework" load_steps={load_steps} format=3]',
        "",
        '[ext_resource type="Script" path="res://fireworks/base_firework.gd" id="1_base_fw"]',
        '[ext_resource type="Script" path="res://fireworks/firework_effect_entry.gd" id="2_effect"]',
        "",
    ]

    sub_refs: List[str] = []
    for idx, eff in enumerate(effects, start=1):
        sub_id = f"Effect_{idx}"
        sub_refs.append(f'SubResource("{sub_id}")')
        lines.extend([
            f'[sub_resource type="Resource" id="{sub_id}"]',
            'script = ExtResource("2_effect")',
            f'effect_name = "{gd_escape(eff.effect_name)}"',
            f'effect_description = "{gd_escape(eff.effect_description)}"',
            f"effect_duration = {eff.effect_duration:.2f}",
            f"start_delay = {eff.start_delay:.2f}",
            f"effect_shape = {int(eff.effect_shape)}",
            f"primary_color = {hex_to_gd_color(eff.primary_color_hex)}",
            f"secondary_color = {hex_to_gd_color(eff.secondary_color_hex)}",
            f"spread_radius_m = {eff.spread_radius_m:.2f}",
            "",
        ])

    lines.extend([
        "[resource]",
        'script = ExtResource("1_base_fw")',
        f'firework_id = "{gd_escape(fw_id)}"',
        f'firework_name = "{gd_escape(fw.firework_name)}"',
        f'maker = "{gd_escape(fw.maker)}"',
        f'part_number = "{gd_escape(fw.part_number)}"',
        f'mod_source = "{gd_escape(mod_id)}"',
        f"tags = {gd_packed_strings(fw.tags)}",
        f"firework_type = {int(fw.firework_type)}",
        f'custom_type_name = "{gd_escape(fw.custom_type_name)}"',
        f"hazard_class = {int(fw.hazard_class)}",
        f"has_comet_component = {'true' if fw.has_comet_component else 'false'}",
        f"has_mine_component = {'true' if fw.has_mine_component else 'false'}",
        f'effect_description = "{gd_escape(fw.effect_description)}"',
        f'effects = Array[ExtResource("2_effect")]([{", ".join(sub_refs)}])',
        f"lift_time = {fw.lift_time:.2f}",
        f"effect_duration = {fw.effect_duration:.2f}",
        f"prefire_delay = {fw.prefire_delay:.2f}",
        f"burst_height_m = {fw.burst_height_m:.2f}",
        f"safety_distance_m = {fw.safety_distance_m:.2f}",
        f"shot_size = {fw.shot_size:.2f}",
        f"size_unit = {int(fw.size_unit)}",
        f"shot_count = {int(fw.shot_count)}",
        f"firing_pattern = {int(fw.firing_pattern)}",
        f"fan_angle_deg = {fw.fan_angle_deg:.2f}",
        f"shot_interval_sec = {fw.shot_interval_sec:.2f}",
        f"item_dimensions_m = Vector3({fw.dim_w:.3f}, {fw.dim_h:.3f}, {fw.dim_d:.3f})",
        f"net_explosive_weight_g = {fw.net_explosive_weight_g:.1f}",
        f"accent_color = {hex_to_gd_color(fw.accent_color_hex)}",
        "",
    ])
    return "\n".join(lines)


def serialize_dmx_fixture_tres(fx: DmxFixtureSpec, mod_id: str) -> str:
    fx_slug = slugify(fx.slug or fx.fixture_name)
    fx_id = f"{mod_id}:{fx_slug}"
    lines: List[str] = [
        '[gd_resource type="Resource" script_class="BaseDmxFixture" load_steps=2 format=3]',
        "",
        '[ext_resource type="Script" path="res://dmx/base_dmx_fixture.gd" id="1_base_dmx"]',
        "",
        "[resource]",
        'script = ExtResource("1_base_dmx")',
        f'fixture_id = "{gd_escape(fx_id)}"',
        f'fixture_name = "{gd_escape(fx.fixture_name)}"',
        f'maker = "{gd_escape(fx.maker)}"',
        f'model_number = "{gd_escape(fx.model_number)}"',
        f'mod_source = "{gd_escape(mod_id)}"',
        f"tags = {gd_packed_strings(fx.tags)}",
        f'description = "{gd_escape(fx.description)}"',
        f"fixture_type = {int(fx.fixture_type)}",
        f'custom_type_name = "{gd_escape(fx.custom_type_name)}"',
        f"channel_footprint = {max(1, min(64, int(fx.channel_footprint)))}",
        f"channel_map = {gd_packed_strings(fx.channel_map)}",
        f"has_dimmer = {'true' if fx.has_dimmer else 'false'}",
        f"has_color_rgb = {'true' if fx.has_color_rgb else 'false'}",
        f"has_pan_tilt = {'true' if fx.has_pan_tilt else 'false'}",
        f"has_gobo = {'true' if fx.has_gobo else 'false'}",
        f"has_strobe = {'true' if fx.has_strobe else 'false'}",
        f"has_zoom = {'true' if fx.has_zoom else 'false'}",
        f"has_prism = {'true' if fx.has_prism else 'false'}",
        f"is_ambient_flood = {'true' if fx.is_ambient_flood else 'false'}",
        f"pan_range_deg = {fx.pan_range_deg:.1f}",
        f"tilt_range_deg = {fx.tilt_range_deg:.1f}",
        f"min_beam_angle_deg = {fx.min_beam_angle_deg:.1f}",
        f"max_beam_angle_deg = {fx.max_beam_angle_deg:.1f}",
        f"default_beam_angle_deg = {fx.default_beam_angle_deg:.1f}",
        f"beam_range_m = {fx.beam_range_m:.1f}",
        f"max_light_energy = {fx.max_light_energy:.2f}",
        f"beam_opacity = {fx.beam_opacity:.2f}",
        f"max_strobe_hz = {fx.max_strobe_hz:.1f}",
        f"default_color = {hex_to_gd_color(fx.default_color_hex)}",
        f"fixture_dimensions_m = Vector3({fx.dim_w:.3f}, {fx.dim_h:.3f}, {fx.dim_d:.3f})",
        f"accent_color = {hex_to_gd_color(fx.accent_color_hex)}",
        "",
    ]
    return "\n".join(lines)


def serialize_manifest_json(meta: ModProjectMeta) -> str:
    payload = {
        "name": slugify_pascal(meta.mod_name) or "ModPack",
        "namespace": slugify_pascal(meta.author) or "Author",
        "version_number": meta.version.strip() or "1.0.0",
        "description": meta.description.strip(),
        "website_url": meta.website_url.strip(),
        "dependencies": [],
        "extra": {
            "godot": {
                "authors": [meta.author.strip() or "Author"],
                "optional_dependencies": [],
                "compatible_game_version": [meta.compatible_game_version.strip() or "2026.12.26.0"],
                "compatible_mod_loader_version": ["6.2.0", "7.0.0"],
                "incompatibilities": [],
                "load_before": [],
                "tags": ["fireworks", "dmx", "mce-the-suite"],
                "config_schema": {},
                "description_rich": meta.description.strip(),
                "image": None,
            }
        },
    }
    return json.dumps(payload, indent=2) + "\n"


def serialize_mod_main_gd(meta: ModProjectMeta) -> str:
    mod_id = meta.mod_id
    return f'''extends Node

## Auto-generated by MCE: The Suite Mod Creator
## Mod ID: {mod_id}

const MOD_DIR: String = "{mod_id}"
const LOG_NAME: String = "{mod_id}:Main"


func _init() -> void:
\tModLoaderLog.info("Initializing {mod_id} v{meta.version}", LOG_NAME)


func _ready() -> void:
\t# FireworkRegistry automatically discovers `.tres` items under:
\t#   res://mods-unpacked/{mod_id}/fireworks/
\t# DmxFixtureRegistry automatically discovers `.tres` items under:
\t#   res://mods-unpacked/{mod_id}/dmx/
\tvar fw_reg: Node = get_node_or_null("/root/FireworkRegistry")
\tif fw_reg != null and fw_reg.has_method("register_firework_directory"):
\t\tfw_reg.call("register_firework_directory", "res://mods-unpacked/%s/fireworks" % MOD_DIR, MOD_DIR)

\tvar dmx_reg: Node = get_node_or_null("/root/DmxFixtureRegistry")
\tif dmx_reg != null and dmx_reg.has_method("register_fixture_directory"):
\t\tdmx_reg.call("register_fixture_directory", "res://mods-unpacked/%s/dmx" % MOD_DIR, MOD_DIR)

\tModLoaderLog.info("Loaded {mod_id} successfully!", LOG_NAME)
'''


# =============================================================================
# Validation & Mod Pack Exporter (Unpacked folder + Mod Loader .zip)
# =============================================================================

def validate_project(project: ModProject) -> List[str]:
    issues: List[str] = []
    if not project.meta.author.strip():
        issues.append("Author name is required.")
    if not project.meta.mod_name.strip():
        issues.append("Mod Name is required.")
    if not re.match(r"^\d{4}\.\d{1,2}\.\d{1,2}\.\d+$", project.meta.version.strip()):
        issues.append("Mod Version should use Year.Month.Day.Commit format (e.g. 2026.12.26.0).")

    seen_fw: set[str] = set()
    for fw in project.fireworks:
        s = slugify(fw.slug or fw.firework_name)
        if s in seen_fw:
            issues.append(f"Duplicate firework slug: '{s}'")
        seen_fw.add(s)
        if not fw.firework_name.strip():
            issues.append(f"Firework '{s}' is missing a display name.")
        if fw.shot_count < 1:
            issues.append(f"Firework '{fw.firework_name}' shot_count must be >= 1.")

    seen_dmx: set[str] = set()
    for fx in project.dmx_fixtures:
        s = slugify(fx.slug or fx.fixture_name)
        if s in seen_dmx:
            issues.append(f"Duplicate DMX fixture slug: '{s}'")
        seen_dmx.add(s)
        if not fx.fixture_name.strip():
            issues.append(f"DMX fixture '{s}' is missing a display name.")
        if fx.channel_footprint < 1 or fx.channel_footprint > 64:
            issues.append(f"DMX fixture '{fx.fixture_name}' channel_footprint must be 1..64.")

    for asset in project.assets:
        if not Path(asset.source_path).exists():
            issues.append(f"Missing imported asset file: {asset.source_path}")

    return issues


def export_mod_package(project: ModProject, output_dir: Path, create_zip: bool = True) -> Tuple[Path, Path | None]:
    """
    Exports the mod into `<output_dir>/mods-unpacked/<Author-ModName>/` and optionally
    creates a Godot Mod Loader-ready `<output_dir>/<Author-ModName>-<version>.zip`.
    """
    mod_id = project.meta.mod_id
    unpacked_root = output_dir / "mods-unpacked" / mod_id
    if unpacked_root.exists():
        shutil.rmtree(unpacked_root)
    unpacked_root.mkdir(parents=True, exist_ok=True)

    # 1. manifest.json & mod_main.gd
    (unpacked_root / "manifest.json").write_text(serialize_manifest_json(project.meta), encoding="utf-8")
    (unpacked_root / "mod_main.gd").write_text(serialize_mod_main_gd(project.meta), encoding="utf-8")

    # 2. Fireworks (.tres)
    if project.fireworks:
        fw_dir = unpacked_root / "fireworks"
        fw_dir.mkdir(parents=True, exist_ok=True)
        for fw in project.fireworks:
            fname = slugify(fw.slug or fw.firework_name) + ".tres"
            (fw_dir / fname).write_text(serialize_firework_tres(fw, mod_id), encoding="utf-8")

    # 3. DMX Fixtures (.tres)
    if project.dmx_fixtures:
        dmx_dir = unpacked_root / "dmx"
        dmx_dir.mkdir(parents=True, exist_ok=True)
        for fx in project.dmx_fixtures:
            fname = slugify(fx.slug or fx.fixture_name) + ".tres"
            (dmx_dir / fname).write_text(serialize_dmx_fixture_tres(fx, mod_id), encoding="utf-8")

    # 4. Imported Assets (models, textures, audio, ilda)
    for asset in project.assets:
        src = Path(asset.source_path)
        if not src.exists():
            continue
        cat = asset.category if asset.category in ASSET_CATEGORIES else "assets"
        dest_dir = unpacked_root / cat
        dest_dir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest_dir / asset.target_filename)

    # 5. Optional Mod Loader ZIP (`mods-unpacked/<ModID>/...`)
    zip_path: Path | None = None
    if create_zip:
        zip_path = output_dir / f"{mod_id}-{project.meta.version.strip() or '1.0.0'}.zip"
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for file_path in sorted(unpacked_root.rglob("*")):
                if file_path.is_file():
                    arcname = file_path.relative_to(output_dir).as_posix()
                    zf.write(file_path, arcname)

    return unpacked_root, zip_path
