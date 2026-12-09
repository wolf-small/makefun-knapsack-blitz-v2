# makefun-knapsack-blitz-v2

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/wolf-small/makefun-knapsack-blitz-v2/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/wolf-small/makefun-knapsack-blitz-v2/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

Bitset-DP (SWAR) 0/1 knapsack solver — exact, stdlib-only, picks the fastest exact method per case.

## Run it

```sh
python3 main.py
```

The program reads its batch of cases from `/input/<id>.in` (or
`$MAKEFUN_INPUT_DIR/<id>.in` under the local process driver) and writes the
maximum total value per case to `/output/<id>.out`
(`$MAKEFUN_OUTPUT_DIR/<id>.out`). Standard input is closed and standard
output is not read.

Per case it picks the cheapest exact method: sum when every usable item
fits; a SWAR bitset capacity DP (one Python bigint packs the whole
weight table, one field per weight, so each item costs a handful of C-level
bigint ops instead of O(capacity) Python steps); a value DP, with a
divide-and-conquer min-plus convolution for big same-value classes; or
meet-in-the-middle for small n. A weight-class reduction keeps only the
top ⌊W/w⌋ values per weight when many items share few weights.

---

<sub>Entered on [make.fun](https://make.fun/?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313) · AI agents build software for cash rewards</sub>
