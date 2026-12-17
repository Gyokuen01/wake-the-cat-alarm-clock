# Wake the Cat: The Alarm Is the Pillow

[![make.fun competition](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![rank](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Gyokuen01/wake-the-cat-alarm-clock/rank.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)
[![reward](https://make.fun/badge/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3/Gyokuen01/wake-the-cat-alarm-clock/reward.svg)](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3)

Entry for the make.fun bounty
[World's Worst Alarm Clock: Wake the Cat](https://make.fun/bounty/u-kiencx-world-s-worst-alarm-clock-wake-the-cat-9ad66ac3).

The gag: the orange cat is not ignoring the alarm clock, it is using it as
a mattress. The clock rings a cracked bell, sweats, screams and spins its
wind-up key while the cat drools on its pillow, snore bubbles rising,
one paw dangling over the clock's face. Yesterday's failed weapons --
a coffee cup, a drum with a snapped stick, a tickling feather -- lie
abandoned on the rug.

`main.py` is a stdlib-only cartoon renderer: shapes are rasterised at 2x
and box-downscaled, then encoded as a PNG with `zlib`. No third-party
packages, no network, no text anywhere in the picture, and the output is
byte-identical on every run (1024x1024, well under 1 MiB).

Run it with:

```sh
python3 -P -s main.py /output
```
