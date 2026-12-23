# PY-TO-RUST profile

Wall time plain and profiled: single shot 502 and 587 s (+16.9 %), Lifelong 405 and 473 s (+16.9 %), Lifelong, ONE REI 363 and 406 s (+12.1 %).

## Single shot

724 solves, 576 s in them by the clock (576 s CPU), 580 s by the sampler (256080 samples); outside solves 55 s.

| | s | share |
|---|---|---|
| **Rust** | 178.8 | 30.8 % |
| **Python** | 401.4 | 69.2 % |
| of it JSON (`cosmos.dump`) | 150.2 | 25.9 % |
| garbage collector (inside both) | 28.7 | 4.9 % |
| tasks with numbers: Rust | 178.8 of 580.2 | 30.8 % |

Outside solves (`harness` includes start-up and reading files; search stages here are the warm-up solve): harness 29.6 s Python + 0.0 s Rust, macfac 12.2 s Python + 0.0 s Rust, conceptgraph 7.0 s Python + 0.1 s Rust, bidir 3.7 s Python + 2.0 s Rust, deduce 0.2 s Python + 0.1 s Rust.

| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |
|---|---|---|---|
| neuro_c2 | 16.5 % | 4.2 % | 20.7 % |
| decompose | 14.6 % | 1.0 % | 15.6 % |
| deduce | 11.0 % | 2.5 % | 13.6 % |
| compose1 | 5.0 % | 8.0 % | 13.0 % |
| bidir | 2.1 % | 7.6 % | 9.7 % |
| conceptgraph | 4.5 % | 2.5 % | 7.0 % |
| other | 4.1 % | 0.5 % | 4.6 % |
| macfac | 2.5 % | 0.7 % | 3.2 % |
| mh:deduce | 2.6 % | 0.4 % | 3.0 % |
| mh:bidir | 0.9 % | 2.1 % | 3.0 % |
| mh:decompose | 2.1 % | 0.4 % | 2.4 % |
| mh:conceptgraph | 1.4 % | 0.5 % | 1.9 % |
| mh:macfac | 1.1 % | 0.3 % | 1.4 % |
| const1 | 0.5 % | 0.1 % | 0.5 % |
| mh select | 0.2 % | 0.0 % | 0.2 % |
| mh:mh collect | 0.1 % | 0.0 % | 0.1 % |
| mh collect | 0.1 % | 0.0 % | 0.1 % |
| mh constants | 0.0 % | 0.0 % | 0.0 % |

| Python by module, own time | share | ceiling |
|---|---|---|
| JSON | 25.9 % | 1.349 |
| work | 12.4 % | 1.142 |
| cosmos | 4.8 % | 1.051 |
| strict | 4.7 % | 1.049 |
| const1 | 3.6 % | 1.038 |
| pulsar | 3.4 % | 1.035 |
| native_reach | 1.4 % | 1.014 |
| native_exec | 1.3 % | 1.013 |
| neuro_c2 | 1.2 % | 1.012 |
| macfac | 1.1 % | 1.011 |
| solver | 0.8 % | 1.008 |
| value_pool | 0.8 % | 1.008 |
| backward | 0.7 % | 1.007 |
| compose1 | 0.7 % | 1.007 |
| decompose | 0.7 % | 1.007 |
| witness_deduce | 0.6 % | 1.006 |
| contextlib | 0.5 % | 1.005 |
| induce | 0.4 % | 1.004 |
| substrates | 0.4 % | 1.004 |
| concept_graph | 0.4 % | 1.004 |
| native_factorial | 0.4 % | 1.004 |
| <frozen importlib | 0.3 % | 1.003 |
| cover | 0.3 % | 1.003 |
| native_enum | 0.3 % | 1.003 |

| function, own time | share | whole function without its Rust part | ceiling of the whole |
|---|---|---|---|
| json | 25.9 % |  |  |
| work.Meter.units.<genexpr> | 6.0 % | 6.0 % | 1.064 |
| strict._wrap.run | 3.6 % | 5.5 % | 1.059 |
| const1._lit_spec.<lambda> | 3.4 % | 3.4 % | 1.036 |
| work.Meter.units | 2.9 % | 8.9 % | 1.098 |
| work.Meter.charge | 1.3 % | 9.7 % | 1.107 |
| native_reach.Found._fill | 1.3 % | 1.4 % | 1.014 |
| cosmos.size.<genexpr> | 1.3 % | 1.3 % | 1.013 |
| pulsar._root | 1.1 % | 5.6 % | 1.059 |
| pulsar._ev | 1.0 % | 1.1 % | 1.011 |
| cosmos.infer | 0.8 % | 1.3 % | 1.014 |
| cosmos.bounded | 0.7 % | 1.6 % | 1.016 |
| work.work_mode.execute | 0.7 % | 14.4 % | 1.168 |
| solver.Rei._named.<lambda> | 0.7 % | 0.9 % | 1.009 |
| macfac.cosine.<genexpr> | 0.7 % | 0.7 % | 1.007 |
| cosmos.size | 0.7 % | 2.0 % | 1.020 |
| pulsar.bounded_dump | 0.6 % | 1.0 % | 1.010 |
| cosmos.kind | 0.6 % | 0.6 % | 1.006 |
| pulsar.evaluate_dumps | 0.5 % | 7.0 % | 1.075 |
| work._fid | 0.5 % | 0.6 % | 1.006 |
| native_exec._by_identity.<genexpr> | 0.4 % | 0.4 % | 1.004 |
| witness_deduce._filter_map | 0.4 % | 8.8 % | 1.097 |
| value_pool.props_py.occurs.<genexpr> | 0.4 % | 8.6 % | 1.095 |
| contextlib.ExitStack.__exit__ | 0.4 % | 0.5 % | 1.005 |
| strict._pre | 0.3 % | 0.3 % | 1.003 |
| <frozen importlib._handle_fromlist | 0.3 % | 0.3 % | 1.003 |
| cosmos.Table.__setitem__ | 0.3 % | 0.3 % | 1.003 |
| native_exec._by_identity | 0.3 % | 1.6 % | 1.016 |
| value_pool.props_py.<lambda> | 0.3 % | 0.3 % | 1.003 |
| strict._wrap | 0.2 % | 0.2 % | 1.002 |
| decompose.synthesize | 0.2 % | 14.9 % | 1.175 |
| native_enum.NativeEnumerator.trials.<genexpr> | 0.2 % | 0.2 % | 1.002 |
| compose1._clock | 0.2 % | 0.2 % | 1.002 |
| neuro_c2._target_relations | 0.2 % | 1.3 % | 1.013 |
| substrates.<lambda> | 0.2 % | 0.3 % | 1.003 |

