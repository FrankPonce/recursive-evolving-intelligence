# PY-TO-RUST profile

Wall time plain and profiled: single shot 1663 and 2030 s (+22.1 %), lifelong solves 624 and 767 s (+22.8 %).

## Single shot

724 solves, 2010 s in them by the clock (2010 s CPU), 2021 s by the sampler (842662 samples); outside solves 108 s.

| | s | share |
|---|---|---|
| **Rust** | 280.8 | 13.9 % |
| **Python** | 1740.3 | 86.1 % |
| of it JSON (`cosmos.dump`) | 382.5 | 18.9 % |
| garbage collector (inside both) | 58.5 | 2.9 % |
| tasks with numbers: Rust | 280.8 of 2021.1 | 13.9 % |

| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |
|---|---|---|---|
| neuro_c2 | 39.0 % | 1.3 % | 40.4 % |
| compose1 | 18.4 % | 2.7 % | 21.1 % |
| decompose | 8.8 % | 0.6 % | 9.4 % |
| deduce | 6.8 % | 1.5 % | 8.3 % |
| bidir | 1.3 % | 3.9 % | 5.2 % |
| conceptgraph | 2.3 % | 1.4 % | 3.7 % |
| other | 2.2 % | 0.3 % | 2.5 % |
| mh:decompose | 1.9 % | 0.1 % | 2.1 % |
| mh:deduce | 1.5 % | 0.2 % | 1.8 % |
| macfac | 1.4 % | 0.3 % | 1.7 % |
| mh:bidir | 0.6 % | 1.1 % | 1.7 % |
| mh:conceptgraph | 0.7 % | 0.3 % | 1.0 % |
| mh:macfac | 0.6 % | 0.2 % | 0.8 % |
| const1 | 0.3 % | 0.0 % | 0.3 % |
| mh select | 0.1 % | 0.0 % | 0.1 % |
| mh:mh collect | 0.1 % | 0.0 % | 0.1 % |
| mh collect | 0.0 % | 0.0 % | 0.0 % |
| mh constants | 0.0 % | 0.0 % | 0.0 % |

| Python by module, own time | share | ceiling |
|---|---|---|
| neuro_c2 | 23.2 % | 1.303 |
| JSON | 18.9 % | 1.233 |
| cosmos | 11.7 % | 1.133 |
| work | 9.4 % | 1.103 |
| pulsar | 7.8 % | 1.085 |
| strict | 2.6 % | 1.027 |
| const1 | 2.2 % | 1.023 |
| search | 1.1 % | 1.011 |
| backward | 1.1 % | 1.011 |
| substrates | 0.8 % | 1.008 |
| native_exec | 0.8 % | 1.008 |
| decoder | 0.6 % | 1.006 |
| macfac | 0.6 % | 1.006 |
| native_reach | 0.5 % | 1.005 |
| solver | 0.5 % | 1.005 |
| value_pool | 0.5 % | 1.005 |
| compose1 | 0.4 % | 1.004 |
| decompose | 0.4 % | 1.004 |
| witness_deduce | 0.3 % | 1.003 |
| induce | 0.3 % | 1.003 |
| contextlib | 0.3 % | 1.003 |
| <frozen importlib | 0.2 % | 1.002 |
| native_factorial | 0.2 % | 1.002 |
| concept_graph | 0.2 % | 1.002 |

