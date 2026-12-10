#!/usr/bin/env bash
# Exportiert die druckbaren Teile der V3 (und den Rastzapfen-Probedruck) als STL nach stl/v3/
cd "$(dirname "$0")"
mkdir -p stl/v3
for p in stern_boden stern_deckel griff griff_deckel pruefkoerper; do
  openscad -o "stl/v3/$p.stl" -D "part=\"$p\"" zauberstab_v3.scad || exit 1
done
echo "Fertig: $(ls stl/v3)"
