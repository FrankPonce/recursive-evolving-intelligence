# CS-1 before / after: `cs1-C-count0` (work 10.0 s, single-shot default)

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
- `STRATEGY_FINISHED` rei.solver._bidir bidir work=216590619820 {"found": false}
- `STRATEGY_STARTED` exnihilo.reasoning macfac-v1 work=216590919820 
- `STRATEGY_FINISHED` exnihilo.reasoning macfac-v1 work=340231606710 {"found": false, "generated": 10981, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning conceptgraph-v1 work=340231681710 
- `STRATEGY_FINISHED` exnihilo.reasoning conceptgraph-v1 work=482873062832 {"found": false, "generated": 10981, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning decompose-v1 work=482873137832 
- `STRATEGY_FINISHED` exnihilo.reasoning decompose-v1 work=1000001545078 

### TAUGHT: program `["length", ["h_filter", ["d_gt", ["input"], ["d_k0", ["input"]]], ["d_l430314a4", ["input"]]]]`, via decompose-v1, hidden-correct True

- `TASK_RECEIVED` rei.solver  work=0 
- `STRATEGY_STARTED` rei.compose1 compose1 work=6482449474 
- `STRATEGY_FINISHED` rei.compose1 compose1 work=6482524474 {"found": false}
- `STRATEGY_STARTED` rei.const1 const1 work=6482674474 
- `STRATEGY_FINISHED` rei.const1 const1 work=7038311342 {"found": false}
- `STRATEGY_STARTED` rei.deduce deduce work=7038536342 
- `STRATEGY_FINISHED` rei.deduce deduce work=7038611342 
- `STRATEGY_STARTED` rei.solver._bidir bidir work=7038686342 
- `STRATEGY_FINISHED` rei.solver._bidir bidir work=226167029172 {"found": false}
- `STRATEGY_STARTED` exnihilo.reasoning macfac-v1 work=226167329172 
- `STRATEGY_FINISHED` exnihilo.reasoning macfac-v1 work=347812808526 {"found": false, "generated": 10847, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning conceptgraph-v1 work=347812883526 
- `STRATEGY_FINISHED` exnihilo.reasoning conceptgraph-v1 work=492096508900 {"found": false, "generated": 10847, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning decompose-v1 work=492096583900 
- `STRATEGY_FINISHED` exnihilo.reasoning decompose-v1 work=916720487988 {"found": true, "generated": 12129, "levels_done": 3, "how": "decompose"}
- `STRATEGY_STARTED` rei.multihyp mh2-alternatives work=916720562988 
- `STRATEGY_STARTED` rei.solver._bidir bidir work=916720787988 
- `STRATEGY_FINISHED` rei.solver._bidir bidir work=922756422870 {"found": false}
- `STRATEGY_STARTED` exnihilo.reasoning macfac-v1 work=922756872870 
- `STRATEGY_FINISHED` exnihilo.reasoning macfac-v1 work=923202646464 {"found": false, "generated": 95, "levels_done": null, "how": null}
- `STRATEGY_STARTED` exnihilo.reasoning conceptgraph-v1 work=923202721464 
- `STRATEGY_FINISHED` exnihilo.reasoning conceptgraph-v1 work=950000561064 
- `STRATEGY_FINISHED` rei.multihyp mh2-alternatives work=950000561064 
- `SOLUTION_VERIFIED` rei.solver decompose-v1 work=950003353034 {"visible_fit": true}
