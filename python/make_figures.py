"""Report figures: systolic-array architecture and the MNIST im2col mapping."""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS_B = os.path.join(HERE, "..", "screenshots", "PartB_SystolicArray")
SHOTS_C = os.path.join(HERE, "..", "screenshots", "PartC_CNN")
for d in (SHOTS_B, SHOTS_C):
    os.makedirs(d, exist_ok=True)

# ---------------------------------------------------------------- figure 1
fig, ax = plt.subplots(figsize=(9, 7.2))
ax.set_xlim(-4.2, 5.2); ax.set_ylim(-5.6, 2.6); ax.axis("off")
for i in range(4):
    for j in range(4):
        x, y = j * 1.25, -i * 1.25
        ax.add_patch(FancyBboxPatch((x - .35, y - .35), .7, .7,
                     boxstyle="round,pad=0.02", fc="#dbe9f6", ec="#1f4e79", lw=1.5))
        ax.text(x, y + .08, "PE", ha="center", va="center", fontsize=10, weight="bold")
        ax.text(x, y - .17, f"c{i}{j}", ha="center", va="center", fontsize=8, color="#7a3e00")
        if j < 3:
            ax.annotate("", (x + .9, y), (x + .36, y),
                        arrowprops=dict(arrowstyle="-|>", color="#0b7a75", lw=1.4))
        if i < 3:
            ax.annotate("", (x, y - .9), (x, y - .36),
                        arrowprops=dict(arrowstyle="-|>", color="#8e44ad", lw=1.4))
    # left inputs
    y = -i * 1.25
    seq = "  ".join([f"a{i}{k}" for k in (3, 2, 1, 0)] + ["0"] * i)
    ax.text(-0.6, y, seq, ha="right", va="center", fontsize=9, family="monospace", color="#0b7a75")
    ax.annotate("", (-.36, y), (-.58, y), arrowprops=dict(arrowstyle="-|>", color="#0b7a75", lw=1.4))
for j in range(4):
    x = j * 1.25
    col = [f"b{k}{j}" for k in (3, 2, 1, 0)] + ["0"] * j
    for n, s in enumerate(reversed(col)):
        ax.text(x, .62 + n * .28, s, ha="center", va="center", fontsize=8.5,
                family="monospace", color="#8e44ad")
    ax.annotate("", (x, .36), (x, .5), arrowprops=dict(arrowstyle="-|>", color="#8e44ad", lw=1.4))
ax.text(.6 + 1.25, -5.15,
        "a flows left -> right (aout -> ain),  b flows top -> bottom (bout -> bin)\n"
        "PE(i,j) accumulates C[i][j] = sum_k a_ik * b_kj in its cout register (output-stationary)",
        ha="center", fontsize=9)
ax.set_title("4 x 4 output-stationary systolic array (systolic_array_4x4.v)", fontsize=12)
fig.tight_layout()
fig.savefig(os.path.join(SHOTS_B, "B0_architecture.png"), dpi=160)

# ---------------------------------------------------------------- figure 2
fig, ax = plt.subplots(figsize=(11, 4.6))
ax.set_xlim(0, 22); ax.set_ylim(0, 9); ax.axis("off")
# image
ax.add_patch(Rectangle((0.3, 2), 4.2, 4.2, fc="#f2f2f2", ec="k"))
ax.add_patch(Rectangle((0.6, 4.6), 1.35, 1.35, fc="#ffd27f", ec="#c06000", lw=1.5))
ax.text(2.4, 6.5, "28 x 28 MNIST image\n(1 channel, int8 0..127)", ha="center", fontsize=9)
ax.text(1.27, 5.27, "x1 x2 x3\nx4 x5 x6\nx7 x8 x9", ha="center", va="center", fontsize=6.5, family="monospace")
ax.annotate("", (6.0, 5.3), (4.6, 5.3), arrowprops=dict(arrowstyle="-|>", lw=1.5))
ax.text(5.3, 5.6, "3x3 slice,\nstride 1", ha="center", fontsize=8)
# A matrix
ax.add_patch(Rectangle((6.2, 1.2), 3.2, 6.3, fc="#e3f1ff", ec="#1f4e79"))
ax.add_patch(Rectangle((6.2, 6.9), 3.2, .6, fc="#ffd27f", ec="#c06000"))
ax.text(7.8, 7.2, "[x1 x2 ... x9]", ha="center", va="center", fontsize=8, family="monospace")
ax.text(7.8, 4.2, "676 rows\n(26 x 26 output\npositions)\n\n9 columns", ha="center", va="center", fontsize=9)
ax.text(7.8, 7.85, "A1 = im2col(image)", ha="center", fontsize=10, weight="bold")
ax.text(10.2, 4.3, "x", fontsize=20, ha="center", va="center")
# B matrix
ax.add_patch(Rectangle((11.0, 3.0), 2.4, 2.7, fc="#f5e6ff", ec="#8e44ad"))
ax.text(12.2, 4.35, "9 rows\n(3x3 kernel)\n\n5 columns\n(5 kernels)", ha="center", va="center", fontsize=9)
ax.text(12.2, 6.1, "W1 (int8)", ha="center", fontsize=10, weight="bold")
ax.text(14.1, 4.3, "=", fontsize=20, ha="center", va="center")
ax.add_patch(Rectangle((14.8, 1.2), 2.4, 6.3, fc="#fff4cc", ec="#7a5c00"))
ax.text(16.0, 4.3, "676 x 5\nconv1 output\n(+bias, ReLU,\nrequant ->\n26x26x5)", ha="center", va="center", fontsize=9)
ax.text(16.0, 7.85, "C1", ha="center", fontsize=10, weight="bold")
# table of all layers
txt = ("All layers as matrix products on the 4x4 array\n\n"
       "conv1 : [676x9]   x [9x5]\n"
       "conv2 : [121x45]  x [45x10]\n"
       "         (3x3x5 slices of pool1)\n"
       "dense1: [1x250]   x [250x128]\n"
       "dense2: [1x128]   x [128x10]\n\n"
       "Each product is cut into 4x4\n"
       "output tiles; a tile with inner\n"
       "dimension K takes K+6 clocks\n"
       "(+1 clock to reset the PEs).")
ax.text(17.7, 4.3, txt, fontsize=8.5, family="monospace", va="center")
ax.set_title("Lowering convolution to matrix multiplication (im2col) for grayscale MNIST, 2-D 3x3 kernels",
             fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(SHOTS_C, "C2_im2col_mapping.png"), dpi=160)
print("figures saved")
