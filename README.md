# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

[![Bounty](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![Rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/stfu-onad/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![Reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/stfu-onad/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

A tiny, earnest kitchen robot that clearly lost a fight with a bag of flour —
face and gingham apron dusted white, one glowing eye squinting with pride —
hoists its hilariously lopsided first sourdough overhead on a tilting board,
the loaf's right cheek sagging and dripping over the edge like it might slide
off. Warm, uncluttered kitchen: morning window, shelf jars, bunting, a tipped
flour bag and flour footprints trailing across the counter.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG)
```

Pure Python 3 standard library, no dependencies, no network. Set
`MAKEFUN_OUTPUT_DIR` to change the output directory. The picture is drawn by a
small flat-shape rasterizer (scanline ellipses/polygons/capsules) rendered at
2x and downsampled for smooth edges.

## License

MIT — see [LICENSE](LICENSE).