Largest whole functions, Rust part taken off: multihyp.installed._solve 50.5 %, compose1.installed._solve 47.8 %, const1.installed._solve 43.6 %, solver.Rei._solve 43.2 %, solver.Rei._stages 43.1 %, reasoning._first 26.3 %, reasoning.solve 26.3 %, reasoning.run 26.3 %, native_factorial.installed.wrap.run 26.3 %, cosmos.dump 24.4 %, json.__init__.dumps 23.4 %, reasoning._decompose 16.7 %, neuro_c2.stage 16.5 %, decompose.synthesize 14.9 %, json.encoder.JSONEncoder.encode 14.9 %, work.work_mode.execute 14.4 %, const1.installed.deduce 13.7 %, deduce.deduce 13.6 %, json.encoder.JSONEncoder.iterencode 12.1 %, neuro_c2.Pool.add 11.6 %, neuro_c2.Pool.add.<genexpr> 11.5 %, witness_deduce.candidates_for 11.3 %, multihyp.installed._solve_mh2 11.0 %, value_pool.props_py 10.6 %, decompose.BodyStream.grow 10.0 %, decompose.BodyStream._walk 9.9 %, work.Meter.charge 9.7 %, work.work_mode._try 9.5 %, multihyp.collect_mh2 9.5 %, search.Enumerator._try 9.3 %, neuro_c2.search 9.2 %, search.Enumerator._try_fast 9.2 %, work.Meter.units 8.9 %, witness_deduce._filter_map 8.8 %, value_pool.props_py.occurs 8.8 %, value_pool.props_py.occurs.<genexpr> 8.6 %, neuro_c2._rounds 8.3 %, multihyp._component_run 8.2 %, work.work_mode.evaluate 7.5 %, pulsar.evaluate 7.1 %, pulsar.evaluate_dumps 7.0 %, neuro_c2.pool_from_enumerator 6.7 %, work.Meter.units.<genexpr> 6.0 %, reasoning._conceptgraph 5.9 %, reasoning._conceptgraph_share 5.9 %, neuro_c2.Pool.__init__ 5.7 %, pulsar._root 5.6 %, strict._wrap.run 5.5 %, compose1.stage 5.0 %, json.encoder.JSONEncoder.__init__ 4.7 %, concept_graph.search_share 4.2 %, backward.Backward.solve 3.9 %, reasoning._macfac 3.7 %, const1._lit_spec.<lambda> 3.4 %, solver.Rei._bidir 3.0 %, native_factorial._Native.slice 2.8 %, work._excluded 2.7 %, native_backward._loop 2.7 %, native_backward.B_scan 2.7 %, native_backward._finish 2.6 %, genesis.Genesis._backward_in 2.5 %, backward.Selective.run 2.5 %, backward.Selective.solve 2.5 %, backward.Selective._solve 2.5 %, backward.rebuilds 2.4 %, decompose.goals 2.2 %, native_backward.S_scan 2.1 %, macfac.activate 2.1 %, contextlib._GeneratorContextManager.__enter__ 2.0 %, cosmos.size 2.0 %, neuro_c2.value_features 1.7 %, decompose._subseq_labels 1.7 %, compose1.fits 1.7 %, native_exec.kernel 1.7 %, induce_sm.SMInducer.cores 1.7 %, cosmos.bounded 1.6 %, native_exec._by_identity 1.6 %, sitecustomize._install.dump 1.5 %, compose1.stage.lookup 1.5 %, graph_cache._get 1.4 %, graph_cache.shared 1.4 %, native_reach.Found.__iter__ 1.4 %, native_reach.Found._fill 1.4 %, cosmos.infer 1.3 %, neuro_c2._target_relations 1.3 %, cosmos.size.<genexpr> 1.3 %, semantic_memory.sea

| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |
|---|---|---|---|
| Kernel.execute_one | 8.6 % | 25933981 | 2.0 |
| WitnessScanner.scan | 9.3 % | 1302712 | 36.8 |
| Enumerator.batch_metered | 5.3 % | 172810 | 183.2 |
| Search.slice | 1.0 % | 2939 | 6317.5 |
| Enumerator.backward_table | 2.3 % | 1808 | 7332.1 |
| Enumerator.run_capped | 0.5 % | 333 | 27845.4 |
| concept_reach | 1.2 % | 640 | 9606.8 |
| Kernel.deduce_run | 0.4 % | 468055 | 11.3 |
| Enumerator.trials_since | 0.6 % | 2720 | 1194.8 |
| Nc2.propose | 0.5 % | 23696 | 110.7 |
| Kernel.fits_scan | 0.3 % | 1312 | 1625.0 |
| WitnessScanner.new | 0.2 % | 1867 | 466.2 |
| Search.new | 0.1 % | 2939 | 271.9 |
| Kernel.new | 0.1 % | 30896 | 24.3 |

All Rust calls with the Python they call back: 196.9 s by the wrappers' clock, 222.2 s by the sampler. Python called back from Rust: 7.5 %, mostly const1._lit_spec.<lambda> from Kernel.execute_one 2.9 %, strict._wrap.run from Search.slice 2.3 %, solver.Rei._named.<lambda> from Enumerator.run_capped 0.5 %, const1._lit_spec.<lambda> from Kernel.deduce_run 0.5 %, strict._wrap.run from Enumerator.run_capped 0.4 %, solver.Rei._named.<lambda> from Enumerator.batch_metered 0.1 %, substrates.<lambda> from Kernel.fits_scan 0.0 %, substrates.<lambda> from Enumerator.batch_metered 0.0 %.

Rust by caller: WitnessScanner.scan from native_backward._loop 9.3 %, Kernel.execute_one from work.work_mode.execute 8.6 %, Enumerator.batch_metered from native_enum.NativeEnumerator.run 5.3 %, Enumerator.backward_table from native_enum.NativeEnumerator.backward_table 2.3 %, concept_reach from native_reach.reach 1.2 %, Search.slice from native_factorial._Native.slice 1.0 %, Enumerator.trials_since from native_enum.NativeEnumerator.trials 0.6 %, Nc2.propose from neuro_c2.NativePropose.propose 0.5 %, Kernel.deduce_run from native_deduce._Ctx.run 0.4 %, Enumerator.run_capped from native_enum.make_pools_count_native 0.4 %, Kernel.fits_scan from native_fitscan.first_fit 0.3 %, WitnessScanner.new from sitecustomize._install.patch_native.new 0.2 %, Enumerator.run_capped from native_enum.row_pools_native 0.1 %, Kernel.new from sitecustomize._install.patch_native.new 0.1 %