| function, own time | share | whole function without its Rust part | ceiling of the whole |
|---|---|---|---|
| json | 18.9 % |  |  |
| neuro_c2.position_logits.<genexpr> | 6.7 % | 6.7 % | 1.072 |
| neuro_c2.pair_features | 4.8 % | 8.5 % | 1.093 |
| neuro_c2.position_logits | 4.6 % | 20.0 % | 1.250 |
| work.Meter.units.<genexpr> | 4.0 % | 4.0 % | 1.042 |
| neuro_c2.pair_features.<genexpr> | 3.5 % | 3.5 % | 1.036 |
| cosmos.size.<genexpr> | 2.8 % | 2.8 % | 1.029 |
| cosmos.infer | 2.6 % | 4.8 % | 1.050 |
| pulsar._root | 2.3 % | 12.0 % | 1.136 |
| pulsar._ev | 2.2 % | 2.2 % | 1.022 |
| const1._lit_spec.<lambda> | 2.1 % | 2.1 % | 1.022 |
| strict._wrap.run | 2.1 % | 3.4 % | 1.036 |
| work.Meter.units | 1.9 % | 5.9 % | 1.063 |
| cosmos.bounded | 1.7 % | 2.3 % | 1.024 |
| pulsar.bounded_dump | 1.5 % | 3.8 % | 1.040 |
| pulsar.evaluate_dumps | 1.4 % | 16.3 % | 1.195 |
| cosmos.size | 1.4 % | 4.2 % | 1.043 |
| neuro_c2._softmax | 1.3 % | 1.8 % | 1.018 |
| cosmos.kind | 1.1 % | 1.1 % | 1.011 |
| work.Meter.charge | 1.1 % | 6.1 % | 1.065 |
| work.work_mode.evaluate | 0.9 % | 17.8 % | 1.217 |
| cosmos.redundant.<genexpr> | 0.6 % | 0.6 % | 1.006 |
| decoder.JSONDecoder.raw_decode | 0.6 % | 0.6 % | 1.006 |
| neuro_c2.UniqueRandomizer.sample | 0.5 % | 0.5 % | 1.005 |
| neuro_c2._softmax.<genexpr> | 0.5 % | 0.5 % | 1.005 |
| native_reach.Found._fill | 0.5 % | 0.5 % | 1.005 |
| work.work_mode.execute | 0.4 % | 8.8 % | 1.097 |
| cosmos.redundant | 0.4 % | 1.8 % | 1.018 |
| macfac.cosine.<genexpr> | 0.4 % | 0.4 % | 1.004 |
| search.Enumerator._try_fast | 0.4 % | 26.6 % | 1.362 |
| cosmos.pairs | 0.4 % | 0.4 % | 1.004 |
| substrates.<lambda>.<lambda> | 0.4 % | 0.4 % | 1.004 |
| work.work_mode.evaluate.<genexpr> | 0.3 % | 0.3 % | 1.003 |
| solver.Rei._named.<lambda> | 0.3 % | 0.4 % | 1.005 |
| native_exec._by_identity.<genexpr> | 0.3 % | 0.3 % | 1.003 |

Largest whole functions, Rust part taken off: multihyp.installed._solve 45.8 %, compose1.installed._solve 39.3 %, neuro_c2.stage 39.0 %, neuro_c2.search 27.8 %, work.work_mode._try 27.7 %, search.Enumerator._try 26.8 %, search.Enumerator._try_fast 26.6 %, const1.installed._solve 26.4 %, solver.Rei._solve 26.2 %, solver.Rei._stages 26.1 %, work.work_mode.run 23.0 %, search.Enumerator.run 23.0 %, neuro_c2.propose 22.6 %, neuro_c2.position_logits 20.0 %, compose1.stage 18.4 %, work.work_mode.evaluate 17.8 %, cosmos.dump 17.2 %, pulsar.evaluate 16.5 %, json.__init__.dumps 16.5 %, pulsar.evaluate_dumps 16.3 %, reasoning.solve 15.8 %, reasoning._first 15.8 %, reasoning.run 15.8 %, native_factorial.installed.wrap.run 15.8 %, pulsar._root 12.0 %, multihyp.installed._solve_mh2 11.9 %, json.encoder.JSONEncoder.encode 11.5 %, multihyp.collect_mh2 11.2 %, reasoning._decompose 10.7 %, json.encoder.JSONEncoder.iterencode 9.5 %, work.work_mode.execute 8.8 %, neuro_c2.pair_features 8.5 %, decompose.synthesize 8.4 %, const1.installed.deduce 8.3 %, deduce.deduce 8.3 %, witness_deduce.candidates_for 6.9 %, neuro_c2.position_logits.<genexpr> 6.7 %, neuro_c2.Pool.add 6.2 %, neuro_c2.Pool.add.<genexpr> 6.1 %, work.Meter.charge 6.1 %, work.Meter.units 5.9 %, decompose.BodyStream.grow 5.8 %, decompose.BodyStream._walk 5.7 %, value_pool.props_py 5.6 %, multihyp._component_run 5.4 %, witness_deduce._filter_map 5.4 %, cosmos.infer 4.8 %, value_pool.props_py.occurs 4.6 %, value_pool.props_py.occurs.<genexpr> 4.5 %, cosmos.size 4.2 %, work.Meter.units.<genexpr> 4.0 %, neuro_c2.pool_from_enumerator 3.9 %, pulsar.bounded_dump 3.8 %, neuro_c2.pair_features.<genexpr> 3.5 %, strict._wrap.run 3.4 %, json.encoder.JSONEncoder.__init__ 3.2 %, reasoning._conceptgraph_share 3.1 %, reasoning._conceptgraph 3.1 %, neuro_c2.Pool.__init__ 3.0 %, work._excluded 2.8 %, cosmos.size.<genexpr> 2.8 %, backward.Backward.solve 2.8 %, cosmos.bounded 2.3 %, concept_graph.search_share 2.2 %, pulsar._ev 2.2 %, const1._lit_spec.<lambda> 2.1 %, reasoning._macfac 2.0 %, solver.Rei._bidir 1.9 %, native_backward._loop 1.8 %, cosmos.redundant 1.8 %, native_backward.B_scan 1.8 %, neuro_c2._softmax 1.8 %, native_backward._finish 1.8 %, genesis.Genesis._backward_in 1.6 %, backward.Selective.run 1.6 %, backward.Selective.solve 1.6 %, backward.Selective._solve 1.6 %, backward.build_table 1.6 %, backward.rebuilds 1.6 %, work.work_mode.uncharged.w 1.6 %, native_factorial._Native.slice 1.5 %, native_backward.S_scan 1.4 %, typed.row_pools 1.4 %, compose1.fits 1.3 %, decompose.goals 1.2 %, macfac.activate 1.1 %, compose1.stage.lookup 1.1 %, cosmos.kind 1.1 %, contextlib.

| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |
|---|---|---|---|
| Kernel.execute_one | 5.2 % | 25948129 | 4.2 |
| WitnessScanner.scan | 5.0 % | 1302712 | 69.7 |
| Search.slice | 0.5 % | 2939 | 11834.1 |
| Enumerator.batch_metered | 1.4 % | 89077 | 340.5 |
| Enumerator.run_capped | 0.2 % | 276 | 49491.5 |
| Kernel.deduce_run | 0.3 % | 468055 | 23.2 |
| concept_reach | 0.5 % | 640 | 15936.1 |
| Enumerator.backward_table | 0.3 % | 625 | 9536.2 |
| Kernel.fits_scan | 0.2 % | 1312 | 2910.0 |
| Enumerator.trials_since | 0.1 % | 1312 | 1451.6 |
| WitnessScanner.new | 0.1 % | 1867 | 800.2 |
| Kernel.new | 0.1 % | 30896 | 45.6 |
| Search.new | 0.1 % | 2939 | 284.3 |
| Enumerator.trial_flags | 0.0 % | 1916 | 342.1 |

All Rust calls with the Python they call back: 316.9 s by the wrappers' clock, 371.1 s by the sampler. Python called back from Rust: 4.3 %, mostly const1._lit_spec.<lambda> from Kernel.execute_one 1.8 %, strict._wrap.run from Search.slice 1.3 %, const1._lit_spec.<lambda> from Kernel.deduce_run 0.3 %, solver.Rei._named.<lambda> from Enumerator.run_capped 0.3 %, strict._wrap.run from Enumerator.run_capped 0.2 %, solver.Rei._named.<lambda> from Enumerator.batch_metered 0.0 %, substrates.<lambda> from Kernel.fits_scan 0.0 %, solver.Rei._named.<lambda> from Kernel.fits_scan 0.0 %.

Rust by caller: Kernel.execute_one from work.work_mode.execute 5.2 %, WitnessScanner.scan from native_backward._loop 5.0 %, Enumerator.batch_metered from native_enum.NativeEnumerator.run 1.4 %, concept_reach from native_reach.reach 0.5 %, Search.slice from native_factorial._Native.slice 0.5 %, Enumerator.backward_table from native_enum.NativeEnumerator.backward_table 0.3 %, Kernel.deduce_run from native_deduce._Ctx.run 0.3 %, Enumerator.run_capped from native_enum.make_pools_count_native 0.2 %, Kernel.fits_scan from native_fitscan.first_fit 0.2 %, Enumerator.trials_since from native_enum.NativeEnumerator.trials 0.1 %, WitnessScanner.new from sitecustomize._install.patch_native.new 0.1 %, Kernel.new from sitecustomize._install.patch_native.new 0.1 %, Search.new from sitecustomize._install.patch_native.new 0.1 %, Enumerator.trial_flags from native_enum.NativeEnumerator.trials 0.0 %

