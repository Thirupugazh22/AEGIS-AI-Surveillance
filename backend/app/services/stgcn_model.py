"""
ST-GCN (Spatial-Temporal Graph Convolutional Network) Architecture
==================================================================
Exact PyTorch model implementation matching the checkpoint layer topology:
  models_storage/behavior_detection/cctv_stgcn_best.pth

Checkpoint specifications:
- 17 COCO Skeleton Joints (A: 17x17 adjacency graph)
- 3 Input channels (x, y, confidence)
- BatchNorm1d(102) data normalization (3 channels * 17 joints * 2 persons)
- 6 ST-GCN Blocks (3->64, 64->64, 64->128, 128->128, 128->256, 256->256)
- Classifier: Linear(256->128) -> ReLU -> Dropout(0.5) -> Linear(128->2)
- Behavior Classes:
    0: Normal / Walking
    1: Aggressive Behaviour
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from typing import Dict, Any, Optional, Tuple


class ConvTemporalGraphical(nn.Module):
    """Spatial Graph Convolution block using adjacency matrix A."""

    def __init__(self, in_channels: int, out_channels: int, A_shape: Tuple[int, int] = (17, 17)):
        super().__init__()
        self.A = nn.Parameter(torch.zeros(A_shape))
        self.conv = nn.Conv2d(in_channels, out_channels, kernel_size=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Input shape: (N, C, T, V*M)
        N, C, T, VM = x.size()
        V = self.A.size(0)
        M = VM // V
        x_conv = self.conv(x)
        x_conv_res = x_conv.view(N, -1, T, V, M)
        # Spatial graph matrix multiplication over V
        out = torch.einsum("nctvm,vw->nctwm", x_conv_res, self.A)
        return out.reshape(N, -1, T, VM)


class STGCNBlock(nn.Module):
    """Spatial-Temporal Graph Convolutional Block."""

    def __init__(self, in_channels: int, out_channels: int, stride: int = 1, has_residual: bool = True):
        super().__init__()
        self.gcn = ConvTemporalGraphical(in_channels, out_channels)
        self.tcn = nn.Sequential(
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=(9, 1), padding=(4, 0), stride=(stride, 1)),
            nn.BatchNorm2d(out_channels),
        )
        if has_residual:
            self.residual = nn.Sequential(
                nn.Conv2d(in_channels, out_channels, kernel_size=1, stride=(stride, 1)),
                nn.BatchNorm2d(out_channels),
            )
        else:
            self.residual = None

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        res = x if self.residual is None else self.residual(x)
        x = self.gcn(x)
        x = self.tcn(x)
        return F.relu(x + res, inplace=True)


class STGCN(nn.Module):
    """Complete ST-GCN Network definition."""

    BEHAVIOR_CLASSES = {
        0: "Normal / Walking",
        1: "Aggressive Behaviour",
    }

    def __init__(self, in_channels: int = 3, num_classes: int = 2):
        super().__init__()
        self.A = nn.Parameter(torch.zeros(17, 17))
        self.data_bn = nn.BatchNorm1d(102)  # 3 * 17 * 2

        self.stgcn = nn.ModuleList([
            STGCNBlock(3, 64, stride=1, has_residual=True),
            STGCNBlock(64, 64, stride=1, has_residual=False),
            STGCNBlock(64, 128, stride=1, has_residual=True),
            STGCNBlock(128, 128, stride=1, has_residual=False),
            STGCNBlock(128, 256, stride=1, has_residual=True),
            STGCNBlock(256, 256, stride=1, has_residual=False),
        ])

        self.classifier = nn.Sequential(
            nn.Linear(256, 128),
            nn.ReLU(inplace=True),
            nn.Dropout(0.5),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        """
        Forward pass.
        Input x: (N, C, T, V, M) -> Batch, Channels (3), Temporal (Frames), Keypoints (17), MaxPersons (2)
        """
        N, C, T, V, M = x.size()
        x_bn = x.permute(0, 1, 3, 4, 2).contiguous().view(N, C * V * M, T)
        x_bn = self.data_bn(x_bn)
        x = x_bn.view(N, C, V * M, T).permute(0, 1, 3, 2).contiguous()  # (N, C, T, V*M)

        for block in self.stgcn:
            x = block(x)

        x = F.avg_pool2d(x, x.size()[2:])
        x = x.view(N, -1)
        out = self.classifier(x)
        return out


def load_stgcn_checkpoint(checkpoint_path: str, device: torch.device) -> STGCN:
    """Instantiate STGCN model and load trained state_dict weights."""
    model = STGCN(in_channels=3, num_classes=2)
    checkpoint = torch.load(checkpoint_path, map_location=device)

    state_dict = checkpoint["model_state_dict"] if "model_state_dict" in checkpoint else checkpoint
    model.load_state_dict(state_dict, strict=True)
    model.to(device)
    model.eval()
    return model
