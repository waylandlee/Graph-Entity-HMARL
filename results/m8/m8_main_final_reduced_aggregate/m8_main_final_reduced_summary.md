# M7 论文预实验聚合摘要

> 该文件汇总 M7 预实验结果，不作为最终论文结论。

## 运行结果

| Run ID | 类型 | 方法 | Train Seed | Eval Group | 场景 | Return | Invalid Rate | Intervention | Critical Block | TopK Replace | TopK Fallback | Pref Loss | Intent Entropy | Restore Rate |
| --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `m8_main_final_reduced_baseline_random_seed701` | baseline | random | 701 | all | baseline | -1332.5000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.1792 |
| `m8_main_final_reduced_baseline_random_seed702` | baseline | random | 702 | all | baseline | -1541.8750 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.1657 |
| `m8_main_final_reduced_baseline_rule_seed701` | baseline | rule | 701 | all | baseline | -236.2500 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0932 |
| `m8_main_final_reduced_baseline_rule_seed702` | baseline | rule | 702 | all | baseline | -288.1250 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0975 |
| `m8_main_final_reduced_baseline_sleep_seed701` | baseline | sleep | 701 | all | baseline | -143.1250 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0000 |
| `m8_main_final_reduced_baseline_sleep_seed702` | baseline | sleep | 702 | all | baseline | -231.2500 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_default_eval_train_seed701_eval_seed1701` | evaluation | graph_hmarl | 701 | 1701 | default_eval | -176.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3326 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_default_eval_train_seed701_eval_seed1702` | evaluation | graph_hmarl | 701 | 1702 | default_eval | -179.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3326 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_default_eval_train_seed702_eval_seed1701` | evaluation | graph_hmarl | 702 | 1701 | default_eval | -198.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7361 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_default_eval_train_seed702_eval_seed1702` | evaluation | graph_hmarl | 702 | 1702 | default_eval | -230.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7351 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_mission_preference_shift_train_seed701_eval_seed1701` | evaluation | graph_hmarl | 701 | 1701 | mission_preference_shift | -176.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3599 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_mission_preference_shift_train_seed701_eval_seed1702` | evaluation | graph_hmarl | 701 | 1702 | mission_preference_shift | -179.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3598 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_mission_preference_shift_train_seed702_eval_seed1701` | evaluation | graph_hmarl | 702 | 1701 | mission_preference_shift | -188.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7400 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_mission_preference_shift_train_seed702_eval_seed1702` | evaluation | graph_hmarl | 702 | 1702 | mission_preference_shift | -210.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7395 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed701_eval_seed1801` | evaluation | graph_hmarl | 701 | 1701 | unseen_seed_eval | -128.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3335 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed701_eval_seed1802` | evaluation | graph_hmarl | 701 | 1702 | unseen_seed_eval | -76.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.3340 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1801` | evaluation | graph_hmarl | 702 | 1701 | unseen_seed_eval | -266.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7330 | 0.0000 |
| `m8_main_final_reduced_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1802` | evaluation | graph_hmarl | 702 | 1702 | unseen_seed_eval | -379.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 1.7335 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_default_eval_train_seed701_eval_seed1701` | evaluation | hmarl | 701 | 1701 | default_eval | -209.0000 | 0.0000 | 0.0244 | 0.0244 | 0.0000 | 0.0000 |  | 1.1468 | 0.0047 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_default_eval_train_seed701_eval_seed1702` | evaluation | hmarl | 701 | 1702 | default_eval | -252.0000 | 0.0000 | 0.0244 | 0.0244 | 0.0000 | 0.0000 |  | 1.1468 | 0.0068 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_default_eval_train_seed702_eval_seed1701` | evaluation | hmarl | 702 | 1701 | default_eval | -202.0000 | 0.0000 | 0.0902 | 0.0902 | 0.0000 | 0.0000 |  | 1.0549 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_default_eval_train_seed702_eval_seed1702` | evaluation | hmarl | 702 | 1702 | default_eval | -242.0000 | 0.0000 | 0.0861 | 0.0861 | 0.0000 | 0.0000 |  | 1.0549 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_mission_preference_shift_train_seed701_eval_seed1701` | evaluation | hmarl | 701 | 1701 | mission_preference_shift | -209.0000 | 0.0000 | 0.0244 | 0.0244 | 0.0000 | 0.0000 |  | 1.1468 | 0.0047 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_mission_preference_shift_train_seed701_eval_seed1702` | evaluation | hmarl | 701 | 1702 | mission_preference_shift | -207.0000 | 0.0000 | 0.0244 | 0.0244 | 0.0000 | 0.0000 |  | 1.1468 | 0.0041 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_mission_preference_shift_train_seed702_eval_seed1701` | evaluation | hmarl | 702 | 1701 | mission_preference_shift | -202.0000 | 0.0000 | 0.0902 | 0.0902 | 0.0000 | 0.0000 |  | 1.0588 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_mission_preference_shift_train_seed702_eval_seed1702` | evaluation | hmarl | 702 | 1702 | mission_preference_shift | -242.0000 | 0.0000 | 0.0861 | 0.0861 | 0.0000 | 0.0000 |  | 1.0588 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed701_eval_seed1801` | evaluation | hmarl | 701 | 1701 | unseen_seed_eval | -297.0000 | 0.0000 | 0.0237 | 0.0237 | 0.0000 | 0.0000 |  | 1.1449 | 0.0054 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed701_eval_seed1802` | evaluation | hmarl | 701 | 1702 | unseen_seed_eval | -409.0000 | 0.0000 | 0.0237 | 0.0237 | 0.0000 | 0.0000 |  | 1.1449 | 0.0061 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1801` | evaluation | hmarl | 702 | 1701 | unseen_seed_eval | -289.0000 | 0.0000 | 0.0888 | 0.0888 | 0.0000 | 0.0000 |  | 1.0588 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_entity_lite_hmarl_personalized_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1802` | evaluation | hmarl | 702 | 1702 | unseen_seed_eval | -387.0000 | 0.0000 | 0.0902 | 0.0902 | 0.0000 | 0.0000 |  | 1.0588 | 0.0000 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_default_eval_train_seed701_eval_seed1701` | evaluation | hmarl | 701 | 1701 | default_eval | -428.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6930 | 0.2190 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_default_eval_train_seed701_eval_seed1702` | evaluation | hmarl | 701 | 1702 | default_eval | -464.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6930 | 0.2461 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_default_eval_train_seed702_eval_seed1701` | evaluation | hmarl | 702 | 1701 | default_eval | -872.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6394 | 0.2773 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_default_eval_train_seed702_eval_seed1702` | evaluation | hmarl | 702 | 1702 | default_eval | -819.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6423 | 0.2427 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_mission_preference_shift_train_seed701_eval_seed1701` | evaluation | hmarl | 701 | 1701 | mission_preference_shift | -428.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6930 | 0.2190 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_mission_preference_shift_train_seed701_eval_seed1702` | evaluation | hmarl | 701 | 1702 | mission_preference_shift | -464.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6930 | 0.2461 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_mission_preference_shift_train_seed702_eval_seed1701` | evaluation | hmarl | 702 | 1701 | mission_preference_shift | -872.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6394 | 0.2773 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_mission_preference_shift_train_seed702_eval_seed1702` | evaluation | hmarl | 702 | 1702 | mission_preference_shift | -819.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6423 | 0.2427 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_unseen_seed_eval_train_seed701_eval_seed1801` | evaluation | hmarl | 701 | 1701 | unseen_seed_eval | -501.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6929 | 0.2068 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_unseen_seed_eval_train_seed701_eval_seed1802` | evaluation | hmarl | 701 | 1702 | unseen_seed_eval | -552.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6929 | 0.2366 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_unseen_seed_eval_train_seed702_eval_seed1801` | evaluation | hmarl | 702 | 1701 | unseen_seed_eval | -978.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6483 | 0.2759 |
| `m8_main_final_reduced_eval_hmarl_flat_hmarl_shared_no_preference_unseen_seed_eval_train_seed702_eval_seed1802` | evaluation | hmarl | 702 | 1702 | unseen_seed_eval | -1060.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.6465 | 0.2325 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_default_eval_train_seed701_eval_seed1701` | evaluation | mappo | 701 | 1701 | default_eval | -239.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0522 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_default_eval_train_seed701_eval_seed1702` | evaluation | mappo | 701 | 1702 | default_eval | -202.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0258 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_default_eval_train_seed702_eval_seed1701` | evaluation | mappo | 702 | 1701 | default_eval | -1102.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2515 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_default_eval_train_seed702_eval_seed1702` | evaluation | mappo | 702 | 1702 | default_eval | -1106.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2393 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_mission_preference_shift_train_seed701_eval_seed1701` | evaluation | mappo | 701 | 1701 | mission_preference_shift | -239.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0522 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_mission_preference_shift_train_seed701_eval_seed1702` | evaluation | mappo | 701 | 1702 | mission_preference_shift | -202.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0258 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_mission_preference_shift_train_seed702_eval_seed1701` | evaluation | mappo | 702 | 1701 | mission_preference_shift | -1102.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2515 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_mission_preference_shift_train_seed702_eval_seed1702` | evaluation | mappo | 702 | 1702 | mission_preference_shift | -1106.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2393 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_unseen_seed_eval_train_seed701_eval_seed1801` | evaluation | mappo | 701 | 1701 | unseen_seed_eval | -270.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0495 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_unseen_seed_eval_train_seed701_eval_seed1802` | evaluation | mappo | 701 | 1702 | unseen_seed_eval | -325.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.0515 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_unseen_seed_eval_train_seed702_eval_seed1801` | evaluation | mappo | 702 | 1701 | unseen_seed_eval | -839.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2027 |
| `m8_main_final_reduced_eval_mappo_flat_mappo_no_preference_unseen_seed_eval_train_seed702_eval_seed1802` | evaluation | mappo | 702 | 1702 | unseen_seed_eval | -996.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 | 0.0000 |  | 0.0000 | 0.2298 |

## 泛化 Gap

| 方法 | Train Seed | Eval Group | 消融 | 场景 | Default Return | Scenario Return | Gap | Relative Gap |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |
| graph_hmarl | 701 | 1701 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | mission_preference_shift | -176.0000 | -176.0000 | 0.0000 | 0.0000 |
| graph_hmarl | 701 | 1701 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | unseen_seed_eval | -176.0000 | -128.0000 | -48.0000 | -0.2727 |
| graph_hmarl | 701 | 1702 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | mission_preference_shift | -179.0000 | -179.0000 | 0.0000 | 0.0000 |
| graph_hmarl | 701 | 1702 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | unseen_seed_eval | -179.0000 | -76.0000 | -103.0000 | -0.5754 |
| graph_hmarl | 702 | 1701 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | mission_preference_shift | -198.0000 | -188.0000 | -10.0000 | -0.0505 |
| graph_hmarl | 702 | 1701 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | unseen_seed_eval | -198.0000 | -266.0000 | 68.0000 | 0.3434 |
| graph_hmarl | 702 | 1702 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | mission_preference_shift | -230.0000 | -210.0000 | -20.0000 | -0.0870 |
| graph_hmarl | 702 | 1702 | graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007 | unseen_seed_eval | -230.0000 | -379.0000 | 149.0000 | 0.6478 |
| hmarl | 701 | 1701 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | mission_preference_shift | -209.0000 | -209.0000 | 0.0000 | 0.0000 |
| hmarl | 701 | 1701 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | unseen_seed_eval | -209.0000 | -297.0000 | 88.0000 | 0.4211 |
| hmarl | 701 | 1702 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | mission_preference_shift | -252.0000 | -207.0000 | -45.0000 | -0.1786 |
| hmarl | 701 | 1702 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | unseen_seed_eval | -252.0000 | -409.0000 | 157.0000 | 0.6230 |
| hmarl | 702 | 1701 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | mission_preference_shift | -202.0000 | -202.0000 | 0.0000 | 0.0000 |
| hmarl | 702 | 1701 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | unseen_seed_eval | -202.0000 | -289.0000 | 87.0000 | 0.4307 |
| hmarl | 702 | 1702 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | mission_preference_shift | -242.0000 | -242.0000 | 0.0000 | 0.0000 |
| hmarl | 702 | 1702 | entity_lite_hmarl_personalized_history_pref_loss_tiebreak007 | unseen_seed_eval | -242.0000 | -387.0000 | 145.0000 | 0.5992 |
| hmarl | 701 | 1701 | flat_hmarl_shared_no_preference | mission_preference_shift | -428.0000 | -428.0000 | 0.0000 | 0.0000 |
| hmarl | 701 | 1701 | flat_hmarl_shared_no_preference | unseen_seed_eval | -428.0000 | -501.0000 | 73.0000 | 0.1706 |
| hmarl | 701 | 1702 | flat_hmarl_shared_no_preference | mission_preference_shift | -464.0000 | -464.0000 | 0.0000 | 0.0000 |
| hmarl | 701 | 1702 | flat_hmarl_shared_no_preference | unseen_seed_eval | -464.0000 | -552.0000 | 88.0000 | 0.1897 |
| hmarl | 702 | 1701 | flat_hmarl_shared_no_preference | mission_preference_shift | -872.0000 | -872.0000 | 0.0000 | 0.0000 |
| hmarl | 702 | 1701 | flat_hmarl_shared_no_preference | unseen_seed_eval | -872.0000 | -978.0000 | 106.0000 | 0.1216 |
| hmarl | 702 | 1702 | flat_hmarl_shared_no_preference | mission_preference_shift | -819.0000 | -819.0000 | 0.0000 | 0.0000 |
| hmarl | 702 | 1702 | flat_hmarl_shared_no_preference | unseen_seed_eval | -819.0000 | -1060.0000 | 241.0000 | 0.2943 |
| mappo | 701 | 1701 | flat_mappo_no_preference | mission_preference_shift | -239.0000 | -239.0000 | 0.0000 | 0.0000 |
| mappo | 701 | 1701 | flat_mappo_no_preference | unseen_seed_eval | -239.0000 | -270.0000 | 31.0000 | 0.1297 |
| mappo | 701 | 1702 | flat_mappo_no_preference | mission_preference_shift | -202.0000 | -202.0000 | 0.0000 | 0.0000 |
| mappo | 701 | 1702 | flat_mappo_no_preference | unseen_seed_eval | -202.0000 | -325.0000 | 123.0000 | 0.6089 |
| mappo | 702 | 1701 | flat_mappo_no_preference | mission_preference_shift | -1102.0000 | -1102.0000 | 0.0000 | 0.0000 |
| mappo | 702 | 1701 | flat_mappo_no_preference | unseen_seed_eval | -1102.0000 | -839.0000 | -263.0000 | -0.2387 |
| mappo | 702 | 1702 | flat_mappo_no_preference | mission_preference_shift | -1106.0000 | -1106.0000 | 0.0000 | 0.0000 |
| mappo | 702 | 1702 | flat_mappo_no_preference | unseen_seed_eval | -1106.0000 | -996.0000 | -110.0000 | -0.0995 |