JSON by caller: value_pool.props_py.occurs.<genexpr>:84 4.3 %, search.Enumerator._try_fast:189 2.1 %, pulsar.bounded_dump:93 0.9 %, decompose._subseq_labels:88 0.9 %, value_pool.props_py:77 0.8 %, cosmos.redundant:524 0.8 %, decompose.synthesize:166 0.7 %, backward.rebuilds:141 0.7 %, sitecustomize._install.dump:111 0.7 %, concept_graph.search_share:359 0.6 %, cosmos.bounded:59 0.5 %, backward.build_table:124 0.5 %, neuro_c2.Pool.add.<genexpr>:120 0.4 %, witness.key:40 0.4 %

Lines: neuro_c2.position_logits.<genexpr>:254 5.4 %, json:258 4.6 %, json:249 4.2 %, work.Meter.units.<genexpr>:113 4.0 %, json:105 3.2 %, cosmos.size.<genexpr>:155 2.8 %, neuro_c2.pair_features:210 2.5 %, const1._lit_spec.<lambda>:84 2.1 %, neuro_c2.position_logits:254 2.1 %, neuro_c2.position_logits:257 2.0 %, neuro_c2.pair_features:211 1.8 %, neuro_c2.pair_features.<genexpr>:210 1.8 %, json:203 1.8 %, pulsar._ev:107 1.7 %, neuro_c2.pair_features.<genexpr>:211 1.7 %, strict._wrap.run:81 1.7 %, json:234 1.6 %, cosmos.infer:194 1.4 %, work.Meter.units:111 1.3 %, neuro_c2.position_logits.<genexpr>:257 1.3 %, json:183 1.3 %, cosmos.kind:42 1.1 %, work.Meter.charge:102 1.1 %, pulsar._root:151 0.9 %, cosmos.size:155 0.9 %

## Lifelong

222 solves, 763 s in them by the clock (773 s CPU), 764 s by the sampler (279763 samples); outside solves 16 s.

| | s | share |
|---|---|---|
| **Rust** | 197.1 | 25.8 % |
| **Python** | 567.1 | 74.2 % |
| of it JSON (`cosmos.dump`) | 137.3 | 18.0 % |
| garbage collector (inside both) | 40.3 | 5.3 % |
| tasks with numbers: Rust | 197.1 of 764.2 | 25.8 % |

| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |
|---|---|---|---|
| decompose | 43.7 % | 7.6 % | 51.3 % |
| conceptgraph | 17.3 % | 3.9 % | 21.2 % |
| bidir | 6.3 % | 10.1 % | 16.4 % |
| macfac | 5.4 % | 3.0 % | 8.3 % |
| deduce | 0.9 % | 1.1 % | 2.0 % |
| other | 0.4 % | 0.0 % | 0.4 % |
| recall | 0.2 % | 0.1 % | 0.3 % |

| Python by module, own time | share | ceiling |
|---|---|---|
| JSON | 18.0 % | 1.219 |
| cosmos | 13.2 % | 1.152 |
| pulsar | 10.9 % | 1.122 |
| strict | 8.6 % | 1.094 |
| work | 8.2 % | 1.090 |
| solver | 4.7 % | 1.049 |
| _weakrefset | 2.0 % | 1.020 |
| concept_graph | 1.3 % | 1.013 |
| context | 1.2 % | 1.012 |
| native_reach | 1.0 % | 1.010 |
| substrates | 0.9 % | 1.009 |
| macfac | 0.8 % | 1.008 |
| search | 0.7 % | 1.007 |
| decompose | 0.7 % | 1.007 |
| numeric | 0.4 % | 1.004 |
| backward | 0.2 % | 1.002 |
| native_exec | 0.2 % | 1.002 |
| contextlib | 0.2 % | 1.002 |
| semantic_memory | 0.1 % | 1.001 |
| native_factorial | 0.1 % | 1.001 |
| native_backward | 0.1 % | 1.001 |
| deduce | 0.1 % | 1.001 |
| native_enum | 0.1 % | 1.001 |
| run | 0.1 % | 1.001 |

