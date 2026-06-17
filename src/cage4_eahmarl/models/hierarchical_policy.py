from __future__ import annotations

import torch
from torch import nn

from cage4_eahmarl.models.graph_encoders import (
    GATGraphEncoder,
    RelationAwareGraphEncoder,
    SafetyAwareRelationGraphEncoder,
    SimpleGraphEncoder,
)


INTENTS = ["Monitor", "Investigate", "Recover", "ControlTraffic", "Deceive", "Stabilize"]
PREFERENCE_DIM = 10
DEFAULT_AGENT_IDS = [f"blue_agent_{idx}" for idx in range(5)]


def _normalize_agent_ids(agent_ids: str | list[str] | tuple[str, ...] | None, batch_size: int, default_agent: str) -> list[str]:
    if agent_ids is None:
        return [default_agent] * batch_size
    if isinstance(agent_ids, str):
        return [agent_ids] * batch_size
    values = list(agent_ids)
    if len(values) == batch_size:
        return values
    if len(values) == 1:
        return values * batch_size
    raise ValueError(f"Expected {batch_size} agent ids, got {len(values)}")


def _preference_tensor(
    preference_vector: torch.Tensor | None,
    batch_size: int,
    device: torch.device,
) -> torch.Tensor:
    if preference_vector is None:
        return torch.zeros((batch_size, PREFERENCE_DIM), dtype=torch.float32, device=device)
    pref = preference_vector.float().to(device)
    if pref.dim() == 1:
        pref = pref.unsqueeze(0)
    if pref.shape[-1] < PREFERENCE_DIM:
        padding = torch.zeros((pref.shape[0], PREFERENCE_DIM - pref.shape[-1]), dtype=pref.dtype, device=pref.device)
        pref = torch.cat([pref, padding], dim=-1)
    elif pref.shape[-1] > PREFERENCE_DIM:
        pref = pref[..., :PREFERENCE_DIM]
    if pref.shape[0] == 1 and batch_size > 1:
        pref = pref.expand(batch_size, -1)
    return pref


class ResponsibilityRouter(nn.Module):
    """State-conditioned intent prior for learnable agent responsibility routing.

    The original `learned` router consumes policy features and agent identity.
    `topology` mode additionally supplies the mission/preference vector; in
    Graph-HMARL the policy features already include the graph embedding, so this
    makes the router both topology- and mission-conditioned without changing the
    public policy interface.
    """

    def __init__(
        self,
        feature_dim: int,
        agent_ids: list[str],
        hidden_dim: int | None = None,
        agent_embedding_dim: int = 16,
        context_dim: int = 0,
    ):
        super().__init__()
        self.agent_ids = list(agent_ids)
        self.agent_to_index = {agent: idx for idx, agent in enumerate(self.agent_ids)}
        self.agent_embedding = nn.Embedding(len(self.agent_ids), agent_embedding_dim)
        self.context_dim = int(context_dim)
        router_hidden = int(hidden_dim or feature_dim)
        self.network = nn.Sequential(
            nn.Linear(feature_dim + agent_embedding_dim + self.context_dim, router_hidden),
            nn.ReLU(),
            nn.Linear(router_hidden, len(INTENTS)),
        )

    def forward(
        self,
        features: torch.Tensor,
        agent_ids: str | list[str] | tuple[str, ...] | None = None,
        context: torch.Tensor | None = None,
    ) -> torch.Tensor:
        selected_agents = _normalize_agent_ids(agent_ids, features.shape[0], self.agent_ids[0])
        indices = torch.as_tensor(
            [self.agent_to_index.get(agent, 0) for agent in selected_agents],
            dtype=torch.long,
            device=features.device,
        )
        agent_h = self.agent_embedding(indices)
        parts = [features, agent_h]
        if self.context_dim > 0:
            parts.append(_router_context_tensor(context, features.shape[0], features.device, self.context_dim))
        return self.network(torch.cat(parts, dim=-1))