JSON by caller: value_pool.props_py.occurs.<genexpr>:84 8.2 %, decompose._subseq_labels:88 1.6 %, value_pool.props_py:77 1.4 %, decompose.synthesize:166 1.3 %, backward.rebuilds:141 1.1 %, sitecustomize._install.dump:116 1.1 %, concept_graph.search_share:359 0.9 %, cosmos.bounded:59 0.8 %, neuro_c2.Pool.add.<genexpr>:121 0.8 %, witness.key:40 0.7 %, search.Enumerator._try_fast:189 0.6 %, concept_graph.props:61 0.6 %, neuro_c2._target_relations:185 0.6 %, solver.Rei.one_step:433 0.5 %

Lines: work.Meter.units.<genexpr>:113 6.0 %, json:249 5.7 %, json:258 5.4 %, json:105 4.7 %, const1._lit_spec.<lambda>:84 3.4 %, strict._wrap.run:81 3.1 %, json:203 2.5 %, json:234 2.4 %, work.Meter.units:111 2.0 %, json:183 1.9 %, work.Meter.charge:102 1.3 %, cosmos.size.<genexpr>:155 1.3 %, native_reach.Found._fill:44 1.3 %, json:40 1.2 %, json:180 1.1 %, json:205 1.0 %, work.Meter.units:113 0.9 %, pulsar._ev:107 0.8 %, solver.Rei._named.<lambda>:487 0.7 %, cosmos.kind:42 0.6 %, pulsar._root:151 0.5 %, work.work_mode.execute:405 0.5 %, cosmos.size:155 0.4 %, cosmos.infer:194 0.4 %, native_exec._by_identity.<genexpr>:150 0.4 %

## Lifelong

348 solves, 470 s in them by the clock (472 s CPU), 472 s by the sampler (176179 samples); outside solves 9 s.

| | s | share |
|---|---|---|
| **Rust** | 155.3 | 32.9 % |
| **Python** | 316.4 | 67.1 % |
| of it JSON (`cosmos.dump`) | 73.9 | 15.7 % |
| garbage collector (inside both) | 43.0 | 9.1 % |
| tasks with numbers: Rust | 155.3 of 471.6 | 32.9 % |

Outside solves (`harness` includes start-up and reading files; search stages here are the warm-up solve): harness 5.5 s Python + 0.0 s Rust, macfac 1.5 s Python + 0.0 s Rust, conceptgraph 0.9 s Python + 0.0 s Rust, bidir 0.5 s Python + 0.2 s Rust.

| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |
|---|---|---|---|
| decompose | 26.7 % | 9.9 % | 36.6 % |
| conceptgraph | 22.5 % | 4.6 % | 27.1 % |
| bidir | 8.7 % | 12.6 % | 21.3 % |
| macfac | 7.3 % | 4.2 % | 11.5 % |
| deduce | 1.0 % | 1.4 % | 2.5 % |
| other | 0.7 % | 0.1 % | 0.8 % |
| recall | 0.3 % | 0.1 % | 0.4 % |

| Python by module, own time | share | ceiling |
|---|---|---|
| JSON | 15.7 % | 1.186 |
| cosmos | 9.1 % | 1.100 |
| strict | 9.0 % | 1.099 |
| work | 8.0 % | 1.086 |
| _weakrefset | 6.9 % | 1.075 |
| solver | 5.3 % | 1.056 |
| pulsar | 3.6 % | 1.038 |
| context | 2.1 % | 1.022 |
| concept_graph | 1.6 % | 1.016 |
| native_reach | 1.0 % | 1.010 |
| macfac | 1.0 % | 1.010 |
| decompose | 0.8 % | 1.008 |
| numeric | 0.5 % | 1.006 |
| substrates | 0.5 % | 1.005 |
| contextlib | 0.3 % | 1.003 |
| native_exec | 0.2 % | 1.002 |
| backward | 0.2 % | 1.002 |
| search | 0.2 % | 1.002 |
| semantic_memory | 0.1 % | 1.001 |
| native_factorial | 0.1 % | 1.001 |
| run | 0.1 % | 1.001 |
| native_backward | 0.1 % | 1.001 |
| decoder | 0.1 % | 1.001 |
| deduce | 0.1 % | 1.001 |

| function, own time | share | whole function without its Rust part | ceiling of the whole |
|---|---|---|---|
| json | 15.7 % |  |  |
| strict._wrap.run | 7.4 % | 16.4 % | 1.197 |
| _weakrefset.WeakSet.__init__._remove | 6.9 % | 6.9 % | 1.075 |
| solver.Rei._named.<lambda> | 3.7 % | 5.3 % | 1.056 |
| work.Meter.units.<genexpr> | 2.5 % | 2.7 % | 1.028 |
| cosmos.bounded | 2.3 % | 5.9 % | 1.062 |
| cosmos.size.<genexpr> | 2.1 % | 2.1 % | 1.022 |
| cosmos.infer | 1.9 % | 5.7 % | 1.060 |
| context.activated.<lambda> | 1.6 % | 6.4 % | 1.069 |
| solver.calls | 1.5 % | 1.6 % | 1.017 |
| work.Meter.units | 1.3 % | 4.0 % | 1.042 |
| pulsar._root | 1.1 % | 6.6 % | 1.070 |
| work.Meter.charge | 1.1 % | 4.8 % | 1.050 |
| pulsar._ev | 1.1 % | 1.2 % | 1.012 |
| cosmos.size | 1.0 % | 3.1 % | 1.032 |
| native_reach.Found._fill | 0.9 % | 2.1 % | 1.021 |
| cosmos.kind | 0.9 % | 0.9 % | 1.009 |
| work.counting_execute.execute.ev | 0.8 % | 9.2 % | 1.101 |
| concept_graph.props | 0.8 % | 4.5 % | 1.047 |
| pulsar.bounded_dump | 0.8 % | 1.1 % | 1.011 |
| strict._pre | 0.8 % | 0.8 % | 1.008 |
| work.work_mode.execute | 0.7 % | 20.9 % | 1.265 |
| macfac.cosine.<genexpr> | 0.6 % | 1.0 % | 1.010 |
| pulsar.evaluate_dumps | 0.6 % | 8.2 % | 1.089 |
| concept_graph.props.<genexpr> | 0.5 % | 0.5 % | 1.005 |
| numeric._floor | 0.4 % | 0.5 % | 1.005 |
| strict._num | 0.3 % | 0.3 % | 1.003 |
| cosmos.elem_extra | 0.3 % | 0.3 % | 1.003 |
| context.run | 0.3 % | 4.9 % | 1.052 |
| contextlib.ExitStack.__exit__ | 0.3 % | 0.3 % | 1.003 |
| decompose.synthesize | 0.2 % | 21.6 % | 1.276 |
| substrates.<lambda> | 0.2 % | 0.7 % | 1.007 |
| work.counting_execute.execute | 0.2 % | 17.2 % | 1.208 |
| work._fid | 0.2 % | 0.3 % | 1.003 |
| strict._need_num | 0.2 % | 0.3 % | 1.003 |