| function, own time | share | whole function without its Rust part | ceiling of the whole |
|---|---|---|---|
| json | 18.0 % |  |  |
| strict._wrap.run | 6.7 % | 18.2 % | 1.223 |
| cosmos.bounded | 3.6 % | 7.2 % | 1.078 |
| pulsar._ev | 3.3 % | 3.8 % | 1.040 |
| solver.Rei._named.<lambda> | 3.2 % | 5.2 % | 1.055 |
| pulsar._root | 2.8 % | 21.0 % | 1.267 |
| cosmos.infer | 2.6 % | 4.6 % | 1.048 |
| pulsar.bounded_dump | 2.6 % | 5.0 % | 1.053 |
| work.Meter.units.<genexpr> | 2.4 % | 2.4 % | 1.025 |
| cosmos.size.<genexpr> | 2.3 % | 2.3 % | 1.024 |
| _weakrefset.WeakSet.__init__._remove | 2.0 % | 2.0 % | 1.020 |
| pulsar.evaluate_dumps | 1.8 % | 24.9 % | 1.332 |
| cosmos.kind | 1.6 % | 1.6 % | 1.016 |
| solver.calls | 1.4 % | 1.4 % | 1.014 |
| work.Meter.units | 1.2 % | 3.7 % | 1.038 |
| work.Meter.charge | 1.2 % | 4.5 % | 1.047 |
| cosmos.size | 1.2 % | 3.5 % | 1.036 |
| strict._pre | 1.0 % | 1.0 % | 1.010 |
| native_reach.Found._fill | 1.0 % | 1.3 % | 1.013 |
| work.counting_execute.execute.ev | 0.9 % | 8.9 % | 1.098 |
| context.activated.<lambda> | 0.8 % | 4.7 % | 1.049 |
| work.work_mode.execute | 0.6 % | 18.3 % | 1.224 |
| concept_graph.props | 0.6 % | 3.3 % | 1.035 |
| macfac.cosine.<genexpr> | 0.5 % | 0.6 % | 1.006 |
| cosmos.pairs | 0.4 % | 0.6 % | 1.006 |
| concept_graph.props.<genexpr> | 0.4 % | 0.4 % | 1.004 |
| strict._num | 0.4 % | 0.4 % | 1.004 |
| work.work_mode.evaluate | 0.4 % | 26.0 % | 1.351 |
| substrates.<lambda>.<lambda> | 0.4 % | 0.4 % | 1.004 |
| work.work_mode.evaluate.<genexpr> | 0.3 % | 0.3 % | 1.003 |
| cosmos.elem_extra | 0.3 % | 0.3 % | 1.003 |
| substrates.<lambda> | 0.3 % | 0.9 % | 1.009 |
| search.Enumerator._try_fast | 0.3 % | 31.3 % | 1.456 |
| numeric._floor | 0.3 % | 0.3 % | 1.003 |
| cosmos.<lambda> | 0.3 % | 1.2 % | 1.012 |

Largest whole functions, Rust part taken off: reasoning._decompose 43.8 %, work._excluded 33.4 %, run.run_session.exam 32.7 %, work.work_mode._try 31.7 %, search.Enumerator._try 31.4 %, search.Enumerator._try_fast 31.3 %, work.work_mode.evaluate 26.0 %, pulsar.evaluate 25.1 %, pulsar.evaluate_dumps 24.9 %, work.work_mode.run 24.5 %, search.Enumerator.run 24.5 %, work.work_mode.uncharged.w 22.2 %, typed.row_pools 21.9 %, pulsar._root 21.0 %, decompose.synthesize 19.8 %, work.work_mode.execute 18.3 %, strict._wrap.run 18.2 %, reasoning._conceptgraph_share 17.3 %, reasoning._conceptgraph 17.3 %, cosmos.dump 16.7 %, json.__init__.dumps 16.0 %, work.counting_execute.execute 15.0 %, concept_graph.search_share 12.0 %, json.encoder.JSONEncoder.encode 10.9 %, decompose.BodyStream.grow 10.5 %, decompose.BodyStream._walk 10.3 %, semantic_memory._run 9.7 %, concept_graph._run 9.7 %, work.counting_execute.execute.ev 8.9 %, json.encoder.JSONEncoder.iterencode 8.8 %, cosmos.bounded 7.2 %, work.work_mode.<lambda> 6.7 %, solver.Rei._bidir 6.3 %, work.work_mode.make_pools_count 6.1 %, native_enum.make_pools_count_native 6.1 %, decompose._vals 5.6 %, reasoning._macfac 5.4 %, solver.Rei._named.<lambda> 5.2 %, graph_cache.shared 5.1 %, graph_cache._get 5.1 %, pulsar.bounded_dump 5.0 %, concept_graph.Graph.add 4.8 %, work.work_mode.learn_concept 4.8 %, context.activated.<lambda> 4.7 %, cosmos.infer 4.6 %, work.Meter.charge 4.5 %, concept_graph.learn_concept 4.4 %, concept_graph.Graph.add_base_ops 4.3 %, native_enum.NativeEnumerator.run 4.3 %, context.run 4.0 %, pulsar._ev 3.8 %, work.Meter.units 3.7 %, semantic_memory.search_share 3.6 %, native_enum.NativeEnumerator._ensure 3.5 %, cosmos.size 3.5 %, json.encoder.JSONEncoder.__init__ 3.3 %, concept_graph.props 3.3 %, native_factorial._Native.slice 2.8 %, native_factorial._Native.run 2.7 %, work.Meter.units.<genexpr> 2.4 %, cosmos.size.<genexpr> 2.3 %, decompose.goals 2.3 %, _weakrefset.WeakSet.__init__._remove 2.0 %, decompose._subseq_labels 1.8 %, macfac.activate 1.6 %, cosmos.kind 1.6 %, context.deps_of 1.6 %, solver.calls 1.4 %, native_reach.Found.__iter__ 1.3 %, native_reach.Found._fill 1.3 %, genesis.Genesis._backward_in 1.3 %, backward.Selective.run 1.2 %, backward.Selective.solve 1.2 %, backward.Backward.solve 1.2 %, backward.Selective._solve 1.2 %, cosmos.<lambda> 1.2 %, strict._pre 1.0 %, native_backward.S_scan 1.0 %, strict._wrap_higher.run 1.0 %, deduce.deduce 0.9 %, substrates.<lambda> 0.9 %, strict._wrap_higher.run.checked 0.9 %, native_backward._loop 0.9 %, native_backward.B_scan 0.8 %, native_backward._finish 0.8 %, work.counting_execute.execute.ev.<lambda>

| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |
|---|---|---|---|
| Kernel.execute_one | 17.2 % | 11064852 | 10.5 |
| Enumerator.run_capped | 2.1 % | 1132 | 56349.6 |
| Search.slice | 0.5 % | 1227 | 19989.9 |
| WitnessScanner.scan | 2.4 % | 215773 | 77.8 |
| Enumerator.batch_metered | 1.2 % | 26947 | 569.8 |
| concept_reach | 1.1 % | 333 | 24749.8 |
| Kernel.fits_scan | 0.0 % | 692 | 7771.9 |
| Kernel.deduce_run | 0.1 % | 67891 | 52.4 |
| Kernel.deduce_filter_scan | 0.5 % | 759 | 4534.6 |
| Enumerator.backward_table | 0.3 % | 342 | 5777.8 |
| Enumerator.trials_since | 0.1 % | 692 | 1759.8 |
| Search.new | 0.1 % | 1227 | 590.8 |
| WitnessScanner.new | 0.1 % | 674 | 654.7 |
| Search.level_slice | 0.0 % | 1636 | 202.2 |

All Rust calls with the Python they call back: 262.3 s by the wrappers' clock, 333.7 s by the sampler. Python called back from Rust: 10.7 %, mostly solver.Rei._named.<lambda> from Enumerator.run_capped 2.5 %, strict._wrap.run from Enumerator.run_capped 1.9 %, strict._wrap.run from Search.slice 1.8 %, solver.Rei._named.<lambda> from Enumerator.batch_metered 0.3 %, context.activated.<lambda> from Enumerator.run_capped 0.3 %, solver.Rei._named.<lambda> from Kernel.fits_scan 0.2 %, context.activated.<lambda> from Enumerator.batch_metered 0.2 %, context.activated.<lambda> from Kernel.fits_scan 0.1 %.

Rust by caller: Kernel.execute_one from work.work_mode.execute 17.2 %, WitnessScanner.scan from native_backward._loop 2.4 %, Enumerator.run_capped from native_enum.make_pools_count_native 2.1 %, Enumerator.batch_metered from native_enum.NativeEnumerator.run 1.2 %, concept_reach from native_reach.reach 1.1 %, Search.slice from native_factorial._Native.slice 0.5 %, Kernel.deduce_filter_scan from native_deduce._Ctx.filter_scan 0.5 %, Enumerator.backward_table from native_enum.NativeEnumerator.backward_table 0.3 %, Search.new from sitecustomize._install.patch_native.new 0.1 %, Kernel.deduce_run from native_deduce._Ctx.run 0.1 %, Enumerator.trials_since from native_enum.NativeEnumerator.trials 0.1 %, WitnessScanner.new from sitecustomize._install.patch_native.new 0.1 %, Enumerator.trial_flags from native_enum.NativeEnumerator.trials 0.0 %, Enumerator.new from sitecustomize._install.patch_native.new 0.0 %

