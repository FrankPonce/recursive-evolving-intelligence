## Single shot

- clock 316.9 s; sampler as reported 371.1 s (+17.1 %); counted twice 3.9 s; corrected at most 367.2 s (+15.9 %)
- Rust alone: sampler 280.8 s = 13.8 % of 2027 s; clock less the Python called back 230.4 s = 11.4 %

| entry point | calls | clock s | sampler s | of it in a nested Rust call | difference per call, µs |
|---|---|---|---|---|---|
| Kernel.execute_one | 25948129 | 109.4 | 145.7 | 0.0 | 1.4 |
| WitnessScanner.scan | 1302712 | 90.7 | 100.6 | 0.0 | 7.6 |
| Search.slice | 2939 | 34.8 | 36.8 | 0.0 | 686.7 |
| Enumerator.batch_metered | 89077 | 30.3 | 31.3 | 1.0 | 11.2 |
| Enumerator.run_capped | 276 | 13.7 | 16.1 | 2.6 | 9008.9 |
| Kernel.deduce_run | 468055 | 10.9 | 11.6 | 0.1 | 1.6 |
| concept_reach | 640 | 10.2 | 11.0 | 0.0 | 1291.0 |
| Enumerator.backward_table | 625 | 6.0 | 5.7 | 0.0 | -494.6 |

## Lifelong

- clock 262.3 s; sampler as reported 333.7 s (+27.2 %); counted twice 54.9 s; corrected at most 278.9 s (+6.3 %)
- Rust alone: sampler 197.1 s = 25.7 % of 767 s; clock less the Python called back 180.6 s = 23.6 %

| entry point | calls | clock s | sampler s | of it in a nested Rust call | difference per call, µs |
|---|---|---|---|---|---|
| Kernel.execute_one | 11064852 | 115.9 | 132.7 | 0.0 | 1.5 |
| Enumerator.run_capped | 1132 | 63.8 | 92.5 | 29.9 | 25384.6 |
| Search.slice | 1227 | 24.5 | 29.6 | 5.0 | 4156.0 |
| WitnessScanner.scan | 215773 | 16.8 | 18.3 | 0.0 | 7.1 |
| Enumerator.batch_metered | 26947 | 15.4 | 26.8 | 12.3 | 424.5 |
| concept_reach | 333 | 8.2 | 8.5 | 0.0 | 919.9 |
| Kernel.fits_scan | 692 | 5.4 | 10.0 | 5.2 | 6689.3 |
| Kernel.deduce_run | 67891 | 3.6 | 5.8 | 2.4 | 32.3 |

