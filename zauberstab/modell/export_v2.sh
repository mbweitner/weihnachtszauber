#!/usr/bin/env bash
# Exportiert die druckbaren Teile der V2 (und den Rastzapfen-Probedruck) als STL nach stl/v2/
cd "$(dirname "$0")"
mkdir -p stl/v2
for p in stern_boden stern_deckel griff griff_deckel pruefkoerper; do
  openscad -o "stl/v2/$p.stl" -D "part=\"$p\"" zauberstab_v2.scad || exit 1
done
echo "Fertig: $(ls stl/v2)"
