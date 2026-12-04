[![make.fun · u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08?utm_source=github&utm_medium=readme&utm_campaign=u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)
[![rank](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/dewhush/makefun-vibration-trend/rank.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)
[![reward](https://make.fun/badge/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08/dewhush/makefun-vibration-trend/reward.svg)](https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08?utm_source=github&utm_medium=readme&utm_campaign=u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08)


Entry for the make.fun bounty: https://make.fun/bounty/u-quick-pika-95-7579-vibration-trend-classification-8b5c2a08

# Split & Shape

A Python 3.13 (standard library only) classifier for irregularly sampled
vibration series. It drops inactive floor readings, median-smooths glitches,
scans for the best upward level split on log values, classifies the
post-change shape (sustained rise, stable step, spike recovery, no change,
insufficient data), and estimates the onset as the first sustained crossing
above the early baseline.

Run locally: set `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` (defaults
`/input` and `/output`), then `python3 main.py`. Each `<id>.in` JSON line
(`timestamps`, `values`) produces a matching `<id>.out` JSON line
(`label`, `onset_time`).