Largest whole functions, Rust part taken off: reasoning.solve 56.5 %, reasoning._first 56.5 %, reasoning.run 56.5 %, native_factorial.installed.wrap.run 56.5 %, run.run_session.exam 36.2 %, reasoning._decompose 26.7 %, reasoning._conceptgraph_share 22.5 %, reasoning._conceptgraph 22.5 %, decompose.synthesize 21.6 %, work.work_mode.execute 20.9 %, work._excluded 18.0 %, work.counting_execute.execute 17.2 %, strict._wrap.run 16.4 %, concept_graph.search_share 15.5 %, cosmos.dump 15.1 %, json.__init__.dumps 14.6 %, semantic_memory._run 12.4 %, concept_graph._run 12.3 %, work.work_mode.<lambda> 12.1 %, decompose.BodyStream.grow 11.3 %, decompose.BodyStream._walk 11.0 %, work.work_mode._try 10.6 %, search.Enumerator._try 10.4 %, search.Enumerator._try_fast 10.3 %, json.encoder.JSONEncoder.encode 9.3 %, work.counting_execute.execute.ev 9.2 %, solver.Rei._bidir 8.7 %, work.work_mode.evaluate 8.7 %, work.work_mode.make_pools_count 8.5 %, native_enum.make_pools_count_native 8.5 %, pulsar.evaluate 8.2 %, pulsar.evaluate_dumps 8.2 %, json.encoder.JSONEncoder.iterencode 7.5 %, reasoning._macfac 7.3 %, _weakrefset.WeakSet.__init__._remove 6.9 %, graph_cache.shared 6.6 %, graph_cache._get 6.6 %, pulsar._root 6.6 %, context.activated.<lambda> 6.4 %, concept_graph.Graph.add 6.3 %, work.work_mode.learn_concept 6.3 %, cosmos.bounded 5.9 %, native_enum.NativeEnumerator.run 5.8 %, concept_graph.learn_concept 5.8 %, concept_graph.Graph.add_base_ops 5.8 %, cosmos.infer 5.7 %, decompose._vals 5.5 %, solver.Rei._named.<lambda> 5.3 %, native_enum.NativeEnumerator._ensure 5.0 %, context.run 4.9 %, work.Meter.charge 4.8 %, semantic_memory.search_share 4.7 %, concept_graph.props 4.5 %, work.Meter.units 4.0 %, native_factorial._Native.run 3.5 %, work.work_mode.run 3.5 %, search.Enumerator.run 3.5 %, native_factorial._Native.slice 3.4 %, cosmos.size 3.1 %, decompose.goals 2.9 %, json.encoder.JSONEncoder.__init__ 2.9 %, work.work_mode.row_pools 2.8 %, native_enum.row_pools_native 2.8 %, work.Meter.units.<genexpr> 2.7 %, decompose._subseq_labels 2.5 %, macfac.activate 2.3 %, cosmos.size.<genexpr> 2.1 %, native_reach.Found.__iter__ 2.1 %, native_reach.Found._fill 2.1 %, context.deps_of 1.8 %, solver.calls 1.6 %, genesis.Genesis._backward_in 1.6 %, backward.Selective.run 1.4 %, backward.Selective.solve 1.4 %, backward.Backward.solve 1.4 %, backward.Selective._solve 1.4 %, pulsar._ev 1.2 %, macfac.activate.<genexpr> 1.1 %, pulsar.bounded_dump 1.1 %, macfac.cosine 1.1 %, native_backward.S_scan 1.0 %, deduce.deduce 1.0 %, macfac.cosine.<genexpr> 1.0 %, strict._wrap_higher.run 1.0 %, cosmos.kind 0.9 %, strict._wrap_higher.run.checked 0.

| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |
|---|---|---|---|
| Kernel.execute_one | 19.5 % | 17919261 | 4.6 |
| Enumerator.run_capped | 4.3 % | 2267 | 32928.2 |
| Search.slice | 0.8 % | 1979 | 9326.9 |
| WitnessScanner.scan | 3.1 % | 333374 | 41.5 |
| Enumerator.batch_metered | 1.5 % | 43655 | 270.4 |
| concept_reach | 1.8 % | 536 | 14445.3 |
| Kernel.fits_scan | 0.0 % | 1114 | 3272.7 |
| Kernel.deduce_filter_scan | 0.8 % | 1296 | 2413.8 |
| Enumerator.trials_since | 0.1 % | 1114 | 2644.9 |
| Enumerator.backward_table | 0.4 % | 553 | 4336.4 |
| Kernel.deduce_run | 0.1 % | 106545 | 20.8 |
| Search.level_slice | 0.1 % | 2636 | 707.8 |
| Search.new | 0.2 % | 1979 | 408.7 |
| WitnessScanner.new | 0.1 % | 1084 | 364.6 |

All Rust calls with the Python they call back: 227.3 s by the wrappers' clock, 236.1 s by the sampler. Python called back from Rust: 17.1 %, mostly strict._wrap.run from Enumerator.run_capped 3.6 %, solver.Rei._named.<lambda> from Enumerator.run_capped 3.0 %, strict._wrap.run from Search.slice 2.2 %, context.activated.<lambda> from Enumerator.run_capped 1.1 %, _weakrefset.WeakSet.__init__._remove from Enumerator.trials_since 0.5 %, solver.Rei._named.<lambda> from Enumerator.batch_metered 0.3 %, _weakrefset.WeakSet.__init__._remove from Search.level_slice 0.3 %, solver.Rei._named.<lambda> from Kernel.fits_scan 0.2 %.