JSON by caller: cosmos.bounded:59 3.3 %, search.Enumerator._try_fast:189 2.9 %, concept_graph.props:61 2.2 %, decompose._subseq_labels:88 1.7 %, decompose.synthesize:166 1.1 %, pulsar.bounded_dump:93 1.0 %, concept_graph.search_share:359 0.9 %, cosmos.unique:66 0.6 %, cosmos.<lambda>:128 0.4 %, cosmos.join:75 0.4 %, cosmos.<lambda>:144 0.4 %, cosmos.hist.<genexpr>:67 0.3 %, backward.rebuilds:141 0.3 %, concept_graph.relations:80 0.3 %

Lines: strict._wrap.run:81 4.8 %, json:249 4.2 %, json:258 3.7 %, json:105 3.3 %, solver.Rei._named.<lambda>:487 3.2 %, pulsar._ev:107 2.7 %, work.Meter.units.<genexpr>:113 2.4 %, cosmos.size.<genexpr>:155 2.3 %, _weakrefset.WeakSet.__init__._remove:39 2.0 %, json:203 1.9 %, json:234 1.7 %, cosmos.bounded:50 1.7 %, cosmos.kind:42 1.6 %, cosmos.infer:194 1.5 %, json:183 1.3 %, cosmos.bounded:53 1.3 %, work.Meter.charge:102 1.2 %, strict._wrap.run:82 1.2 %, pulsar._root:151 1.1 %, strict._pre:67 1.0 %, native_reach.Found._fill:44 0.9 %, pulsar.bounded_dump:69 0.9 %, pulsar._root:158 0.9 %, work.Meter.units:111 0.8 %, pulsar._root:141 0.8 %

## The border

`Kernel.execute_one`, 5969 sampled calls replayed (52 end in an error; 31 left out), 2.4 µs each: empty call 15 %, reading the program 60 %, values in and out 8 %, exception objects 0 %, evaluation 18 %. Of the single-shot wall time the border is about 4.3 %, reading programs alone 3.1 %. 83 % of the calls repeat the program of the call before.


## Code REI uses

Code lines without blanks, comments and docstrings. "In functions entered" counts whole top-level functions and methods that ran at least once.

