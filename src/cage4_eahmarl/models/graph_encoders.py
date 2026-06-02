from __future__ import annotations

import torch
from torch import nn


class SimpleGraphEncoder(nn.Module):
    def __init__(self, node_dim: int = 5, edge_dim: int = 3, hidden_dim: int = 64, rounds: int = 1):
        super().__init__()
        self.node_proj = nn.Linear(node_dim, hidden_dim)
        self.edge_proj = nn.Linear(edge_dim, hidden_dim)
        self.update = nn.Linear(hidden_dim, hidden_dim)
        self.rounds = rounds

    def forward(
        self,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
        edge_features: torch.Tensor,
    ) -> torch.Tensor:
        h = torch.relu(self.node_proj(node_features.float()))
        if edge_index.numel() == 0:
            return h.mean(dim=0)
        src = edge_index[0].long()
        dst = edge_index[1].long()
        edge_h = torch.relu(self.edge_proj(edge_features.float()))
        for _ in range(self.rounds):
            messages = torch.zeros_like(h)
            messages.index_add_(0, dst, h[src] + edge_h)
            h = torch.relu(self.update(h + messages))
        return h.mean(dim=0)


class RelationAwareGraphEncoder(nn.Module):
    """Typed-edge message passing for hetero cyber entity graphs.

    The hetero graph builder stores relation type in `edge_features[:, 0]` as
    one of five normalized codes: self, host-subnet, subnet-traffic,
    agent-subnet, and mission-subnet. This encoder keeps the same dense graph
    tensor interface while giving each relation bucket its own message linear.
    """

    def __init__(
        self,
        node_dim: int = 5,
        edge_dim: int = 3,
        hidden_dim: int = 64,
        rounds: int = 1,
        relation_count: int = 5,
        eps: float = 1e-6,
    ):
        super().__init__()
        if rounds <= 0:
            raise ValueError("rounds must be positive")
        if relation_count <= 0:
            raise ValueError("relation_count must be positive")
        self.node_proj = nn.Linear(node_dim, hidden_dim)
        self.edge_proj = nn.Linear(edge_dim, hidden_dim)
        self.relation_messages = nn.ModuleList(
            [nn.Linear(hidden_dim, hidden_dim, bias=False) for _ in range(relation_count)]
        )
        self.update = nn.Linear(hidden_dim * 2, hidden_dim)
        self.rounds = rounds
        self.relation_count = relation_count
        self.eps = eps

    def forward(
        self,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
        edge_features: torch.Tensor,
    ) -> torch.Tensor:
        h = torch.relu(self.node_proj(node_features.float()))
        if edge_index.numel() == 0:
            return h.mean(dim=0)
        src = edge_index[0].long()
        dst = edge_index[1].long()
        edge_h = torch.relu(self.edge_proj(edge_features.float()))
        relation_idx = self._relation_indices(edge_features)
        degree = torch.zeros((h.shape[0], 1), dtype=h.dtype, device=h.device)
        degree.index_add_(0, dst, torch.ones((dst.shape[0], 1), dtype=h.dtype, device=h.device))
        degree = degree.clamp_min(self.eps)

        for _ in range(self.rounds):
            edge_messages = torch.zeros((src.shape[0], h.shape[1]), dtype=h.dtype, device=h.device)
            for relation, message_layer in enumerate(self.relation_messages):
                mask = relation_idx == relation
                if bool(mask.any()):
                    edge_messages[mask] = message_layer(h[src[mask]])
            edge_messages = edge_messages + edge_h
            messages = torch.zeros_like(h)
            messages.index_add_(0, dst, edge_messages)
            messages = messages / degree
            h = torch.relu(h + self.update(torch.cat([h, messages], dim=-1)))
        return h.mean(dim=0)

    def _relation_indices(self, edge_features: torch.Tensor) -> torch.Tensor:
        if edge_features.numel() == 0:
            return torch.zeros((0,), dtype=torch.long, device=edge_features.device)
        codes = edge_features.float()[:, 0]
        indices = torch.round(codes * float(self.relation_count - 1)).long()
        return indices.clamp(0, self.relation_count - 1)