Rust by caller: Kernel.execute_one from work.work_mode.execute 19.5 %, WitnessScanner.scan from native_backward._loop 3.1 %, Enumerator.run_capped from native_enum.make_pools_count_native 3.1 %, concept_reach from native_reach.reach 1.8 %, Enumerator.batch_metered from native_enum.NativeEnumerator.run 1.5 %, Enumerator.run_capped from native_enum.row_pools_native 1.2 %, Search.slice from native_factorial._Native.slice 0.8 %, Kernel.deduce_filter_scan from native_deduce._Ctx.filter_scan 0.8 %, Enumerator.backward_table from native_enum.NativeEnumerator.backward_table 0.4 %, Search.new from sitecustomize._install.patch_native.new 0.2 %, Enumerator.trials_since from native_enum.NativeEnumerator.trials 0.1 %, Kernel.deduce_run from native_deduce._Ctx.run 0.1 %, WitnessScanner.new from sitecustomize._install.patch_native.new 0.1 %, Search.level_slice from native_factorial._LevelView._fill 0.1 %

JSON by caller: cosmos.bounded:59 3.2 %, concept_graph.props:61 3.2 %, decompose._subseq_labels:88 2.2 %, decompose.synthesize:166 1.3 %, concept_graph.search_share:359 1.0 %, search.Enumerator._try_fast:189 0.6 %, sitecustomize._install.dump:116 0.5 %, concept_graph.relations:80 0.4 %, semantic_memory.similarity.<genexpr>:58 0.4 %, cosmos.unique:66 0.3 %, backward.rebuilds:141 0.3 %, concept_graph.relations:81 0.3 %, decompose.goals:113 0.3 %, work.work_mode.learn_concept:547 0.3 %

Lines: _weakrefset.WeakSet.__init__._remove:39 6.9 %, strict._wrap.run:81 6.1 %, solver.Rei._named.<lambda>:487 3.7 %, json:249 3.7 %, json:258 3.0 %, json:105 2.9 %, work.Meter.units.<genexpr>:113 2.5 %, cosmos.size.<genexpr>:155 2.1 %, context.activated.<lambda>:198 1.6 %, json:203 1.6 %, json:234 1.6 %, json:183 1.2 %, work.Meter.charge:102 1.1 %, cosmos.bounded:50 1.0 %, cosmos.infer:194 1.0 %, cosmos.kind:42 0.9 %, strict._wrap.run:82 0.9 %, native_reach.Found._fill:44 0.9 %, work.Meter.units:111 0.9 %, solver.calls:200 0.8 %, pulsar._ev:107 0.8 %, cosmos.bounded:53 0.8 %, strict._pre:67 0.7 %, cosmos.size:155 0.7 %, json:40 0.7 %

## Lifelong, ONE REI

348 solves, 398 s in them by the clock (399 s CPU), 399 s by the sampler (160290 samples); outside solves 10 s.

| | s | share |
|---|---|---|
| **Rust** | 111.8 | 28.0 % |
| **Python** | 287.3 | 72.0 % |
| of it JSON (`cosmos.dump`) | 83.0 | 20.8 % |
| garbage collector (inside both) | 44.5 | 11.2 % |
| tasks with numbers: Rust | 111.8 of 399.1 | 28.0 % |

Outside solves (`harness` includes start-up and reading files; search stages here are the warm-up solve): harness 4.1 s Python + 0.0 s Rust, offer, running entries 1.7 s Python + 0.6 s Rust, macfac 1.5 s Python + 0.0 s Rust, conceptgraph 0.9 s Python + 0.0 s Rust, bidir 0.4 s Python + 0.2 s Rust, offer, ranking 0.3 s Python + 0.0 s Rust, consolidate 0.1 s Python + 0.0 s Rust.

| stage (`mh:` = run again by the multi-hypothesis step) | Python | Rust | all |
|---|---|---|---|
| neuro_c2 | 15.1 % | 4.0 % | 19.1 % |
| decompose | 16.4 % | 2.6 % | 19.0 % |
| conceptgraph | 12.0 % | 2.4 % | 14.5 % |
| compose1 | 5.3 % | 6.3 % | 11.6 % |
| bidir | 3.7 % | 7.4 % | 11.1 % |
| deduce | 7.8 % | 1.9 % | 9.7 % |
| macfac | 2.5 % | 0.7 % | 3.2 % |
| other | 2.8 % | 0.3 % | 3.1 % |
| mh:deduce | 1.7 % | 0.4 % | 2.1 % |
| mh:decompose | 1.5 % | 0.3 % | 1.8 % |
| mh:bidir | 0.4 % | 1.1 % | 1.5 % |
| mh:conceptgraph | 1.0 % | 0.3 % | 1.3 % |
| mh:macfac | 1.0 % | 0.3 % | 1.2 % |
| const1 | 0.4 % | 0.0 % | 0.5 % |
| mh:mh collect | 0.1 % | 0.0 % | 0.1 % |
| mh select | 0.1 % | 0.0 % | 0.1 % |
| mh collect | 0.0 % | 0.0 % | 0.0 % |
| mh constants | 0.0 % | 0.0 % | 0.0 % |

| Python by module, own time | share | ceiling |
|---|---|---|
| JSON | 20.8 % | 1.263 |
| work | 16.3 % | 1.195 |
| cosmos | 10.5 % | 1.117 |
| solver | 4.9 % | 1.052 |
| strict | 4.4 % | 1.046 |
| const1 | 2.7 % | 1.028 |
| pulsar | 2.7 % | 1.027 |
| native_reach | 1.5 % | 1.015 |
| native_exec | 1.1 % | 1.011 |
| neuro_c2 | 0.8 % | 1.008 |
| macfac | 0.8 % | 1.008 |
| compose1 | 0.7 % | 1.007 |
| value_pool | 0.6 % | 1.006 |
| decompose | 0.5 % | 1.005 |
| substrates | 0.4 % | 1.004 |
| backward | 0.4 % | 1.004 |
| witness_deduce | 0.4 % | 1.004 |
| contextlib | 0.3 % | 1.003 |
| induce | 0.3 % | 1.003 |
| native_backward | 0.3 % | 1.003 |
| concept_graph | 0.2 % | 1.002 |
| native_enum | 0.2 % | 1.002 |
| native_factorial | 0.2 % | 1.002 |
| <frozen importlib | 0.2 % | 1.002 |

