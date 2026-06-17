from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, make_cage4_env, sleep_action_indices


def test_cage4_factory_reset_and_step():
    env = make_cage4_env(Cage4EnvConfig(steps=2, pad_spaces=False))
    obs, info = env.reset(seed=123)
    agents = blue_agents(env)
    assert len(agents) == 5
    assert set(obs) == set(agents)
    actions = sleep_action_indices(env, agents)
    obs, rewards, terminated, truncated, info = env.step(actions)
    assert set(rewards) == set(agents)
