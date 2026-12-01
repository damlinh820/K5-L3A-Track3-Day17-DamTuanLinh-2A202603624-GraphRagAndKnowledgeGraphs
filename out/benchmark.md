# Benchmark results

25 questions · generator = MODEL_STRONG (`gpt-6-luna`) · judge = same model, judge cost excluded

prices (USD per 1M tokens in / out, as recorded per row): strong 2 / 10 · fast 0.1 / 0.5

| system | accuracy | gold-page recall | latency (s) | LLM calls | tokens in / out | cost / q (USD) | errors |
|---|---|---|---|---|---|---|---|
| closed_book | 6% | 0% | 4.73 | 1.0 | 51 / 457 | 0.0047 | 0 |
| flat | 80% | 93% | 1.79 | 1.0 | 999 / 88 | 0.0029 | 0 |
| agentic | 90% | 92% | 3.27 | 2.4 | 2152 / 126 | 0.0026 | 0 |
| wiki | 58% | 93% | 1.81 | 1.0 | 1457 / 105 | 0.0040 | 0 |
| graph | 76% | 73% | 1.82 | 1.0 | 2017 / 97 | 0.0050 | 0 |
| hybrid | 78% | 98% | 1.86 | 1.0 | 2203 / 115 | 0.0056 | 0 |

## Accuracy by question type

| type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|
| aggregation (n=2) | 0% | 75% | 100% | 50% | 50% | 50% |
| conflict (n=1) | 0% | 50% | 50% | 100% | 100% | 100% |
| cross_component (n=3) | 17% | 100% | 100% | 50% | 50% | 67% |
| multi_hop (n=4) | 12% | 88% | 88% | 75% | 50% | 62% |
| single_hop (n=13) | 4% | 81% | 96% | 46% | 88% | 92% |
| unanswerable (n=2) | 0% | 50% | 50% | 100% | 100% | 50% |

## One-off indexing cost

| index | LLM calls | tokens in / out | LLM time (s) | cost (USD) |
|---|---|---|---|---|
| wiki | 122 | 174411 / 49757 | 432.1 | 0.4114 |
| graph | 110 | 120062 / 144575 | 1064.6 | 1.6859 |

## Per-question scores

| id | type | closed_book | flat | agentic | wiki | graph | hybrid |
|---|---|---|---|---|---|---|---|
| q01 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q02 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q03 | single_hop | 0.5 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q04 | single_hop | 0.0 | 1.0 | 1.0 | 0.5 | 1.0 | 1.0 |
| q05 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q06 | multi_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q07 | aggregation | 0.0 | 0.5 | 1.0 | 1.0 | 0.0 | 0.0 |
| q08 | single_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q09 | cross_component | 0.0 | 1.0 | 1.0 | 0.0 | 0.5 | 0.5 |
| q10 | cross_component | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q11 | conflict | 0.0 | 0.5 | 0.5 | 1.0 | 1.0 | 1.0 |
| q12 | single_hop | 0.0 | 0.5 | 0.5 | 0.5 | 0.0 | 1.0 |
| q13 | single_hop | 0.0 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q14 | cross_component | 0.5 | 1.0 | 1.0 | 0.5 | 0.0 | 0.5 |
| q15 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q16 | single_hop | 0.0 | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q17 | multi_hop | 0.5 | 1.0 | 1.0 | 0.5 | 0.0 | 0.0 |
| q18 | multi_hop | 0.0 | 0.5 | 0.5 | 0.5 | 0.0 | 0.5 |
| q19 | single_hop | 0.0 | 1.0 | 1.0 | 0.5 | 0.5 | 0.0 |
| q20 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q21 | aggregation | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q22 | single_hop | 0.0 | 1.0 | 1.0 | 0.0 | 1.0 | 1.0 |
| q23 | multi_hop | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q24 | unanswerable | 0.0 | 1.0 | 1.0 | 1.0 | 1.0 | 1.0 |
| q25 | unanswerable | 0.0 | 0.0 | 0.0 | 1.0 | 1.0 | 0.0 |

Prices come from PRICE_* in .env at run time (placeholders unless you set them); indexing cost is priced when the index is built. Latency = max(wall time, recorded LLM time): cache hits replay the original call latency.
