#!/bin/sh
# Legt den unterschriebenen Ordner im Zweig veroeffentlicht ab: sh ablegen.sh NEU ALT
# Alte Pakete bleiben liegen, weil manche App noch das vorige Verzeichnis kennt. Die Namen enthalten die Prüfsumme, überschrieben wird also nichts.
set -eu
neu=$1
alt=$2
if [ ! -d "$alt" ]; then
  git worktree add --detach "$alt"
  git -C "$alt" checkout --orphan veroeffentlicht
  git -C "$alt" rm -rfq .
fi
mkdir -p "$alt/v1/pakete"
cp "$neu"/pakete/* "$alt/v1/pakete/"
cp "$neu/manifest.json" "$alt/v1/manifest.json"
cd "$alt"
git add v1
git -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" commit -qm "Unterschrieben: $(git -C "$OLDPWD" log -1 --format=%h)"
git push origin HEAD:refs/heads/veroeffentlicht
