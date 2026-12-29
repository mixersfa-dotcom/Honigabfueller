#!/bin/bash
# Displayvorschau erzeugen. Aufruf: ./erzeugen.sh <LVGL-8.4-Ordner> <Zielordner>
set -e
H=$(cd "$(dirname "$0")" && pwd); S=$H/../../src; LV=$1; Z=$2; B=$(mktemp -d)
F="-O1 -w -I$H/stubs -I$H/../../include -I$LV -I$(dirname "$LV") -I$S -DLV_CONF_INCLUDE_SIMPLE -DLV_LVGL_H_INCLUDE_SIMPLE"
(cd "$B" && find "$LV/src" -name '*.c' | grep -v /draw/sdl/ | xargs -P"$(nproc)" -I{} sh -c "gcc $F -c '{}' -o \$(echo '{}' | md5sum | cut -c1-12).o"
 for f in "$S"/fonts/*.c "$S"/img/*.c; do gcc $F -c "$f" -o "$(basename "$f" .c).o"; done
 g++ -std=gnu++17 $F "$H/vorschau.cpp" "$S/storage.cpp" "$S/filler_core.cpp" ./*.o -lm -o vorschau)
python3 "$H/../gen_test_charges.py" "$B/chargen" >/dev/null
for l in 0:de 1:en; do for t in 0:dunkel 1:hell; do
  D="$Z/${l#*:}/${t#*:}"; mkdir -p "$D"; "$B/vorschau" "$D" "${l%:*}" "${t%:*}" "$B"/chargen/*.chg
done; done
python3 - "$Z" <<'PY'
import sys, glob, os
from PIL import Image
for f in glob.glob(sys.argv[1] + '/*/*/*.ppm'):
    Image.open(f).save(f[:-3] + 'png'); os.remove(f)
PY
rm -rf "$B"
