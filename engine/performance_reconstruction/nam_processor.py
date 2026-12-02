"""Genuine Neural Amp Modeler (`.nam` WaveNet v0.5.0) PyTorch Tone Processor.

IMPORTANT ARCHITECTURAL DISTINCTION (Phase 05.9 Section 04):
  Neural Amp Modeler (NAM) is strictly an **Amplifier / Tone Processing Engine**,
  NOT a musical performance generator. It processes a dry DI guitar signal through
  a captured real tube amplifier neural network (WaveNet dilated causal convolutions),
  followed by a studio speaker cabinet impulse response.

Weight deserialization strictly follows `sdatkinson/NeuralAmpModelerCore` (`wavenet.cpp`):
  For each layer array:
    1. rechannel (1x1 Conv1d, no bias): (channels, input_size)
    2. For each dilation in dilations:
       - conv (dilated Conv1d, bias=True): (z_channels, channels, kernel_size) + (z_channels,)
       - input_mixer (1x1 Conv1d, no bias): (z_channels, condition_size)
       - 1x1 residual/post conv (bias=True): (channels, channels) + (channels,)
    3. head_rechannel (1x1 Conv1d, bias=head_bias): (head_size, channels) [+ (head_size,)]
  Final scalar: head_scale
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F
from scipy.signal import butter, fftconvolve, sosfilt


def _get_activation(name: str):
    key = name.lower()
    if key == "tanh":
        return torch.tanh
    if key == "relu":
        return F.relu
    if key == "sigmoid":
        return torch.sigmoid
    if key in ("silu", "swish"):
        return F.silu
    if key == "leakyrelu":
        return F.leaky_relu
    return torch.tanh


class _NamWaveNetLayer(nn.Module):
    def __init__(
        self,
        condition_size: int,
        channels: int,
        kernel_size: int,
        dilation: int,
        activation: str,
        gated: bool,
    ) -> None:
        super().__init__()
        self.channels = channels
        self.kernel_size = kernel_size
        self.dilation = dilation
        self.gated = gated
        self.act = _get_activation(activation)
        z_ch = channels * 2 if gated else channels
        self.conv = nn.Conv1d(channels, z_ch, kernel_size, dilation=dilation, bias=True)
        self.input_mixer = nn.Conv1d(condition_size, z_ch, 1, bias=False)
        self.res_1x1 = nn.Conv1d(channels, channels, 1, bias=True)

    def load_from_flat(self, w: np.ndarray, idx: int) -> int:
        # 1. conv weight + bias
        n = self.conv.weight.numel()
        self.conv.weight.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.conv.weight))
        idx += n
        n = self.conv.bias.numel()
        self.conv.bias.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.conv.bias))
        idx += n
        # 2. input_mixer weight (no bias)
        n = self.input_mixer.weight.numel()
        self.input_mixer.weight.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.input_mixer.weight))
        idx += n
        # 3. 1x1 weight + bias
        n = self.res_1x1.weight.numel()
        self.res_1x1.weight.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.res_1x1.weight))
        idx += n
        n = self.res_1x1.bias.numel()
        self.res_1x1.bias.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.res_1x1.bias))
        idx += n
        return idx

    def forward(self, x: torch.Tensor, c: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
        pad = (self.kernel_size - 1) * self.dilation
        x_pad = F.pad(x, (pad, 0))
        z = self.conv(x_pad) + self.input_mixer(c)
        if self.gated:
            z1, z2 = z[:, : self.channels, :], z[:, self.channels :, :]
            post = self.act(z1) * torch.sigmoid(z2)
        else:
            post = self.act(z)
        out = x + self.res_1x1(post)
        return out, post


class _NamWaveNetLayerArray(nn.Module):
    def __init__(self, cfg: Dict[str, Any]) -> None:
        super().__init__()
        self.rechannel = nn.Conv1d(cfg["input_size"], cfg["channels"], 1, bias=False)
        self.layers = nn.ModuleList(
            [
                _NamWaveNetLayer(
                    condition_size=cfg["condition_size"],
                    channels=cfg["channels"],
                    kernel_size=cfg["kernel_size"],
                    dilation=d,
                    activation=cfg.get("activation", "Tanh"),
                    gated=bool(cfg.get("gated", False)),
                )
                for d in cfg["dilations"]
            ]
        )
        self.head_rechannel = nn.Conv1d(
            cfg["channels"], cfg["head_size"], 1, bias=bool(cfg.get("head_bias", False))
        )

    def load_from_flat(self, w: np.ndarray, idx: int) -> int:
        n = self.rechannel.weight.numel()
        self.rechannel.weight.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.rechannel.weight))
        idx += n
        for layer in self.layers:
            idx = layer.load_from_flat(w, idx)
        n = self.head_rechannel.weight.numel()
        self.head_rechannel.weight.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.head_rechannel.weight))
        idx += n
        if self.head_rechannel.bias is not None:
            n = self.head_rechannel.bias.numel()
            self.head_rechannel.bias.data.copy_(torch.from_numpy(w[idx : idx + n]).view_as(self.head_rechannel.bias))
            idx += n
        return idx

    def forward(
        self, layer_input: torch.Tensor, cond: torch.Tensor, head_input: torch.Tensor | None
    ) -> Tuple[torch.Tensor, torch.Tensor]:
        x = self.rechannel(layer_input)
        head_acc = torch.zeros_like(x) if head_input is None else head_input
        for layer in self.layers:
            x, post = layer(x, cond)
            head_acc = head_acc + post
        return x, self.head_rechannel(head_acc)


class NamWaveNetAmp(nn.Module):
    """Exact PyTorch inference module for standard `.nam` v0.5.0 WaveNet captures."""

    def __init__(self, nam_json: Dict[str, Any]) -> None:
        super().__init__()
        if nam_json.get("architecture") != "WaveNet":
            raise ValueError(f"Unsupported NAM architecture: {nam_json.get('architecture')}")
        cfg = nam_json["config"]
        self.layer_arrays = nn.ModuleList([_NamWaveNetLayerArray(lc) for lc in cfg["layers"]])
        self.head_scale = float(cfg.get("head_scale", 0.02))
        self.metadata = dict(nam_json.get("metadata", {}))
        self.sample_rate = int(nam_json.get("sample_rate", 48000))

        weights = np.asarray(nam_json["weights"], dtype=np.float32)
        idx = 0
        for arr in self.layer_arrays:
            idx = arr.load_from_flat(weights, idx)
        # Trailing head_scale weight is stored as the final float in standard NAM v0.5.0 exports
        if idx == len(weights) - 1:
            self.head_scale = float(weights[idx])
            idx += 1
        if idx != len(weights):
            raise ValueError(f"NAM weight count mismatch: consumed {idx} of {len(weights)} floats")

    @classmethod
    def from_file(cls, nam_path: Path) -> "NamWaveNetAmp":
        data = json.loads(Path(nam_path).read_text(encoding="utf-8"))
        model = cls(data)
        model.eval()
        return model

    @torch.inference_mode()
    def process_mono(self, di_mono: np.ndarray, *, input_gain_db: float = 0.0, chunk_samples: int = 96000) -> np.ndarray:
        """Process a mono float32 DI signal through the captured neural tube amp."""
        x_in = di_mono.astype(np.float32) * (10.0 ** (input_gain_db / 20.0))
        n = len(x_in)
        if n == 0:
            return x_in
        # Receptive field padding for overlap-discard chunking (sum of dilations * (k-1) ~ 2046 samples)
        rf = 2048
        out = np.zeros(n, dtype=np.float32)
        pos = 0
        while pos < n:
            end = min(n, pos + chunk_samples)
            ctx_start = max(0, pos - rf)
            seg = x_in[ctx_start:end]
            t_in = torch.from_numpy(seg).view(1, 1, -1)
            cond = t_in
            layer_in = t_in
            head_in = None
            for arr in self.layer_arrays:
                layer_in, head_out = arr(layer_in, cond, head_in)
                head_in = head_out
            y_seg = (head_in * self.head_scale).squeeze(0).squeeze(0).numpy()
            valid_offset = pos - ctx_start
            out[pos:end] = y_seg[valid_offset : valid_offset + (end - pos)]
            pos = end
        # Remove any tiny DC offset produced by asymmetric tube clipping
        out = out - float(np.mean(out))
        return np.clip(out, -0.99, 0.99).astype(np.float32)


def build_british_4x12_cabinet_ir(sr: int = 48000, duration_sec: float = 0.045) -> np.ndarray:
    """Construct a minimum-phase-like British 4x12 (Celestion V30 / Greenback SM57+R121) stereo cabinet IR."""
    n = int(round(duration_sec * sr))
    rng = np.random.default_rng(590412)
    t = np.arange(n, dtype=np.float64) / sr
    # Tight cabinet impulse core + damped wooden cab resonances + speaker rolloff
    ir_l = np.zeros(n, dtype=np.float64)
    ir_r = np.zeros(n, dtype=np.float64)
    ir_l[0] = 1.0
    ir_r[0] = 0.96
    # Early cab enclosure reflections (1.2ms .. 14ms)
    for delay_ms, gain_l, gain_r in (
        (0.45, -0.35, -0.30),
        (1.15, 0.28, 0.24),
        (2.30, -0.22, -0.26),
        (4.10, 0.16, 0.14),
        (6.80, -0.10, -0.12),
        (11.2, 0.06, 0.07),
    ):
        idx = int(round((delay_ms / 1000.0) * sr))
        if idx < n:
            ir_l[idx] += gain_l
            ir_r[idx] += gain_r
    # Add short exponentially damped wood/cone tail
    env = np.exp(-t / 0.0085)
    ir_l += rng.normal(0.0, 0.035, n) * env
    ir_r += rng.normal(0.0, 0.035, n) * env

    # Speaker cone bandpass: tight high-pass at 85 Hz, classic guitar cab steep low-pass at 5200 Hz
    sos_hp = butter(2, 85.0, btype="highpass", fs=sr, output="sos")
    sos_lp = butter(4, 5200.0, btype="lowpass", fs=sr, output="sos")
    # Mid-presence bark around 2.4 kHz (SM57) and low-mid punch around 140 Hz (4x12 closed back)
    sos_mid = butter(2, [1600.0, 3400.0], btype="bandpass", fs=sr, output="sos")
    sos_thump = butter(2, [105.0, 210.0], btype="bandpass", fs=sr, output="sos")

    def _shape(ir: np.ndarray, bright_bias: float) -> np.ndarray:
        base = sosfilt(sos_lp, sosfilt(sos_hp, ir))
        mid = sosfilt(sos_mid, ir) * (0.45 * bright_bias)
        thump = sosfilt(sos_thump, ir) * 0.35
        shaped = base + mid + thump
        norm = math.sqrt(float(np.sum(shaped**2))) + 1e-12
        return (shaped / norm).astype(np.float32)

    return np.stack([_shape(ir_l, 1.05), _shape(ir_r, 0.92)], axis=1)


def apply_cabinet_ir(mono_or_stereo: np.ndarray, sr: int = 48000) -> np.ndarray:
    """Convolve NAM amp output with the stereo 4x12 cabinet IR."""
    ir = build_british_4x12_cabinet_ir(sr=sr)
    if mono_or_stereo.ndim == 1:
        x_l = mono_or_stereo.astype(np.float32)
        x_r = x_l
    else:
        x_l = mono_or_stereo[:, 0].astype(np.float32)
        x_r = mono_or_stereo[:, 1].astype(np.float32)
    y_l = fftconvolve(x_l, ir[:, 0], mode="full")[: len(x_l)]
    y_r = fftconvolve(x_r, ir[:, 1], mode="full")[: len(x_r)]
    out = np.stack([y_l, y_r], axis=1).astype(np.float32)
    return np.clip(out, -0.99, 0.99)
