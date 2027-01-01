set -e
v=$HOME/.codex/skills/video2dsprite/scripts
for d in */*/clean; do
 a=${d%/clean}
 if [ ! -d "$a/game" ]; then
 python "$v/engine_export.py" package --clean-dir "$d" --selection "$a/selection.json" --name "${a#*/}" --output-dir "$a/game" --source-size 128,96 --source-anchor 64,84 --formats png --pixel-art --sampling nearest --art-source host_image --key '#0000ff' > /dev/null || { echo "$a"; continue; }
 fi
done
