from scripts.run_m8_s4_eval_matrix import build_commands


def test_build_commands_passes_variant_specific_rhythm_hybrid_args():
    commands = build_commands(
        {
            "checkpoint": "dummy.pt",
            "tag": "tag",
            "episodes": 1,
            "episode_steps": 5,
            "eval_seed_groups": [1],
            "eval_scenarios": ["default_eval"],
            "variants": [
                {
                    "name": "rhythm_maint25",
                    "scenario4_hybrid_proposal": "rhythm",
                    "scenario4_hybrid_rhythm_maintenance_restore_interval": 25,
                    "scenario4_hybrid_rhythm_restore_cooldown_steps": 7,
                    "scenario4_hybrid_rhythm_analyse_before_remove": True,
                }
            ],
        },
        overwrite=True,
    )
    assert len(commands) == 1
    cmd = commands[0]
    assert "--scenario4-hybrid-rhythm-maintenance-restore-interval" in cmd
    assert cmd[cmd.index("--scenario4-hybrid-rhythm-maintenance-restore-interval") + 1] == "25"
    assert cmd[cmd.index("--scenario4-hybrid-rhythm-restore-cooldown-steps") + 1] == "7"
    assert "--scenario4-hybrid-rhythm-analyse-before-remove" in cmd
    assert "--overwrite" in cmd
