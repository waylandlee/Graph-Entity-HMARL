# M8 Official-Style Eval and KEEP Reproduction Protocol

## Scope

This protocol aligns the current M8 Graph-HMARL dynamic personalized mainline with a CAGE Challenge-style long-horizon evaluation and an isolated local reproduction of the KEEP CAGE Challenge 4 submission.

## M8 Mainline Configuration

- checkpoint: `runs/m8_paper_table_confirm_train_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_seed702/checkpoint.pt`
- conda environment: `cc4`
- `PYTHONPATH`: `src`
- eval scenario: `default_eval`
- preference mode: `history_soft`
- head mode: `personalized`
- mediator mode: `rule`
- graph mode: `dynamic`
- intent selection: `responsibility`
- intent tie-break margin: `0.07`
- action-selection top-k: `3`

## Gate Sequence

| Stage | Run | Status | Decision |
| --- | --- | --- | --- |
| M8 smoke | `1 episode x 500 requested steps` | completed | passed; invalid/critical 0 |
| M8 pilot | `5 episodes x 500 requested steps` | completed | passed; invalid/critical 0 |
| M8 official-style | `100 episodes x 500 requested steps` | completed | M8 mainline result frozen |
| KEEP clone | isolated external baseline | completed | cloned to `/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission` |
| KEEP import smoke | CybORG + submission + weights | completed | passed with `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission` |
| KEEP runtime smoke | `2 episodes x 500 steps` | completed | passed; `--max-eps 1` avoided because upstream script calls `stdev()` |
| KEEP pilot | `5 episodes x 500 steps` | completed | passed; proceed to official-style reproduction |
| KEEP official-style | `100 episodes x 500 steps` | completed | local reproduced baseline available for comparison |

## M8 Official-Style Result

Run directory: `runs/m8_official_style_100x500_dynamic_seed702_eval5001`

| Metric | Value |
| --- | ---: |
| episodes | 100 |
| requested episode steps | 500 |
| recorded steps per episode | 499 |
| eval seed range | 5001-5100 |
| mean total return | -33531.05 |
| mean agent return | -6706.21 |
| return std | 7287.085 |
| mean-agent return std | 1457.417 |
| median return | -33210.0 |
| min return | -53990.0 |
| max return | -19615.0 |
| max invalid action rate | 0.0 |
| max mission critical block rate | 0.0 |
| mean traffic-control action rate | 0.2 |
| mean intent entropy | 1.737614 |
| mean intent probability entropy | 1.778050 |
| mean intent tiebreak rate | 0.134273 |

## KEEP Local Reproduction Result

Repository: `/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission`

| Stage | Command summary | Result |
| --- | --- | --- |
| import smoke | `conda run -n cc4 python -c <import CybORG/submission>` | passed; CybORG `/home/waylandlee/cc4/CybORG/__init__.py`, version 4.0; 5 KEEP agents loaded |
| runtime smoke | `python evaluation.py --max-eps 2 --seed 5001 --distribute 1` | mean -271.5; std 84.1457; elapsed 0:00:33.510440 |
| pilot | `python evaluation.py --max-eps 5 --seed 5001 --distribute 1` | mean -174.6; std 58.7988; elapsed 0:01:20.170554 |
| official-style | `python evaluation.py --max-eps 100 --seed 5001 --distribute 1` | mean -195.1; std 65.2865; elapsed 0:25:47.827159 |

## Comparison Interpretation

| Method | Protocol | Metric definition | Mean | Std | Safety/diagnostics |
| --- | --- | --- | ---: | ---: | --- |
| M8 dynamic Graph-HMARL | local evaluator, 100 episodes, 500 requested steps | `total_return` sums all 5 blue-agent returns; `mean_agent_return` is total divided by 5 | total -33531.05; mean-agent -6706.21 | total 7287.085; mean-agent 1457.417 | invalid max 0; mission critical block max 0; intent diagnostics available |
| KEEP | upstream KEEP evaluator, 100 episodes, 500 steps | per-step `mean(rew.values())`, summed over the episode | -195.1 | 65.2865 | upstream script does not expose invalid/critical diagnostics |

The KEEP reproduction is valid as an external strong-baseline sanity check, but the raw M8 `total_return` and KEEP score are not the same aggregation scale. For a paper table, include a metric-definition column or report M8 `mean_agent_return` alongside M8 `total_return`. Do not claim a direct leaderboard-equivalent ranking unless the evaluator and reward aggregation are fully aligned.

## KEEP Comparison Rule

KEEP may be added to the main table as a reproduced external baseline under the local 100 x 500 protocol. The table must explicitly state that KEEP uses the upstream evaluation score while M8 uses the project evaluator with richer safety and intent diagnostics. If reviewers require strict leaderboard comparability, add a follow-up normalization/evaluator-alignment experiment rather than mixing raw scores without explanation.

## Strict Alignment Supplement（2026-06-01）

后续严格 leaderboard-style 比较不再只停留在“需要额外 alignment”的待办状态；本轮已完成 `m8_keep_strict_alignment_20260601` 审计。

- KEEP 严格得分：每步 `mean(rew.values())`，episode score 为 step mean 求和，std 为 sample std。
- M8 严格对齐列：优先使用显式 `step_mean_reward_score=sum_t mean_i reward_{i,t}`。旧 M8 official-style run 没有该字段，因此本轮审计只允许使用 `mean_agent_return` fallback。
- Fallback 审计通过条件：100 个 episode 均为固定 5 个 blue agents；per-agent return 在每个 episode 内相等；`sum(per_agent_return)==total_return`；`mean(per_agent_return)==mean_agent_return`。
- 对齐结果：M8 dynamic Graph-HMARL `-6706.21 ± 1464.759182`；KEEP reproduced `-195.1 ± 65.2865`。奖励越高/越不负越好，因此 M8 在严格 reward performance 上不具备与 KEEP 竞争的证据。

写作规则：KEEP 可作为 reproduced external performance baseline；M8 可作为 safe/diagnosable Graph-HMARL 机制主线或负结果/消融资产，但不得写成优于 KEEP 或 leaderboard-equivalent SOTA。详细见 `docs/04_experiments/m8_keep_strict_alignment.md`。