| function, own time | share | whole function without its Rust part | ceiling of the whole |
|---|---|---|---|
| json | 20.8 % |  |  |
| work.Meter.units.<genexpr> | 7.7 % | 7.7 % | 1.084 |
| solver.Rei._named.<lambda> | 4.8 % | 15.7 % | 1.187 |
| strict._wrap.run | 3.4 % | 12.9 % | 1.148 |
| cosmos.infer | 3.4 % | 4.7 % | 1.049 |
| work.Meter.units | 3.3 % | 11.1 % | 1.124 |
| const1._lit_spec.<lambda> | 2.4 % | 2.4 % | 1.025 |
| cosmos.bounded | 2.4 % | 6.0 % | 1.064 |
| cosmos.size.<genexpr> | 2.2 % | 2.2 % | 1.022 |
| work.Meter.charge | 1.8 % | 12.5 % | 1.143 |
| native_reach.Found._fill | 1.4 % | 1.4 % | 1.015 |
| work.work_mode.execute | 1.0 % | 32.4 % | 1.479 |
| cosmos.size | 1.0 % | 3.2 % | 1.033 |
| work.counting_execute.execute.ev | 0.9 % | 10.5 % | 1.117 |
| pulsar._ev | 0.8 % | 0.8 % | 1.009 |
| pulsar._root | 0.8 % | 6.2 % | 1.066 |
| cosmos.kind | 0.8 % | 0.8 % | 1.008 |
| pulsar.bounded_dump | 0.5 % | 0.8 % | 1.008 |
| macfac.cosine.<genexpr> | 0.5 % | 0.5 % | 1.005 |
| pulsar.evaluate_dumps | 0.4 % | 7.2 % | 1.078 |
| strict._pre | 0.4 % | 0.5 % | 1.005 |
| native_exec._by_identity.<genexpr> | 0.3 % | 0.3 % | 1.004 |
| work._fid | 0.3 % | 0.4 % | 1.004 |
| witness_deduce._filter_map | 0.3 % | 7.0 % | 1.075 |
| value_pool.props_py.occurs.<genexpr> | 0.3 % | 6.3 % | 1.068 |
| work.counting_execute.execute | 0.3 % | 15.9 % | 1.190 |
| cosmos.elem_extra | 0.3 % | 0.3 % | 1.003 |
| work.work_mode.<lambda> | 0.3 % | 4.2 % | 1.044 |
| substrates.<lambda> | 0.2 % | 0.7 % | 1.007 |
| compose1._partial_index | 0.2 % | 0.2 % | 1.002 |
| native_exec._by_identity | 0.2 % | 1.2 % | 1.012 |
| strict._num | 0.2 % | 0.2 % | 1.002 |
| contextlib.ExitStack.__exit__ | 0.2 % | 0.2 % | 1.002 |
| <frozen importlib._handle_fromlist | 0.2 % | 0.2 % | 1.002 |
| strict._wrap | 0.2 % | 0.2 % | 1.002 |

Largest whole functions, Rust part taken off: multihyp.installed._solve 55.4 %, compose1.installed._solve 53.7 %, const1.installed._solve 48.9 %, solver.Rei._solve 48.5 %, solver.Rei._stages 48.4 %, reasoning.solve 34.6 %, reasoning._first 34.6 %, reasoning.run 34.6 %, native_factorial.installed.wrap.run 34.6 %, work.work_mode.execute 32.4 %, cosmos.dump 19.7 %, json.__init__.dumps 18.9 %, reasoning._decompose 17.9 %, decompose.synthesize 16.3 %, work.counting_execute.execute 15.9 %, solver.Rei._named.<lambda> 15.7 %, neuro_c2.stage 15.2 %, reasoning._conceptgraph 13.2 %, reasoning._conceptgraph_share 13.2 %, strict._wrap.run 12.9 %, work.Meter.charge 12.5 %, concept_graph.search_share 12.4 %, json.encoder.JSONEncoder.encode 12.3 %, work.Meter.units 11.1 %, work.counting_execute.execute.ev 10.5 %, json.encoder.JSONEncoder.iterencode 10.0 %, semantic_memory._run 9.7 %, concept_graph._run 9.6 %, const1.installed.deduce 9.6 %, deduce.deduce 9.5 %, decompose.BodyStream._walk 9.2 %, decompose.BodyStream.grow 9.2 %, work.work_mode._try 8.9 %, search.Enumerator._try 8.7 %, search.Enumerator._try_fast 8.7 %, neuro_c2.Pool.add 8.3 %, witness_deduce.candidates_for 8.2 %, neuro_c2.Pool.add.<genexpr> 8.2 %, neuro_c2.search 7.9 %, work.Meter.units.<genexpr> 7.7 %, value_pool.props_py 7.6 %, multihyp.installed._solve_mh2 7.5 %, work.work_mode.evaluate 7.5 %, neuro_c2._rounds 7.3 %, pulsar.evaluate 7.2 %, pulsar.evaluate_dumps 7.2 %, witness_deduce._filter_map 7.0 %, multihyp.collect_mh2 6.6 %, neuro_c2.pool_from_enumerator 6.5 %, value_pool.props_py.occurs 6.4 %, value_pool.props_py.occurs.<genexpr> 6.3 %, pulsar._root 6.2 %, cosmos.bounded 6.0 %, multihyp._component_run 5.8 %, compose1.stage 5.4 %, cosmos.infer 4.7 %, decompose._vals 4.4 %, solver.Rei._bidir 4.2 %, work.work_mode.<lambda> 4.2 %, work._excluded 4.1 %, neuro_c2.Pool.__init__ 4.1 %, native_enum.NativeEnumerator.run 4.0 %, json.encoder.JSONEncoder.__init__ 3.7 %, reasoning._macfac 3.5 %, cosmos.size 3.2 %, const1._lit_spec.<lambda> 2.4 %, work.work_mode.make_pools_count 2.4 %, native_enum.make_pools_count_native 2.4 %, cosmos.size.<genexpr> 2.2 %, backward.Backward.solve 1.9 %, compose1.fits 1.9 %, semantic_memory.search_share 1.7 %, native_factorial._Native.slice 1.7 %, decompose.goals 1.6 %, genesis.Genesis._backward_in 1.6 %, backward.Selective.run 1.5 %, backward.Selective.solve 1.5 %, macfac.activate 1.5 %, backward.Selective._solve 1.5 %, compose1.fits.<genexpr> 1.5 %, native_reach.Found.__iter__ 1.4 %, native_enum.NativeEnumerator._ensure 1.4 %, native_reach.Found._fill 1.4 %, sitecustomize._install.dump 1.4 %, contextlib._GeneratorContextMan