class SafetyAwareRelationGraphEncoder(RelationAwareGraphEncoder):
    """Relation encoder with conservative damping for risky traffic edges.

    M9 relation-aware runs showed useful typed-edge signal, but also a tendency
    to over-select traffic-control actions. This variant keeps typed relation
    messages while reducing messages from mission-critical subnet traffic edges.
    """

    def __init__(
        self,
        node_dim: int = 5,
        edge_dim: int = 3,
        hidden_dim: int = 64,
        rounds: int = 1,
        relation_count: int = 5,
        traffic_relation_index: int = 2,
        traffic_risk_damping: float = 0.5,
        min_gate: float = 0.25,
        eps: float = 1e-6,
    ):
        super().__init__(
            node_dim=node_dim,
            edge_dim=edge_dim,
            hidden_dim=hidden_dim,
            rounds=rounds,
            relation_count=relation_count,
            eps=eps,
        )
        if not 0.0 <= traffic_risk_damping <= 1.0:
            raise ValueError("traffic_risk_damping must be in [0, 1]")
        if not 0.0 < min_gate <= 1.0:
            raise ValueError("min_gate must be in (0, 1]")
        self.traffic_relation_index = int(traffic_relation_index)
        self.traffic_risk_damping = float(traffic_risk_damping)
        self.min_gate = float(min_gate)

    def forward(
        self,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
        edge_features: torch.Tensor,
    ) -> torch.Tensor:
        h = torch.relu(self.node_proj(node_features.float()))
        if edge_index.numel() == 0:
            return h.mean(dim=0)
        src = edge_index[0].long()
        dst = edge_index[1].long()
        edge_h = torch.relu(self.edge_proj(edge_features.float()))
        relation_idx = self._relation_indices(edge_features)
        degree = torch.zeros((h.shape[0], 1), dtype=h.dtype, device=h.device)
        degree.index_add_(0, dst, torch.ones((dst.shape[0], 1), dtype=h.dtype, device=h.device))
        degree = degree.clamp_min(self.eps)

        for _ in range(self.rounds):
            edge_messages = torch.zeros((src.shape[0], h.shape[1]), dtype=h.dtype, device=h.device)
            for relation, message_layer in enumerate(self.relation_messages):
                mask = relation_idx == relation
                if bool(mask.any()):
                    edge_messages[mask] = message_layer(h[src[mask]])
            edge_messages = edge_messages + edge_h
            edge_messages = edge_messages * self._edge_safety_gate(edge_features, relation_idx).unsqueeze(-1)
            messages = torch.zeros_like(h)
            messages.index_add_(0, dst, edge_messages)
            messages = messages / degree
            h = torch.relu(h + self.update(torch.cat([h, messages], dim=-1)))
        return h.mean(dim=0)

    def _edge_safety_gate(self, edge_features: torch.Tensor, relation_idx: torch.Tensor | None = None) -> torch.Tensor:
        if edge_features.numel() == 0:
            return torch.ones((0,), dtype=edge_features.dtype, device=edge_features.device)
        if relation_idx is None:
            relation_idx = self._relation_indices(edge_features)
        gate = torch.ones((edge_features.shape[0],), dtype=edge_features.float().dtype, device=edge_features.device)
        traffic_mask = relation_idx == self.traffic_relation_index
        if bool(traffic_mask.any()):
            criticality = edge_features.float()[:, 2].clamp(0.0, 1.0)
            traffic_gate = 1.0 - self.traffic_risk_damping * criticality
            gate = torch.where(traffic_mask, traffic_gate.clamp_min(self.min_gate), gate)
        return gate


