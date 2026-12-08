#!/usr/bin/env bash
# Exportiert alle druckbaren Teile als STL nach stl/ (braucht OpenSCAD: sudo apt install openscad)
cd "$(dirname "$0")"
mkdir -p stl
for p in stern_boden stern_deckel griff griff_deckel; do
  openscad -o "stl/$p.stl" -D "part=\"$p\"" zauberstab.scad || exit 1
done
echo "Fertig: $(ls stl)"
