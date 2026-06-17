from cage4_eahmarl.envs.action_catalog import parse_action_label


def test_parse_sleep_and_invalid_host_action():
    sleep = parse_action_label("blue_agent_0", 0, "Sleep", True)
    invalid = parse_action_label("blue_agent_0", 1, "[Invalid] Analyse office_network_subnet_user_host_0", False)

    assert sleep.action_type == "Sleep"
    assert sleep.is_valid
    assert invalid.action_type == "Analyse"
    assert invalid.target_kind == "host"
    assert invalid.target_entity == "office_network_subnet_user_host_0"
    assert not invalid.is_valid


def test_parse_traffic_action():
    action = parse_action_label(
        "blue_agent_4",
        10,
        "BlockTrafficZone restricted_zone_a_subnet (10.0.0.0/24) <- contractor_network_subnet (10.0.1.0/24)",
        True,
    )

    assert action.action_type == "BlockTrafficZone"
    assert action.target_kind == "traffic_edge"
    assert action.source_zone == "contractor_network_subnet"
    assert action.target_zone == "restricted_zone_a_subnet"
    assert action.target_entity == "contractor_network_subnet->restricted_zone_a_subnet"



def test_action_head_type_classification():
    analyse = parse_action_label("blue_agent_0", 1, "Analyse host_a", True)
    block = parse_action_label("blue_agent_0", 2, "BlockTrafficZone dst (10.0.0.0/24) <- src (10.0.1.0/24)", True)
    monitor = parse_action_label("blue_agent_0", 3, "Monitor", True)
    invalid = parse_action_label("blue_agent_0", 4, "[Invalid] Restore host_a", False)

    assert analyse.head_type == "node"
    assert block.head_type == "edge"
    assert monitor.head_type == "global"
    assert invalid.head_type == "invalid"
    assert analyse.to_dict()["head_type"] == "node"