| Rust entry point | sampler | calls | µs per call (clock, Python called back included) |
|---|---|---|---|
| Kernel.execute_one | 12.6 % | 27725302 | 2.4 |
| Enumerator.batch_metered | 3.2 % | 76090 | 276.5 |
| WitnessScanner.scan | 5.6 % | 414827 | 48.5 |
| Enumerator.run_capped | 0.8 % | 382 | 42092.1 |
| Search.slice | 0.8 % | 1445 | 5922.1 |
| Enumerator.backward_table | 2.1 % | 827 | 9783.6 |
| concept_reach | 1.1 % | 307 | 13436.3 |
| Kernel.deduce_run | 0.2 % | 174417 | 15.4 |
| Kernel.fits_scan | 0.0 % | 630 | 3094.2 |
| Enumerator.trials_since | 0.4 % | 1310 | 1066.9 |
| Nc2.propose | 0.3 % | 11450 | 104.9 |
| Search.level_slice | 0.2 % | 1385 | 595.1 |
| WitnessScanner.new | 0.2 % | 831 | 593.0 |
| Search.new | 0.2 % | 1445 | 314.3 |

All Rust calls with the Python they call back: 153.7 s by the wrappers' clock, 167.8 s by the sampler. Python called back from Rust: 14.0 %, mostly const1._lit_spec.<lambda> from Kernel.execute_one 2.2 %, solver.Rei._named.<lambda> from Kernel.execute_one 2.0 %, strict._wrap.run from Search.slice 1.5 %, solver.Rei._named.<lambda> from Enumerator.batch_metered 1.3 %, solver.Rei._named.<lambda> from Enumerator.run_capped 1.0 %, strict._wrap.run from Enumerator.run_capped 0.7 %, solver.Rei._named.<lambda> from Kernel.fits_scan 0.3 %, const1._lit_spec.<lambda> from Kernel.deduce_run 0.2 %.

Rust by caller: Kernel.execute_one from work.work_mode.execute 12.6 %, WitnessScanner.scan from native_backward._loop 5.6 %, Enumerator.batch_metered from native_enum.NativeEnumerator.run 3.2 %, Enumerator.backward_table from native_enum.NativeEnumerator.backward_table 2.1 %, concept_reach from native_reach.reach 1.1 %, Search.slice from native_factorial._Native.slice 0.8 %, Enumerator.run_capped from native_enum.make_pools_count_native 0.5 %, Enumerator.trials_since from native_enum.NativeEnumerator.trials 0.4 %, Nc2.propose from neuro_c2.NativePropose.propose 0.3 %, Enumerator.run_capped from native_enum.row_pools_native 0.3 %, Kernel.deduce_run from native_deduce._Ctx.run 0.2 %, Search.level_slice from native_factorial._LevelView._fill 0.2 %, WitnessScanner.new from sitecustomize._install.patch_native.new 0.2 %, Search.new from sitecustomize._install.patch_native.new 0.2 %

JSON by caller: value_pool.props_py.occurs.<genexpr>:84 6.0 %, cosmos.bounded:59 3.4 %, decompose._subseq_labels:88 1.3 %, value_pool.props_py:77 0.9 %, decompose.synthesize:166 0.8 %, sitecustomize._install.dump:116 0.8 %, concept_graph.search_share:359 0.6 %, neuro_c2.Pool.add.<genexpr>:121 0.5 %, backward.rebuilds:141 0.5 %, solver.Rei.one_step:433 0.4 %, search.Enumerator._try_fast:189 0.4 %, compose1.fits.<genexpr>:135 0.4 %, neuro_c2._target_relations:185 0.3 %, neuro_c2._target_relations:186 0.3 %

Lines: work.Meter.units.<genexpr>:113 7.7 %, solver.Rei._named.<lambda>:487 4.8 %, json:249 4.7 %, json:258 4.5 %, json:105 3.7 %, strict._wrap.run:81 2.6 %, const1._lit_spec.<lambda>:84 2.4 %, work.Meter.units:111 2.3 %, cosmos.size.<genexpr>:155 2.2 %, json:203 2.0 %, json:234 1.9 %, work.Meter.charge:102 1.8 %, cosmos.infer:194 1.7 %, json:183 1.5 %, native_reach.Found._fill:44 1.4 %, cosmos.infer:175 1.3 %, cosmos.bounded:50 1.1 %, json:40 0.9 %, work.Meter.units:113 0.9 %, json:205 0.8 %, work.work_mode.execute:405 0.8 %, json:180 0.8 %, cosmos.kind:42 0.8 %, cosmos.bounded:53 0.7 %, pulsar._ev:107 0.7 %

### Choosing what to offer, before each solve (not in the solve times above)

| session | solves | learned entries that run | charged, reference s per solve | running entries, s per solve | ranking, s per solve | the solve itself, s |
|---|---|---|---|---|---|---|
| 1 | 74 | 24 | 0.017 | 0.003 | 0.001 | 1.19 |
| 2 | 74 | 52 | 0.050 | 0.008 | 0.001 | 1.15 |
| 3 | 74 | 60 | 0.060 | 0.006 | 0.001 | 1.08 |
| 4 | 126 | 71 | 0.069 | 0.008 | 0.001 | 1.19 |

Extrapolated (charged work and running entries in proportion to the number of entries, ranking to entries times all names, 64 of them not learned here; the sessions above show how well that holds):

| learned entries | charged, reference s per solve | running entries, s | ranking, s |
|---|---|---|---|
| 120 | 0.11 | 0.01 | 0.00 |
| 250 | 0.24 | 0.03 | 0.01 |
| 500 | 0.48 | 0.06 | 0.03 |
| 1000 | 0.96 | 0.12 | 0.13 |

## The border

`Kernel.execute_one`, 5968 sampled calls replayed (66 end in an error; 32 left out), 1.3 µs each: empty call 14 %, reading the program 59 %, values in and out 7 %, exception objects 0 %, evaluation 20 %. Of the single-shot wall time the border is about 6.9 %, reading programs alone 5.1 %. 83 % of the calls repeat the program of the call before.


## Code REI uses

Code lines without blanks, comments and docstrings. "In functions entered" counts whole top-level functions and methods that ran at least once.