def _router_context_dim(mode: str) -> int:
    return PREFERENCE_DIM if mode == "topology" else 0


def _router_context_tensor(
    context: torch.Tensor | None,
    batch_size: int,
    device: torch.device,
    context_dim: int,
) -> torch.Tensor:
    if context is None:
        return torch.zeros((batch_size, context_dim), dtype=torch.float32, device=device)
    tensor = context.float().to(device)
    if tensor.dim() == 1:
        tensor = tensor.unsqueeze(0)
    if tensor.shape[-1] < context_dim:
        padding = torch.zeros((tensor.shape[0], context_dim - tensor.shape[-1]), dtype=tensor.dtype, device=tensor.device)
        tensor = torch.cat([tensor, padding], dim=-1)
    elif tensor.shape[-1] > context_dim:
        tensor = tensor[..., :context_dim]
    if tensor.shape[0] == 1 and batch_size > 1:
        tensor = tensor.expand(batch_size, -1)
    return tensor


def _router_mode(value: str) -> str:
    if value not in {"none", "learned", "topology"}:
        raise ValueError(f"Unknown responsibility_router_mode: {value}")
    return value


def _build_graph_encoder(
    graph_encoder: str,
    graph_dim: int,
    graph_heads: int,
    graph_rounds: int,
) -> nn.Module:
    if graph_encoder == "simple":
        return SimpleGraphEncoder(hidden_dim=graph_dim, rounds=graph_rounds)
    if graph_encoder in {"relation", "relation_aware"}:
        return RelationAwareGraphEncoder(hidden_dim=graph_dim, rounds=graph_rounds)
    if graph_encoder in {"relation_safe", "safety_relation"}:
        return SafetyAwareRelationGraphEncoder(hidden_dim=graph_dim, rounds=graph_rounds)
    if graph_encoder == "gat":
        return GATGraphEncoder(hidden_dim=graph_dim, heads=graph_heads, rounds=graph_rounds)
    raise ValueError(f"Unknown graph_encoder: {graph_encoder}")


