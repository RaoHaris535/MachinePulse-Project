"""Shared, dependency-light model architecture used by training and serving."""

from __future__ import annotations

import torch
from torch import nn


class LSTMAutoencoder(nn.Module):
    """Encode a multivariate sequence into a latent vector and reconstruct it."""

    def __init__(
        self,
        input_size: int,
        hidden_size: int,
        latent_size: int,
        num_layers: int = 1,
        dropout: float = 0.0,
    ) -> None:
        super().__init__()
        recurrent_dropout = dropout if num_layers > 1 else 0.0
        self.encoder = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=recurrent_dropout,
        )
        self.to_latent = nn.Linear(hidden_size, latent_size)
        self.from_latent = nn.Linear(latent_size, hidden_size)
        self.decoder = nn.LSTM(
            input_size=hidden_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            dropout=recurrent_dropout,
        )
        self.output_layer = nn.Linear(hidden_size, input_size)

    def forward(self, inputs: torch.Tensor) -> torch.Tensor:
        """Reconstruct a batch shaped as batch x time x features."""
        _, (hidden, _) = self.encoder(inputs)
        latent = self.to_latent(hidden[-1])
        decoder_seed = self.from_latent(latent)
        repeated = decoder_seed.unsqueeze(1).expand(-1, inputs.shape[1], -1)
        decoded, _ = self.decoder(repeated)
        return self.output_layer(decoded)