class GATGraphEncoder(nn.Module):
    """A lightweight GAT-style message passing encoder without external deps.

    Notes:
    - This is intentionally minimal and uses `scatter_reduce_`/`index_add_` to avoid
      requiring torch-scatter/pyg.
    - It is intended for subnet-level graphs (small node counts); it is not tuned
      for large graphs.
    """

    def __init__(
        self,
        node_dim: int = 5,
        edge_dim: int = 3,
        hidden_dim: int = 64,
        heads: int = 4,
        rounds: int = 1,
        attn_negative_slope: float = 0.2,
        eps: float = 1e-9,
    ) -> None:
        super().__init__()
        if heads <= 0:
            raise ValueError("heads must be positive")
        if hidden_dim % heads != 0:
            raise ValueError(f"hidden_dim ({hidden_dim}) must be divisible by heads ({heads})")
        if rounds <= 0:
            raise ValueError("rounds must be positive")
        self.node_proj = nn.Linear(node_dim, hidden_dim, bias=False)
        self.edge_proj = nn.Linear(edge_dim, hidden_dim, bias=False)
        self.heads = heads
        self.head_dim = hidden_dim // heads
        self.rounds = rounds
        self.leaky_relu = nn.LeakyReLU(attn_negative_slope)
        self.eps = eps

        # Per-head attention vectors.
        self.attn_src = nn.Parameter(torch.empty(heads, self.head_dim))
        self.attn_dst = nn.Parameter(torch.empty(heads, self.head_dim))
        self.attn_edge = nn.Parameter(torch.empty(heads, self.head_dim))
        self.bias = nn.Parameter(torch.zeros(hidden_dim))

        nn.init.xavier_uniform_(self.node_proj.weight)
        nn.init.xavier_uniform_(self.edge_proj.weight)
        nn.init.xavier_uniform_(self.attn_src)
        nn.init.xavier_uniform_(self.attn_dst)
        nn.init.xavier_uniform_(self.attn_edge)

    def forward(
        self,
        node_features: torch.Tensor,
        edge_index: torch.Tensor,
        edge_features: torch.Tensor,
    ) -> torch.Tensor:
        h = self.node_proj(node_features.float())
        if edge_index.numel() == 0:
            return torch.relu(h + self.bias).mean(dim=0)

        num_nodes = int(h.shape[0])
        num_edges = int(edge_index.shape[1])
        src = edge_index[0].long()
        dst = edge_index[1].long()

        h_nodes = torch.relu(h).view(num_nodes, self.heads, self.head_dim)
        h_edges = torch.relu(self.edge_proj(edge_features.float())).view(num_edges, self.heads, self.head_dim)

        # Pre-build scatter index for per-destination reductions.
        dst_index = dst.view(num_edges, 1).expand(num_edges, self.heads)

        for _ in range(self.rounds):
            h_src = h_nodes[src]  # [E, H, D]
            h_dst = h_nodes[dst]  # [E, H, D]

            attn_scores = (
                (h_src * self.attn_src).sum(dim=-1)
                + (h_dst * self.attn_dst).sum(dim=-1)
                + (h_edges * self.attn_edge).sum(dim=-1)
            )  # [E, H]
            attn_scores = self.leaky_relu(attn_scores)

            # Edge softmax per destination node (per head).
            max_per_dst = torch.full(
                (num_nodes, self.heads),
                float("-inf"),
                device=attn_scores.device,
                dtype=attn_scores.dtype,
            )
            max_per_dst.scatter_reduce_(0, dst_index, attn_scores, reduce="amax", include_self=True)
            stabilized = attn_scores - max_per_dst[dst]
            exp_scores = torch.exp(stabilized)
            denom = torch.zeros(
                (num_nodes, self.heads),
                device=attn_scores.device,
                dtype=attn_scores.dtype,
            )
            denom.scatter_reduce_(0, dst_index, exp_scores, reduce="sum", include_self=True)
            alpha = exp_scores / (denom[dst] + self.eps)  # [E, H]

            values = h_src + h_edges  # [E, H, D]
            messages = (alpha.unsqueeze(-1) * values).reshape(num_edges, self.heads * self.head_dim)
            out = torch.zeros(
                (num_nodes, self.heads * self.head_dim),
                device=messages.device,
                dtype=messages.dtype,
            )
            out.index_add_(0, dst, messages)
            out = out.view(num_nodes, self.heads, self.head_dim)

            # Residual update.
            h_nodes = torch.relu(h_nodes + out)

        pooled = h_nodes.reshape(num_nodes, self.heads * self.head_dim) + self.bias
        return pooled.mean(dim=0)
