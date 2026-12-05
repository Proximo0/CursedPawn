# AGENTS.md: Rules for AI worker agents

## 1. Folder layout


git push -u origin HEAD
gh pr create --fill

cd ~/repos/CursedPawn

cat <<'EOF' > godot/cursed_pawn.gdextension
[configuration]

entry_symbol = "gdext_rust_init"
compatibility_minimum = 4.3
reloadable = true

[libraries]

linux.debug.x86_64 = "res://../rust/target/debug/libcursed_pawn.so"
linux.release.x86_64 = "res://../rust/target/release/libcursed_pawn.so"
windows.debug.x86_64 = "res://../rust/target/debug/cursed_pawn.dll"
windows.release.x86_64 = "res://../rust/target/release/cursed_pawn.dll"
