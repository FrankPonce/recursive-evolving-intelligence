# POOL-SIGN: pool contents, before the screen (no task involved)

REI's own operator context, 1,500-candidate cap, ordinary sample against signed sample:

| pool | ordinary | signed | new bodies | behaviors on 0 to 99 no longer present |
|---|---|---|---|---|
| number → number | 79 | 103 | 42 (`abs(x)`, `x + abs(x)`, ...) | **18**, clamps such as `max(x, 3)` among them |
| number → bool | 36 | 39 | 3 | 0 |

The 18 are lost to the cap: keeping more distinct bodies early leaves less of it for the last level. So the change can lose
solves as well as gain them. The cap stays as `PREREG.md` fixed it.
