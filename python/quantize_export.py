"""
EE 224 Course Project - Part C(ii), step 1
Quantise the trained CNN to 8-bit integers (to match the W=8 bit ain/bin of
the PE), lower every layer to matrix multiplications (im2col), build a
bit-exact integer reference model and export everything the Verilog
testbench needs.

Integer pipeline (identical in Python and in tb_cnn.v):
  x_q   = round(x * 127)                      0..127   (input pixels, scale 1/127)
  conv1 : A1 = im2col(x_q)      [676 x   9]   B1 = W1_q [  9 x   5]
  acc   = A1 @ B1 + b1_q                       int32 (from the systolic array)
  a1_q  = clamp((acc * M1 + 2^(S-1)) >> S, 0, 127)   (= ReLU + requantise)
  pool1 : 2x2 max                       -> 13x13x5
  conv2 : A2 = im2col(pool1)    [121 x  45]   B2 = W2_q [ 45 x  10]
  pool2 : 2x2 max                       -> 5x5x10 -> flatten (h,w,c) = 250
  dense1: A3 = flat             [  1 x 250]   B3 = W3_q [250 x 128]  (+ReLU, requant)
  dense2: A4 = d1               [  1 x 128]   B4 = W4_q [128 x  10]
  class = argmax(acc4 + b4_q)
Weights use symmetric per-tensor scales s_w = max|w|/127.
Activation scales s_a are calibrated on 2000 training images.
"""
import json, os
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import numpy as np
import keras

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SHIFT = 24                      # fixed-point fraction bits of the requant multipliers
N_PER_CLASS = 10                # 10 test samples of every digit -> 100 samples

model = keras.models.load_model(os.path.join(DATA, "cnn_mnist.keras"))
(x_train, _), (x_test, y_test) = keras.datasets.mnist.load_data()
x_train = x_train.astype(np.float32) / 255.0
x_test = x_test.astype(np.float32) / 255.0

W1, b1 = model.get_layer("conv1").get_weights()   # (3,3,1,5)
W2, b2 = model.get_layer("conv2").get_weights()   # (3,3,5,10)
W3, b3 = model.get_layer("dense1").get_weights()  # (250,128)
W4, b4 = model.get_layer("dense2").get_weights()  # (128,10)

# ---------------- float reference with layer outputs (for calibration) ---
probe = keras.Model(model.input, [model.get_layer(n).output for n in
                                   ("conv1", "conv2", "dense1", "dense2")])
calib = probe.predict(x_train[:2000, ..., None], verbose=0)
# 99.99th percentile clipping of ReLU outputs -> activation scale
s_x = 1.0 / 127
s_a1 = np.percentile(calib[0], 99.99) / 127
s_a2 = np.percentile(calib[1], 99.99) / 127
s_a3 = np.percentile(calib[2], 99.99) / 127

def qw(w):
    s = np.abs(w).max() / 127.0
    return np.clip(np.round(w / s), -127, 127).astype(np.int64), s

W1q, s_w1 = qw(W1.reshape(9, 5))         # row index = ky*3+kx
W2q, s_w2 = qw(W2.reshape(45, 10))       # row index = (ky*3+kx)*5 + c
W3q, s_w3 = qw(W3)
W4q, s_w4 = qw(W4)
b1q = np.round(b1 / (s_x * s_w1)).astype(np.int64)
b2q = np.round(b2 / (s_a1 * s_w2)).astype(np.int64)
b3q = np.round(b3 / (s_a2 * s_w3)).astype(np.int64)
b4q = np.round(b4 / (s_a3 * s_w4)).astype(np.int64)
M1 = int(round(s_x * s_w1 / s_a1 * 2**SHIFT))
M2 = int(round(s_a1 * s_w2 / s_a2 * 2**SHIFT))
M3 = int(round(s_a2 * s_w3 / s_a3 * 2**SHIFT))

def requant(acc, M):
    return np.clip((acc * M + (1 << (SHIFT - 1))) >> SHIFT, 0, 127)

def im2col(fm, k=3):
    """fm: (H,W,C) -> (num_patches, k*k*C), patch element order (ky,kx,c)."""
    H, Wd, C = fm.shape
    oh, ow = H - k + 1, Wd - k + 1
    cols = np.empty((oh * ow, k * k * C), dtype=np.int64)
    for ky in range(k):
        for kx in range(k):
            sl = fm[ky:ky + oh, kx:kx + ow, :].reshape(oh * ow, C)
            cols[:, (ky * k + kx) * C:(ky * k + kx + 1) * C] = sl
    return cols, oh, ow

