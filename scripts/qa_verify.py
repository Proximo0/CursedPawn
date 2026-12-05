#!/usr/bin/env python3
"""QA gate for CursedPawn. Zero third-party dependencies.

Usage (from anywhere):  python3 scripts/qa_verify.py
Exit code 0 only if every check passes.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
RUST_SRC = REPO / "rust" / "src"
GODOT_DIR = REPO / "godot"
SCENES_DIR = GODOT_DIR / "scenes"
CARGO_MANIFEST = REPO / "rust" / "Cargo.toml"

GODOT_BUILTINS = {
    "Node", "Node2D", "Node3D", "Control", "CanvasLayer",
    "Camera2D", "Camera3D",
    "Sprite2D", "Sprite3D", "AnimatedSprite2D", "AnimatedSprite3D",
    "Label", "Label3D", "Button", "Panel", "TextureRect",
    "VBoxContainer", "HBoxContainer", "MarginContainer", "CenterContainer",
    "MeshInstance3D", "MultiMeshInstance3D", "CSGBox3D", "CSGMesh3D",
    "DirectionalLight3D", "OmniLight3D", "SpotLight3D", "WorldEnvironment",
    "CollisionObject3D", "CollisionShape3D", "StaticBody3D", "RigidBody3D",
    "CharacterBody3D", "Area3D", "RayCast3D", "ShapeCast3D",
    "CollisionObject2D", "CollisionShape2D", "StaticBody2D", "RigidBody2D",
    "CharacterBody2D", "Area2D",
    "Timer", "AnimationPlayer", "AudioStreamPlayer", "AudioStreamPlayer3D",
    "Path3D", "PathFollow3D", "NavigationRegion3D", "GridMap", "TileMap",
    "SubViewport", "SubViewportContainer",
}

RUST_CLASS_RE = re.compile(
    r"#\[derive\([^\]]*\bGodotClass\b[^\]]*\)\]\s*"
    r"(?:#\[[^\]]*\]\s*)*"
    r"(?:pub(?:\([^)]*\))?\s+)?struct\s+([A-Za-z_]\w*)",
    re.S,
)
NODE_TYPE_RE = re.compile(r'^\[node\b[^\]]*?\btype="([^"]+)"', re.M)
RES_PATH_RE = re.compile(r"res://[^\"'\s\])]+")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def rel(path: Path) -> str:
    return str(path.relative_to(REPO))


def check_rust_classes():
    if not RUST_SRC.is_dir():
        return False, f"missing {rel(RUST_SRC)}", set()
    classes = set()
    for f in sorted(RUST_SRC.rglob("*.rs")):
        classes.update(RUST_CLASS_RE.findall(read(f)))
    if not classes:
        return False, "no #[derive(GodotClass)] structs found", classes
    return True, f"{len(classes)} GodotClass struct(s): {', '.join(sorted(classes))}", classes


def check_scene_node_types(rust_classes):
    scenes = sorted(SCENES_DIR.rglob("*.tscn")) if SCENES_DIR.is_dir() else []
    if not scenes:
        return False, f"no .tscn files under {rel(SCENES_DIR)}"
    unknown, total = [], 0
    for f in scenes:
        for node_type in NODE_TYPE_RE.findall(read(f)):
            total += 1
            if node_type not in GODOT_BUILTINS and node_type not in rust_classes:
                unknown.append(f"{rel(f)}: '{node_type}'")
    if unknown:
        return False, "unknown node type(s): " + "; ".join(unknown)
    return True, f"{total} node type reference(s) across {len(scenes)} scene(s) resolved"


def check_res_paths():
    targets = list(SCENES_DIR.rglob("*.tscn")) if SCENES_DIR.is_dir() else []
    targets += sorted(GODOT_DIR.glob("*.gdextension"))
    missing, total = [], 0
    for f in targets:
        for ref in sorted(set(RES_PATH_RE.findall(read(f)))):
            # Skip non-host binary targets (e.g. .dll on Linux, release builds when checking debug)
            if f.suffix == ".gdextension" and (
                (sys.platform.startswith("linux") and not ref.endswith("debug/libcursed_pawn.so"))
                or (sys.platform.startswith("win") and not ref.endswith("debug/cursed_pawn.dll"))
            ):
                continue
            total += 1
            resolved = (GODOT_DIR / ref[len("res://"):]).resolve()
            if not resolved.exists():
                missing.append(f"{rel(f)}: {ref}")
    if missing:
        return False, "missing on disk: " + "; ".join(missing)
    return True, f"{total} res:// path(s) verified on disk"


def check_cargo_check():
    if shutil.which("cargo") is None:
        return False, "cargo not found on PATH"
    proc = subprocess.run(
        ["cargo", "check", "--manifest-path", str(CARGO_MANIFEST)],
        capture_output=True, text=True,
    )
    if proc.returncode == 0:
        return True, "cargo check passed"
    tail = "\n".join((proc.stderr or proc.stdout).strip().splitlines()[-15:])
    return False, f"cargo check exited {proc.returncode}\n{tail}"


def main() -> int:
    results = []

    ok, detail, rust_classes = check_rust_classes()
    results.append(("Rust GodotClass registry", ok, detail))

    ok, detail = check_scene_node_types(rust_classes)
    results.append(("Scene node types", ok, detail))

    ok, detail = check_res_paths()
    results.append(("res:// asset paths", ok, detail))

    ok, detail = check_cargo_check()
    results.append(("cargo check", ok, detail))

    print("=== CursedPawn QA report ===")
    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    passed = sum(1 for _, ok, _ in results if ok)
    print(f"--- {passed}/{len(results)} checks passed ---")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
