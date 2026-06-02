from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation


def test_entity_observation_is_serializable_and_actor_scoped():
    env = make_cage4_env(Cage4EnvConfig(steps=2, pad_spaces=False))
    obs, _ = env.reset(seed=321)
    agent = blue_agents(env)[0]
    entity_obs = build_entity_observation(env, agent, obs[agent])
    as_dict = entity_obs.to_dict()

    assert as_dict["agent"]["agent_id"] == agent
    assert as_dict["agent"]["responsible_subnets"]
    assert as_dict["subnets"]
    assert "compromised" not in str(as_dict).lower()
