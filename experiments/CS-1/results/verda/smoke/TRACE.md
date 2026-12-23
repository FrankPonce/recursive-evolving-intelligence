# CS-1 before / after: `cs1-C-count0` (work 2.0 s, single-shot default)

The solver input is the declared types and the 5 visible cases only.

Lesson: acquired `d_l430314a4` = `["e_zscan", ["add", ["subtract", ["d_head", ["input"]], ["d_last", ["input"]]], ["d_nth", ["input"], ["d_k1", ["input"]]]], ["sum", ["d_take", ["d_a0l", ["input"]], ["d_a1n", ["input"]]]], ["zip", ["d_drop", ["d_a0l", ["input"]], ["d_a1n", ["input"]]], ["d_a0l", ["input"]]]]`

### BASE: program `null`, via None, hidden-correct False

- `TASK_RECEIVED` rei.solver  work=0 
- `STRATEGY_STARTED` rei.compose1 compose1 work=6482449474 
- `STRATEGY_FINISHED` rei.compose1 compose1 work=6482524474 {"found": false}
- `STRATEGY_STARTED` rei.const1 const1 work=6482674474 
- `STRATEGY_FINISHED` rei.const1 const1 work=6861490962 {"found": false}
- `STRATEGY_STARTED` rei.deduce deduce work=6861715962 
- `STRATEGY_FINISHED` rei.deduce deduce work=6861790962 
- `STRATEGY_STARTED` rei.solver._bidir bidir work=6861865962 
- `STRATEGY_FINISHED` rei.solver._bidir bidir work=46700398730 {"found": false}
- `STRATEGY_STARTED` exnihilo.reasoning macfac-v1 work=46700698730 
- `STRATEGY_FINISHED` exnihilo.reasoning macfac-v1 work=68999863332 {"found": false, "generated": 2160, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning conceptgraph-v1 work=68999938332 
- `STRATEGY_FINISHED` exnihilo.reasoning conceptgraph-v1 work=118356996942 {"found": false, "generated": 3000, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning decompose-v1 work=118357071942 
- `STRATEGY_FINISHED` exnihilo.reasoning decompose-v1 work=200004332268 

### TAUGHT: program `null`, via None, hidden-correct False

- `TASK_RECEIVED` rei.solver  work=0 
- `STRATEGY_STARTED` rei.compose1 compose1 work=6482449474 
- `STRATEGY_FINISHED` rei.compose1 compose1 work=6482524474 {"found": false}
- `STRATEGY_STARTED` rei.const1 const1 work=6482674474 
- `STRATEGY_FINISHED` rei.const1 const1 work=7038311342 {"found": false}
- `STRATEGY_STARTED` rei.deduce deduce work=7038536342 
- `STRATEGY_FINISHED` rei.deduce deduce work=7038611342 
- `STRATEGY_STARTED` rei.solver._bidir bidir work=7038686342 
- `STRATEGY_FINISHED` rei.solver._bidir bidir work=47373091490 {"found": false}
- `STRATEGY_STARTED` exnihilo.reasoning macfac-v1 work=47373391490 
- `STRATEGY_FINISHED` exnihilo.reasoning macfac-v1 work=69501778668 {"found": false, "generated": 2150, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning conceptgraph-v1 work=69501853668 
- `STRATEGY_FINISHED` exnihilo.reasoning conceptgraph-v1 work=119265832914 {"found": false, "generated": 3000, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning decompose-v1 work=119265907914 
- `STRATEGY_FINISHED` exnihilo.reasoning decompose-v1 work=200018365834 