| file | code lines | in functions entered | single shot | lifelong solving | ONE REI, lifelong solving | between lifelong solves (learning, harness calls) | lines that ran |
|---|---|---|---|---|---|---|---|
| **all files used** | 13465 | 7345 | 6458 | 3323 | 6230 | 1567 | 6537 |
| rei/const1.py | 580 | 498 | 498 | 0 | 486 | 78 | 494 |
| rei/solver.py | 584 | 429 | 247 | 264 | 247 | 270 | 282 |
| rei/multihyp.py | 542 | 413 | 413 | 0 | 413 | 135 | 338 |
| rei/work.py | 430 | 391 | 343 | 343 | 343 | 288 | 306 |
| rei/cover.py | 447 | 364 | 364 | 0 | 257 | 0 | 365 |
| rei/native_factorial.py | 464 | 308 | 300 | 308 | 308 | 0 | 218 |
| rei/compose1.py | 339 | 293 | 293 | 0 | 293 | 47 | 267 |
| rei/neuro_c2.py | 533 | 290 | 290 | 0 | 290 | 44 | 314 |
| rei/induce.py | 315 | 245 | 245 | 0 | 245 | 0 | 287 |
| rei/induce_sm.py | 276 | 216 | 216 | 0 | 98 | 0 | 227 |
| engine/exnihilo/backward.py | 277 | 216 | 216 | 216 | 216 | 0 | 136 |
| rei/deduce.py | 212 | 195 | 125 | 195 | 125 | 0 | 149 |
| rei/verifier.py | 240 | 176 | 176 | 0 | 176 | 0 | 181 |
| rei/defaults.py | 214 | 172 | 149 | 79 | 149 | 0 | 119 |
| engine/exnihilo/cosmos.py | 978 | 154 | 144 | 142 | 144 | 93 | 135 |
| engine/exnihilo/concept_graph.py | 298 | 145 | 145 | 145 | 145 | 0 | 131 |
| rei/witness.py | 245 | 142 | 142 | 0 | 142 | 0 | 175 |
| rei/native_enum.py | 166 | 137 | 137 | 137 | 137 | 0 | 104 |
| engine/exnihilo/search.py | 226 | 132 | 132 | 132 | 132 | 80 | 91 |
| rei/libbound.py | 169 | 131 | 0 | 131 | 0 | 51 | 102 |
| engine/exnihilo/pulsar.py | 334 | 129 | 109 | 109 | 109 | 121 | 104 |
| engine/exnihilo/decompose.py | 140 | 129 | 129 | 129 | 129 | 0 | 117 |
| rei/witness_deduce.py | 125 | 116 | 116 | 0 | 116 | 0 | 111 |
| rei/induce_cond.py | 133 | 116 | 116 | 0 | 116 | 0 | 119 |
| rei/onerei.py | 125 | 110 | 0 | 0 | 0 | 110 | 94 |
| rei/lang_str.py | 486 | 103 | 103 | 0 | 103 | 13 | 91 |
| rei/context.py | 161 | 103 | 0 | 56 | 0 | 58 | 78 |
| rei/native_backward.py | 122 | 101 | 101 | 101 | 101 | 0 | 72 |
| engine/exnihilo/reasoning.py | 257 | 100 | 100 | 100 | 100 | 0 | 76 |
| rei/meta1.py | 120 | 94 | 94 | 0 | 94 | 0 | 68 |
| engine/exnihilo/macfac.py | 101 | 90 | 90 | 90 | 90 | 0 | 69 |
| rei/relate.py | 94 | 77 | 77 | 0 | 77 | 0 | 77 |
| engine/exnihilo/strict.py | 81 | 67 | 67 | 67 | 67 | 0 | 56 |
| rei/sm_router.py | 69 | 63 | 63 | 0 | 63 | 0 | 66 |
| rei/teach.py | 168 | 61 | 61 | 0 | 61 | 0 | 45 |
| rei/scheduler.py | 230 | 60 | 42 | 60 | 42 | 0 | 39 |
| rei/native_exec.py | 119 | 58 | 58 | 58 | 58 | 22 | 48 |
| engine/exnihilo/semantic_memory.py | 177 | 57 | 57 | 57 | 57 | 0 | 45 |
| rei/bench.py | 191 | 54 | 0 | 0 | 0 | 54 | 43 |
| engine/exnihilo/genesis.py | 257 | 48 | 48 | 48 | 48 | 0 | 38 |
| rei/native_fitscan.py | 57 | 47 | 47 | 47 | 47 | 0 | 28 |
| engine/exnihilo/typed.py | 105 | 42 | 42 | 42 | 42 | 0 | 25 |
| engine/exnihilo/positional.py | 52 | 42 | 32 | 26 | 33 | 13 | 33 |
| rei/portfolio.py | 461 | 41 | 41 | 41 | 41 | 0 | 24 |
| rei/hole1.py | 157 | 41 | 41 | 0 | 41 | 0 | 60 |
| rei/native_deduce.py | 49 | 41 | 27 | 41 | 27 | 0 | 26 |
| engine/exnihilo/numeric.py | 42 | 36 | 36 | 36 | 36 | 0 | 28 |
| rei/translate.py | 38 | 35 | 0 | 0 | 0 | 35 | 24 |
| engine/exnihilo/schedule.py | 60 | 34 | 9 | 9 | 9 | 25 | 28 |
| rei/native_reach.py | 37 | 29 | 29 | 29 | 29 | 0 | 22 |
| rei/graph_cache.py | 34 | 22 | 22 | 22 | 22 | 0 | 20 |
| rei/value_pool.py | 57 | 22 | 22 | 0 | 22 | 0 | 32 |
| engine/exnihilo/folds.py | 30 | 20 | 20 | 20 | 20 | 0 | 14 |
| engine/exnihilo/substrates.py | 52 | 18 | 18 | 18 | 18 | 4 | 32 |
| rei/backend.py | 72 | 16 | 0 | 0 | 0 | 16 | 15 |
| rei/stage_pools.py | 71 | 14 | 14 | 0 | 14 | 0 | 29 |
| rei/study.py | 79 | 12 | 12 | 0 | 12 | 0 | 25 |
| rei/seqtypes.py | 388 | 10 | 10 | 0 | 10 | 0 | 126 |
| engine/exnihilo/domains.py | 80 | 8 | 8 | 8 | 8 | 0 | 6 |
| engine/exnihilo/witnesses.py | 111 | 8 | 8 | 3 | 8 | 0 | 6 |
| engine/exnihilo/traces.py | 54 | 8 | 8 | 8 | 8 | 0 | 7 |
| rei/runinfo.py | 64 | 8 | 0 | 0 | 0 | 8 | 26 |
| engine/exnihilo/probe.py | 82 | 6 | 6 | 6 | 6 | 0 | 21 |
| engine/exnihilo/lineage.py | 138 | 2 | 0 | 0 | 0 | 2 | 2 |
| rei/limits.py | 70 | 0 | 0 | 0 | 0 | 0 | 1 |

- check, every task has a row in both runs, no error rows: PASS
- check, profiled rows equal the plain rows (programs, routes, charged units): PASS
- check, Lifelong: profiled rows equal the plain ones, no error rows: PASS
- check, Lifelong, ONE REI: profiled rows equal the plain ones, no error rows: PASS
- check, every solve started in the full language: PASS
- check, every solve was seen by the profiler: PASS
- check, sampler and clock agree (solves within 5 %, Rust calls within 25 %): PASS
- check, Rust ran: PASS
