import numpy as np

from cage4_eahmarl.envs.observation_schema import BLOCK_SIZE, MESSAGE_BITS, build_observation_schema, split_observation


def test_short_observation_schema_lengths():
    schema = build_observation_schema("blue_agent_0")
    assert schema.obs_length == 1 + BLOCK_SIZE + MESSAGE_BITS
    assert schema.block_count == 1


def test_blue_agent_4_observation_schema_lengths():
    schema = build_observation_schema("blue_agent_4")
    assert schema.obs_length == 1 + 3 * BLOCK_SIZE + MESSAGE_BITS
    assert schema.block_count == 3


def test_split_observation():
    schema = build_observation_schema("blue_agent_0")
    obs = np.zeros(schema.obs_length, dtype=int)
    obs[0] = 2
    parsed = split_observation(obs, schema)
    assert parsed["mission_phase"] == 2
    assert len(parsed["subnet_blocks"]) == 1
    assert len(parsed["messages"]) == MESSAGE_BITS