class HierarchicalActorCritic(nn.Module):
    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        hidden_dim: int = 128,
        head_mode: str = "shared",
        agent_ids: list[str] | None = None,
        responsibility_router_mode: str = "none",
        responsibility_router_alpha: float = 0.0,
        responsibility_router_hidden_dim: int | None = None,
    ):
        super().__init__()
        if head_mode not in {"shared", "personalized"}:
            raise ValueError(f"Unknown head_mode: {head_mode}")
        self.head_mode = head_mode
        self.agent_ids = list(agent_ids or DEFAULT_AGENT_IDS)
        self.responsibility_router_mode = _router_mode(responsibility_router_mode)
        self.responsibility_router_alpha = float(responsibility_router_alpha)
        self.encoder = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.preference_proj = nn.Linear(PREFERENCE_DIM, hidden_dim)
        self.intent_head = nn.Linear(hidden_dim, len(INTENTS))
        self.action_head = nn.Linear(hidden_dim + len(INTENTS), action_dim)
        self.personal_intent_heads = nn.ModuleDict(
            {agent: nn.Linear(hidden_dim, len(INTENTS)) for agent in self.agent_ids}
        )
        self.personal_action_heads = nn.ModuleDict(
            {agent: nn.Linear(hidden_dim + len(INTENTS), action_dim) for agent in self.agent_ids}
        )
        self.responsibility_router = ResponsibilityRouter(
            hidden_dim,
            self.agent_ids,
            hidden_dim=responsibility_router_hidden_dim,
            context_dim=_router_context_dim(self.responsibility_router_mode),
        )
        self.critic = nn.Linear(hidden_dim, 1)

    def forward(
        self,
        obs: torch.Tensor,
        intent_one_hot: torch.Tensor | None = None,
        preference_vector: torch.Tensor | None = None,
        agent_ids: str | list[str] | tuple[str, ...] | None = None,
        return_intent_details: bool = False,
    ):
        h = self.encoder(obs.float())
        pref = _preference_tensor(preference_vector, h.shape[0], h.device)
        h = h + torch.relu(self.preference_proj(pref))
        if intent_one_hot is None:
            intent_one_hot = torch.zeros((*h.shape[:-1], len(INTENTS)), device=h.device)
        action_input = torch.cat([h, intent_one_hot.float()], dim=-1)
        if self.head_mode == "shared":
            base_intent_logits = self.intent_head(h)
            action_logits = self.action_head(action_input)
            selected_agents = _normalize_agent_ids(agent_ids, h.shape[0], self.agent_ids[0])
        else:
            selected_agents = _normalize_agent_ids(agent_ids, h.shape[0], self.agent_ids[0])
            base_intent_logits = torch.stack(
                [self.personal_intent_heads[agent](h[idx]) for idx, agent in enumerate(selected_agents)]
            )
            action_logits = torch.stack(
                [self.personal_action_heads[agent](action_input[idx]) for idx, agent in enumerate(selected_agents)]
            )
        router_logits = torch.zeros_like(base_intent_logits)
        if self.responsibility_router_mode == "learned":
            router_logits = self.responsibility_router(h, selected_agents)
        elif self.responsibility_router_mode == "topology":
            router_logits = self.responsibility_router(h, selected_agents, context=pref)
        intent_logits = base_intent_logits + self.responsibility_router_alpha * router_logits
        values = self.critic(h).squeeze(-1)
        if return_intent_details:
            return intent_logits, action_logits, values, {
                "base_intent_logits": base_intent_logits,
                "router_logits": router_logits,
                "responsibility_router_alpha": self.responsibility_router_alpha,
                "responsibility_router_mode": self.responsibility_router_mode,
            }
        return intent_logits, action_logits, values