def maxpool(fm):
    H, Wd, C = fm.shape
    h, w = H // 2, Wd // 2
    return fm[:2 * h, :2 * w].reshape(h, 2, w, 2, C).max(axis=(1, 3))

def int_infer(img_q):
    """Bit-exact integer model of what the testbench + systolic array do."""
    A1, oh, ow = im2col(img_q.reshape(28, 28, 1))
    a1 = requant(A1 @ W1q + b1q, M1).reshape(oh, ow, 5)
    p1 = maxpool(a1)
    A2, oh, ow = im2col(p1)
    a2 = requant(A2 @ W2q + b2q, M2).reshape(oh, ow, 10)
    p2 = maxpool(a2).reshape(-1)                   # (h,w,c) flatten = Keras order
    d1 = requant(p2 @ W3q + b3q, M3)
    logits = d1 @ W4q + b4q
    return int(np.argmax(logits)), logits, dict(A1=A1, A2=A2, p2=p2, d1=d1)

# ---------------- accuracy of the integer model --------------------------
xq_test = np.round(x_test * 127).astype(np.int64)
int_pred = np.array([int_infer(im)[0] for im in xq_test])
int_acc = float((int_pred == y_test).mean())
float_pred = model.predict(x_test[..., None], verbose=0).argmax(1)
float_acc = float((float_pred == y_test).mean())
print(f"float model test acc (10000) : {float_acc*100:.2f} %")
print(f"int8 model  test acc (10000) : {int_acc*100:.2f} %")

# ---------------- choose 100 test samples, 10 per digit ------------------
idx = np.concatenate([np.where(y_test == d)[0][:N_PER_CLASS] for d in range(10)])
sel_pred = int_pred[idx]
sel_acc = float((sel_pred == y_test[idx]).mean())
print(f"int8 model on the 100 selected samples: {sel_acc*100:.1f} %")

# ---------------- export for the Verilog testbench -----------------------
def hex8(v):  return f"{int(v) & 0xFF:02x}"
def hex32(v): return f"{int(v) & 0xFFFFFFFF:08x}"
def dump(name, arr, fmt):
    with open(os.path.join(DATA, name), "w") as f:
        f.write("\n".join(fmt(v) for v in np.asarray(arr).reshape(-1)) + "\n")

dump("images.hex", xq_test[idx], hex8)               # 100 x 784, row-major
dump("labels.hex", y_test[idx], hex8)
dump("py_int_pred.hex", sel_pred, hex8)              # golden predictions
dump("w1.hex", W1q, hex8); dump("b1.hex", b1q, hex32)
dump("w2.hex", W2q, hex8); dump("b2.hex", b2q, hex32)
dump("w3.hex", W3q, hex8); dump("b3.hex", b3q, hex32)
dump("w4.hex", W4q, hex8); dump("b4.hex", b4q, hex32)
with open(os.path.join(DATA, "quant_params.vh"), "w") as f:
    f.write("// generated by quantize_export.py - requantisation multipliers\n")
    f.write(f"localparam integer SHIFT = {SHIFT};\n")
    f.write(f"localparam integer M1 = {M1};\n")
    f.write(f"localparam integer M2 = {M2};\n")
    f.write(f"localparam integer M3 = {M3};\n")
    f.write(f"localparam integer NIMG = {len(idx)};\n")

# Golden logits of every selected image (to compare with the simulation)
_, lg, inter = int_infer(xq_test[idx[0]])
np.savetxt(os.path.join(DATA, "py_logits.txt"),
           np.array([int_infer(xq_test[i])[1] for i in idx]), fmt="%d")

info = dict(float_test_acc=float_acc, int8_test_acc=int_acc,
            int8_selected_acc=sel_acc, selected_indices=idx.tolist(),
            s_x=s_x, s_a1=float(s_a1), s_a2=float(s_a2), s_a3=float(s_a3),
            s_w=[float(s_w1), float(s_w2), float(s_w3), float(s_w4)],
            M=[M1, M2, M3], SHIFT=SHIFT,
            w_range=[int(abs(w).max()) for w in (W1q, W2q, W3q, W4q)],
            b_range=[int(abs(b).max()) for b in (b1q, b2q, b3q, b4q)],
            max_abs_acc_img0=int(max(abs(inter["A1"] @ W1q).max(),
                                     abs(inter["A2"] @ W2q).max())))
with open(os.path.join(DATA, "quant_info.json"), "w") as f:
    json.dump(info, f, indent=2)
print(json.dumps({k: v for k, v in info.items() if k != "selected_indices"}, indent=2))
