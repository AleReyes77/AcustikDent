#!/usr/bin/env bash
# Deja los videos listos para la web: bucle sin corte, sin sonido y livianos.
# Uso: FFMPEG=ruta bash scripts/media/videos.sh CARPETA_DE_ORIGINALES
set -euo pipefail
ff="${FFMPEG:-ffmpeg}"; de="$1"; a="$(dirname "$0")/../../static/video"; mkdir -p "$a"

# nombre inicio fin velocidad fundido alto calidad [tabla de tono] [hflip]
bucle() {
  local luz=""; [ -z "${8:-}" ] || luz="lut3d=$8,${9:+$9,}"
  local d; d=$(awk "BEGIN{print ($3-$2)/$4-$5*2}")
  "$ff" -v error -y -ss "$2" -to "$3" -i "$de/v-$1.mp4" -an -filter_complex "
    [0:v]setpts=(PTS-STARTPTS)/$4,fps=25,scale=-2:$6:flags=lanczos,${luz}hqdn3d=4:3:6:6,format=yuv420p,split[x][y];
    [x]trim=start=$5,setpts=PTS-STARTPTS[resto];[y]trim=end=$5,setpts=PTS-STARTPTS[inicio];
    [resto][inicio]xfade=fade:duration=$5:offset=$d[v]" \
    -map "[v]" -c:v libx264 -preset medium -crf "$7" -g 50 -movflags +faststart "$a/$1.mp4"
  "$ff" -v error -y -ss 0.4 -i "$a/$1.mp4" -frames:v 1 -c:v libwebp -quality 74 -update 1 "$a/$1.webp"
}
# Con un nombre al final se rehace solo ese video.
hacer() { if [ -z "${solo}" ] || [ "${solo}" = "$1" ]; then bucle "$@"; fi; }
solo="${2:-}"
hacer agua-clara 7.5 17 0.8 1.2 900 29
hacer audifonos 0 15 1.25 1 900 27
hacer velas 0 13 1 1.2 1080 28
hacer piano 0 15 1.2 1 720 28
hacer taza 0 17 1.2 1 720 28
# Los de la clínica llevan el tono de las fotos: «tono.cube» lo escribe fotos.py junto a los originales.
ff="$(command -v "$ff")"; a="$(cd "$a" && pwd)"; cd "$de"; de=.
hacer recibe 1.6 16.5 1.15 0.8 900 28 tono.cube
# Volteados: así la gente queda a la derecha y el título respira a la izquierda.
hacer radiografia 0.4 15 1 1 900 28 tono.cube hflip
hacer equipo 0.2 11.9 1 1 900 28 tono.cube hflip
hacer espejo 0.4 13 1 1 720 28 tono.cube
# La foto de cada escena sale del mismo video, para que al arrancar no se note el cambio.
for n in recibe radiografia equipo espejo; do
  if [ -n "$solo" ] && [ "$solo" != "$n" ]; then continue; fi
  for t in "1920 $n 78" "960 $n-m 72"; do set -- $t
    "$ff" -v error -y -ss 0.4 -i "$a/$n.mp4" -frames:v 1 -vf "scale=$1:-2:flags=lanczos" -c:v libwebp -quality "$3" -update 1 "$a/../img/$2.webp"
  done
done
