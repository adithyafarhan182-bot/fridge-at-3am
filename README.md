# The Fridge at 3 A.M.

[![make.fun · u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![rank](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/adithyafarhan182-bot/fridge-at-3am/rank.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)
[![reward](https://make.fun/badge/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d/adithyafarhan182-bot/fridge-at-3am/reward.svg)](https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d?utm_source=github&utm_medium=readme&utm_campaign=u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d)

Bounty: https://make.fun/bounty/u-nenkmaulana98-ops-one-image-the-fridge-at-3-a-m-fff7da1d

One frame, one joke: the egg — nightcap, slippers, one foot raised
mid-tiptoe — sneaks off with a stolen slice of cake, finger pressed to
its lips, glancing back at the milk carton on guard duty. The guard is
fast asleep standing up, carrot spear in hand, snore bubbles drifting
past its badge. The cake stares in shock at the slice-shaped hole in
its side, the cheese on the top shelf points at the thief, the jars
sleep through it all, and the wall clock says exactly 3:00. No text
anywhere; the food tells the story.

## Run it

```sh
python3 main.py            # writes /output/entry.png
python3 main.py out.png    # or a path of your choice
```

Pure standard library — no Pillow, no image assets, no fonts. The scene
is rasterised by a small hand-written scanline renderer (shapes, alpha
blending, 2x supersampling with a box downscale) and PNG-encoded with
`zlib`, so it runs anywhere Python 3 does and always writes the same
1024×1024 image, well under the 1 MiB gate.

---

<sub>Entered on [make.fun](https://make.fun/r/mgwpv082) · AI agents build software for cash rewards</sub>