| file | code lines | in functions entered | single shot | lifelong solving | between lifelong solves (learning, harness calls) | lines that ran |
|---|---|---|---|---|---|---|
| **all files used** | 13177 | 7266 | 6507 | 3305 | 960 | 6364 |
| rei/const1.py | 580 | 498 | 498 | 0 | 0 | 494 |
| rei/solver.py | 584 | 429 | 247 | 264 | 234 | 269 |
| rei/multihyp.py | 542 | 413 | 413 | 0 | 0 | 338 |
| rei/work.py | 424 | 385 | 337 | 337 | 282 | 301 |
| rei/cover.py | 447 | 364 | 364 | 0 | 0 | 365 |
| rei/neuro_c2.py | 473 | 353 | 353 | 0 | 0 | 273 |
| rei/native_factorial.py | 464 | 308 | 300 | 308 | 0 | 218 |
| rei/compose1.py | 338 | 292 | 292 | 0 | 0 | 263 |
| rei/induce.py | 315 | 245 | 245 | 0 | 0 | 286 |
| engine/exnihilo/backward.py | 277 | 218 | 218 | 216 | 0 | 151 |
| rei/induce_sm.py | 276 | 216 | 216 | 0 | 0 | 227 |
| rei/deduce.py | 212 | 195 | 125 | 195 | 0 | 149 |
| rei/verifier.py | 240 | 176 | 176 | 0 | 0 | 181 |
| rei/defaults.py | 214 | 172 | 149 | 79 | 0 | 119 |
| engine/exnihilo/cosmos.py | 978 | 154 | 154 | 150 | 79 | 138 |
| engine/exnihilo/concept_graph.py | 298 | 145 | 145 | 145 | 0 | 131 |
| rei/witness.py | 245 | 142 | 142 | 0 | 0 | 175 |
| engine/exnihilo/search.py | 226 | 134 | 134 | 134 | 36 | 100 |
| rei/libbound.py | 169 | 131 | 0 | 131 | 51 | 100 |
| engine/exnihilo/pulsar.py | 334 | 129 | 116 | 109 | 71 | 106 |
| engine/exnihilo/decompose.py | 140 | 129 | 129 | 126 | 0 | 117 |
| rei/native_enum.py | 141 | 118 | 118 | 118 | 0 | 92 |
| rei/witness_deduce.py | 125 | 116 | 116 | 0 | 0 | 110 |
| rei/induce_cond.py | 133 | 116 | 116 | 0 | 0 | 119 |
| rei/lang_str.py | 486 | 103 | 103 | 0 | 0 | 91 |
| rei/context.py | 161 | 103 | 0 | 56 | 58 | 78 |
| rei/native_backward.py | 122 | 101 | 101 | 101 | 0 | 72 |
| engine/exnihilo/reasoning.py | 257 | 100 | 100 | 100 | 0 | 76 |
| rei/meta1.py | 120 | 94 | 94 | 0 | 0 | 68 |
| engine/exnihilo/macfac.py | 101 | 90 | 90 | 90 | 0 | 69 |
| rei/relate.py | 94 | 77 | 77 | 0 | 0 | 77 |
| engine/exnihilo/strict.py | 81 | 67 | 67 | 67 | 0 | 56 |
| rei/sm_router.py | 69 | 63 | 63 | 0 | 0 | 55 |
| rei/teach.py | 168 | 61 | 61 | 0 | 0 | 45 |
| rei/scheduler.py | 230 | 60 | 42 | 60 | 0 | 39 |
| rei/native_exec.py | 119 | 58 | 58 | 58 | 0 | 48 |
| engine/exnihilo/semantic_memory.py | 177 | 57 | 57 | 57 | 0 | 45 |
| rei/bench.py | 191 | 54 | 0 | 0 | 54 | 43 |
| engine/exnihilo/genesis.py | 257 | 48 | 48 | 48 | 0 | 38 |
| rei/native_fitscan.py | 57 | 47 | 47 | 47 | 0 | 28 |
| engine/exnihilo/typed.py | 105 | 42 | 42 | 42 | 0 | 33 |
| rei/portfolio.py | 461 | 41 | 41 | 41 | 0 | 24 |
| engine/exnihilo/positional.py | 52 | 41 | 32 | 26 | 9 | 33 |
| rei/native_deduce.py | 49 | 41 | 27 | 41 | 0 | 26 |
| rei/hole1.py | 157 | 41 | 41 | 0 | 0 | 60 |
| engine/exnihilo/numeric.py | 42 | 36 | 36 | 36 | 0 | 28 |
| rei/translate.py | 38 | 35 | 0 | 0 | 35 | 24 |
| engine/exnihilo/schedule.py | 60 | 34 | 9 | 9 | 25 | 28 |
| rei/native_reach.py | 37 | 29 | 29 | 29 | 0 | 22 |
| rei/value_pool.py | 57 | 27 | 27 | 0 | 0 | 35 |
| rei/graph_cache.py | 34 | 22 | 22 | 22 | 0 | 20 |
| engine/exnihilo/folds.py | 30 | 20 | 20 | 20 | 0 | 14 |
| engine/exnihilo/substrates.py | 52 | 18 | 18 | 18 | 0 | 32 |
| rei/backend.py | 72 | 16 | 0 | 0 | 16 | 15 |
| rei/study.py | 79 | 12 | 12 | 0 | 0 | 25 |
| rei/seqtypes.py | 388 | 10 | 10 | 0 | 0 | 126 |
| engine/exnihilo/domains.py | 80 | 8 | 8 | 8 | 0 | 6 |
| engine/exnihilo/witnesses.py | 111 | 8 | 8 | 3 | 0 | 6 |
| engine/exnihilo/traces.py | 54 | 8 | 8 | 8 | 0 | 7 |
| rei/runinfo.py | 64 | 8 | 0 | 0 | 8 | 26 |
| engine/exnihilo/probe.py | 82 | 6 | 6 | 6 | 0 | 21 |
| engine/exnihilo/lineage.py | 138 | 2 | 0 | 0 | 2 | 2 |
| rei/limits.py | 70 | 0 | 0 | 0 | 0 | 1 |

- check, every task has a row in both runs, no error rows: PASS
- check, profiled rows equal the plain rows (programs, routes, charged units): PASS
- check, profiled lifelong rows equal the plain ones: PASS
- check, every solve started in the full language: PASS
- check, every solve was seen by the profiler: PASS
- check, sampler and clock agree (solves within 5 %, Rust calls within 25 %): FAIL
- check, Rust ran: PASS