class GraphHierarchicalActorCritic(nn.Module):
    def __init__(
        self,
        obs_dim: int,
        action_dim: int,
        hidden_dim: int = 128,
        graph_dim: int = 64,
        head_mode: str = "shared",
        agent_ids: list[str] | None = None,
        graph_encoder: str = "simple",
        critic_graph_encoder: str | None = None,
        graph_heads: int = 4,
        graph_rounds: int = 1,
        responsibility_router_mode: str = "none",
        responsibility_router_alpha: float = 0.0,
        responsibility_router_hidden_dim: int | None = None,
    ):
        super().__init__()
        if head_mode not in {"shared", "personalized"}:
            raise ValueError(f"Unknown head_mode: {head_mode}")
        self.head_mode = head_mode
        self.agent_ids = list(agent_ids or DEFAULT_AGENT_IDS)
        self.responsibility_router_mode = _router_mode(responsibility_router_mode)
        self.responsibility_router_alpha = float(responsibility_router_alpha)
        self.graph_encoder = _build_graph_encoder(graph_encoder, graph_dim, graph_heads, graph_rounds)
        self.graph_encoder_type = graph_encoder
        self.critic_graph_encoder_type = critic_graph_encoder
        self.obs_encoder = nn.Sequential(
            nn.Linear(obs_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.preference_proj = nn.Linear(PREFERENCE_DIM, hidden_dim)
        merged_dim = hidden_dim + graph_dim
        self.intent_head = nn.Linear(merged_dim, len(INTENTS))
        self.action_head = nn.Linear(merged_dim + len(INTENTS), action_dim)
        self.personal_intent_heads = nn.ModuleDict(
            {agent: nn.Linear(merged_dim, len(INTENTS)) for agent in self.agent_ids}
        )
        self.personal_action_heads = nn.ModuleDict(
            {agent: nn.Linear(merged_dim + len(INTENTS), action_dim) for agent in self.agent_ids}
        )
        self.responsibility_router = ResponsibilityRouter(
            merged_dim,
            self.agent_ids,
            hidden_dim=responsibility_router_hidden_dim,
            context_dim=_router_context_dim(self.responsibility_router_mode),
        )
        self.critic = nn.Linear(merged_dim, 1)
        self.critic_aux_head = nn.Linear(merged_dim, 3)
        self.critic_graph_encoder = (
            _build_graph_encoder(critic_graph_encoder, graph_dim, graph_heads, graph_rounds)
            if critic_graph_encoder is not None
            else None
        )

    def forward(
        self,
        obs: torch.Tensor,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
        edge_features: torch.Tensor,
        intent_one_hot: torch.Tensor | None = None,
        preference_vector: torch.Tensor | None = None,
        agent_ids: str | list[str] | tuple[str, ...] | None = None,
        return_intent_details: bool = False,
        return_critic_details: bool = False,
        critic_node_features: torch.Tensor | None = None,
        critic_edge_index: torch.Tensor | None = None,
        critic_edge_features: torch.Tensor | None = None,
    ):
        obs_h = self.obs_encoder(obs.float())
        pref = _preference_tensor(preference_vector, obs_h.shape[0], obs_h.device)
        obs_h = obs_h + torch.relu(self.preference_proj(pref))
        graph_h = self.graph_encoder(node_features, edge_index, edge_features)
        if obs_h.dim() == 2:
            graph_h = graph_h.unsqueeze(0).expand(obs_h.shape[0], -1)
        merged = torch.cat([obs_h, graph_h], dim=-1)
        if intent_one_hot is None:
            intent_one_hot = torch.zeros((*merged.shape[:-1], len(INTENTS)), device=merged.device)
        action_input = torch.cat([merged, intent_one_hot.float()], dim=-1)
        if self.head_mode == "shared":
            base_intent_logits = self.intent_head(merged)
            action_logits = self.action_head(action_input)
            selected_agents = _normalize_agent_ids(agent_ids, merged.shape[0], self.agent_ids[0])
        else:
            selected_agents = _normalize_agent_ids(agent_ids, merged.shape[0], self.agent_ids[0])
            base_intent_logits = torch.stack(
                [self.personal_intent_heads[agent](merged[idx]) for idx, agent in enumerate(selected_agents)]
            )
            action_logits = torch.stack(
                [self.personal_action_heads[agent](action_input[idx]) for idx, agent in enumerate(selected_agents)]
            )
        router_logits = torch.zeros_like(base_intent_logits)
        if self.responsibility_router_mode == "learned":
            router_logits = self.responsibility_router(merged, selected_agents)
        elif self.responsibility_router_mode == "topology":
            router_logits = self.responsibility_router(merged, selected_agents, context=pref)
        intent_logits = base_intent_logits + self.responsibility_router_alpha * router_logits
        critic_features = merged
        if (
            self.critic_graph_encoder is not None
            and critic_node_features is not None
            and critic_edge_index is not None
            and critic_edge_features is not None
        ):
            critic_graph_h = self.critic_graph_encoder(
                critic_node_features,
                critic_edge_index,
                critic_edge_features,
            )
            if obs_h.dim() == 2:
                critic_graph_h = critic_graph_h.unsqueeze(0).expand(obs_h.shape[0], -1)
            critic_features = torch.cat([obs_h.detach(), critic_graph_h], dim=-1)
        values = self.critic(critic_features).squeeze(-1)
        if return_intent_details or return_critic_details:
            details = {
                "base_intent_logits": base_intent_logits,
                "router_logits": router_logits,
                "responsibility_router_alpha": self.responsibility_router_alpha,
                "responsibility_router_mode": self.responsibility_router_mode,
            }
            if return_critic_details:
                details["critic_aux_logits"] = self.critic_aux_head(critic_features)
            return intent_logits, action_logits, values, details
        return intent_logits, action_logits, values
