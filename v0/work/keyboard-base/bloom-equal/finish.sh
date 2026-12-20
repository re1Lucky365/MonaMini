set -eu
python release.py
python -u throat.py qa >throat.log
cat throat.log >> "../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Equal/CAD/Print checks.txt"
python -u match.py qa >match.log
cat match.log >> "../../../outputs/Mona 3.5-inch retro case/Mona - Bloom CRT - oblong M3/Tilt/Screen centred/Classic Equal/CAD/Print checks.txt"
