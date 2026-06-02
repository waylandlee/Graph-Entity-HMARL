# M8 / KEEP Strict Evaluation Alignment

## Purpose

This audit supplements the M8/KEEP comparison by aligning the reward aggregation column used for paper tables. It does not add new training and does not rerun the 100 x 500 evaluation.

## Strict score definitions

- KEEP upstream evaluator: after each environment step, append `mean(rew.values())`; the episode score is `sum(r)`; the reported standard deviation is Python `statistics.stdev`, i.e. sample standard deviation.
- M8 project evaluator: legacy `total_return` sums all blue-agent returns and is therefore not directly comparable with KEEP's per-step mean score.
- KEEP-comparable M8 column: `step_mean_reward_score = sum_t mean_i reward_{i,t}` when explicitly recorded. For this legacy M8 run the field is absent, so the audited fallback is `mean_agent_return`.

## Fallback audit for the legacy M8 official-style run

- M8 run directory: `runs/m8_official_style_100x500_dynamic_seed702_eval5001`
- Episodes: 100; recorded steps per episode: [499]
- Explicit `step_mean_reward_score` present: False
- Fallback used: True
- Fixed active blue-agent set verified: True; agent counts: [5]; agent set count: 1
- Per-agent returns equal in every episode: True
- `sum(per_agent_return) == total_return`: True
- `mean(per_agent_return) == mean_agent_return`: True

Therefore, for this run, `mean_agent_return` is mathematically equivalent to the KEEP-style per-step mean reward sum, conditional on the recorded fixed 5-agent/equal-return structure. This is still a fallback, not a replacement for rerunning with explicit `step_mean_reward_score` logging.

## Aligned result table

| Method | Episodes | KEEP-style mean score | Sample std | Raw total mean | Raw total sample std | Safety diagnostics | Score source |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M8 dynamic Graph-HMARL | 100 | -6706.21 | 1464.759182 | -33531.05 | 7323.795909 | invalid max 0; critical max 0 | fallback from audited `mean_agent_return` |
| KEEP reproduced | 100 | -195.1 | 65.2865 | n/a | n/a | not exposed | upstream `evaluation.py` score |

## Strict interpretation

- On the KEEP-style score column, M8 is lower than KEEP by -6511.11 points because rewards are negative and higher/less negative is better.
- The absolute magnitude of M8's negative score is about 34.37 x KEEP's reproduced score magnitude.
- M8 remains stable under the recorded diagnostics: invalid action rate max 0.0 and mission critical block rate max 0.0.
- However, under strict KEEP-style reward aggregation, M8 is not competitive with KEEP as a leaderboard/performance baseline.
- Paper wording must not claim M8 beats KEEP, is leaderboard-equivalent SOTA, or has a direct raw-total-return advantage. The valid claim is narrower: M8 provides a safe and diagnosable Graph-HMARL mechanism, while KEEP is the stronger reproduced external performance baseline.

## Recommended paper-table rule

1. Use `mean_step_mean_reward_score` as the primary cross-method score column whenever it is explicitly logged.
2. For this legacy M8 100 x 500 run only, report `mean_agent_return` as an audited fallback and state the fallback conditions.
3. Use sample standard deviation when matching KEEP's upstream `statistics.stdev` output; keep population standard deviation only as an internal project diagnostic if needed.
4. Keep raw `total_return` in a separate diagnostic column or appendix, never as the direct comparison against KEEP.
