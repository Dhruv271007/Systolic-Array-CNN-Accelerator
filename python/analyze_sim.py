"""
EE 224 Course Project - Part C(ii), step 3
Compare the ModelSim systolic-array results (sim/sim_preds.txt, written by
tb_cnn.v) with the Python bit-exact int8 model, and plot the 100 test
images with their hardware predictions.
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SIM = os.path.join(HERE, "..", "sim")
SHOTS = os.path.join(HERE, "..", "screenshots", "PartC_CNN")
os.makedirs(SHOTS, exist_ok=True)

sim = np.loadtxt(os.path.join(SIM, "sim_preds.txt"), dtype=np.int64)
idx, labels, preds, sim_logits = sim[:, 0], sim[:, 1], sim[:, 2], sim[:, 3:]
py_logits = np.loadtxt(os.path.join(DATA, "py_logits.txt"), dtype=np.int64)
imgs = np.array([int(v, 16) for v in open(os.path.join(DATA, "images.hex")).read().split()])
imgs = imgs.reshape(-1, 28, 28)

exact = bool(np.array_equal(sim_logits, py_logits[:len(sim)]))
acc = float((preds == labels).mean())
print(f"images simulated            : {len(sim)}")
print(f"logits bit-exact vs python  : {exact}")
print(f"systolic-array accuracy     : {acc*100:.1f} %")

# confusion matrix
cm = np.zeros((10, 10), dtype=int)
for l, p in zip(labels, preds):
    cm[l, p] += 1

fig, ax = plt.subplots(10, 10, figsize=(10, 11))
for k in range(len(sim)):
    a = ax[k // 10, k % 10]
    a.imshow(imgs[k], cmap="gray_r")
    ok = preds[k] == labels[k]
    a.set_title(f"pred {preds[k]}", fontsize=8, color="green" if ok else "red")
    a.axis("off")
fig.suptitle(f"100 MNIST test images classified by the 4x4 systolic array (ModelSim)\n"
             f"accuracy = {acc*100:.0f} %   (green = correct, red = wrong)", fontsize=11)
fig.tight_layout()
fig.savefig(os.path.join(SHOTS, "C2_predictions_grid.png"), dpi=130)

fig, a = plt.subplots(figsize=(5.2, 4.6))
a.imshow(cm, cmap="Blues")
for i in range(10):
    for j in range(10):
        if cm[i, j]:
            a.text(j, i, cm[i, j], ha="center", va="center",
                   color="white" if cm[i, j] > 5 else "black", fontsize=9)
a.set_xticks(range(10)); a.set_yticks(range(10))
a.set_xlabel("Predicted digit (systolic array)"); a.set_ylabel("True digit")
a.set_title("Confusion matrix - 100 test samples")
fig.tight_layout()
fig.savefig(os.path.join(SHOTS, "C2_confusion_matrix.png"), dpi=150)

with open(os.path.join(DATA, "sim_summary.json"), "w") as f:
    json.dump(dict(n=len(sim), accuracy=acc, logits_bit_exact=exact,
                   confusion=cm.tolist()), f, indent=2)
