<div align="center">

# 🧮 Systolic-Array CNN Accelerator

### A 4×4 MAC systolic array in Verilog that runs **every matrix multiplication of an int8 MNIST CNN**, with bit-exact agreement with the Python model

![Verilog](https://img.shields.io/badge/Verilog-2001-blue?style=for-the-badge)
![FPGA](https://img.shields.io/badge/Cyclone%20IV%20E-EP4CE22F17C6-0071C5?style=for-the-badge)
![Quartus](https://img.shields.io/badge/Quartus%20Prime%20Lite-18.1-00A3E0?style=for-the-badge)
![ModelSim](https://img.shields.io/badge/ModelSim-simulated-6A1B9A?style=for-the-badge)
![TensorFlow](https://img.shields.io/badge/TensorFlow%20%2F%20Keras-CNN-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)

**100 / 100 correct** &nbsp;•&nbsp; **logits bit-exact** &nbsp;•&nbsp; **46,600 tiles, 0 mismatches** &nbsp;•&nbsp; **16 PEs, 3 % of the FPGA**

*EE 224 Digital Systems course project: Implementing CNN Inference through Systolic Arrays*

<img src="screenshots/PartB_SystolicArray/B0_architecture.png" width="720" alt="4x4 systolic array architecture"/>

</div>

---

## 📑 Contents

1. [What this is](#-what-this-is)
2. [Results at a glance](#-results-at-a-glance)
3. [Architecture](#%EF%B8%8F-architecture)
4. [Part A: Processing Element](#-part-a-the-processing-element)
5. [Part B: 4×4 Systolic Array](#-part-b-the-44-systolic-array)
6. [Part C: CNN on the array](#-part-c-running-a-cnn-on-the-array)
7. [FPGA synthesis](#-fpga-synthesis-quartus)
8. [Repository layout](#-repository-layout)
9. [Reproduce everything](#-reproduce-everything)
10. [Report and slides](#-report--slides)

---

## 🚀 What this is

Systolic arrays are the matrix-multiply engines inside TPUs and most DNN accelerators. This project builds one from scratch and uses it to run a real network:

```mermaid
flowchart LR
    A["🔢 Part A<br/>MAC Processing Element<br/>pe.v"] --> B["🧱 Part B<br/>4×4 Systolic Array<br/>systolic_array_4x4.v"]
    B --> C["🧠 Part C<br/>MNIST CNN<br/>trained in Keras"]
    C --> Q["⚙️ int8 quantisation<br/>+ im2col lowering"]
    Q --> S["🖥️ ModelSim<br/>all 4 layers on the array"]
    S --> V["✅ 100/100 correct<br/>bit-exact logits"]
    B --> F["🔌 Quartus<br/>Cyclone IV E"]
```

The whole stack is covered: RTL → testbenches → FPGA synthesis and timing → CNN training → quantisation → hardware/software co-verification.

---

## 🏆 Results at a glance

| Part | What was tested | Result |
|:---:|---|---|
| **A** | Single MAC PE, self-checking testbench | ✅ **0 mismatches** |
| **B(i)** | 4×4 · 4×4 matrix product | ✅ correct in **10 cycles** (3N − 2) |
| **B(ii)** | 4×8 · 8×4 on the **same** array (K = 8) | ✅ correct in **14 cycles** (K + 2N − 2) |
| **C(i)** | Float CNN on MNIST (10 epochs, Adam 1e-3) | **98.83 %** train · **98.64 %** test |
| **C(ii)** | int8 CNN, every matmul on the systolic array | ✅ **100 / 100** (10 per digit), logits **bit-exact** with Python |
| **C(ii)** | Tile-level verification | **46,600 tiles**, **0 mismatches** vs reference |
| **C(ii)** | int8 model on the full 10,000-image test set (Python) | **98.61 %** (only −0.03 % vs float) |
| **FPGA** | Cyclone IV E EP4CE22F17C6 | 768 LEs (3 %), 16/132 9-bit multipliers, **timing met** (setup slack +3.79 ns @ slow 85 °C) |

---

## 🏗️ Architecture

**Output-stationary dataflow.** Rows of **A** stream in from the left, columns of **B** stream in from the top, and each PE keeps its own output element `C[i][j]` in an accumulator.

```
            b0      b1      b2      b3         ← columns of B (skewed by j clocks)
            ↓       ↓       ↓       ↓
  a0 →  [PE00] → [PE01] → [PE02] → [PE03] →
            ↓       ↓       ↓       ↓
  a1 →  [PE10] → [PE11] → [PE12] → [PE13] →     ← rows of A (skewed by i clocks)
            ↓       ↓       ↓       ↓
  a2 →  [PE20] → [PE21] → [PE22] → [PE23] →
            ↓       ↓       ↓       ↓
  a3 →  [PE30] → [PE31] → [PE32] → [PE33] →
                                                 PE(i,j).cout = C[i][j]
```

| Parameter | Value |
|---|---|
| Operand width `W` | 8-bit signed (two's complement) |
| Accumulator width `A` | 32-bit signed |
| Array size `N` | 4 × 4 = 16 PEs |
| Reset | synchronous, active-high |
| Inner dimension `K` | **any**: the array simply accumulates longer |
| Latency for one tile | K + 2N − 2 cycles |

---

## 🔢 Part A: The Processing Element

[`rtl/pe.v`](rtl/pe.v) is a registered MAC cell:

```verilog
aout(t) = ain(t-1)                       // pass A to the right
bout(t) = bin(t-1)                       // pass B downward
cout(t) = cout(t-1) + ain(t-1)*bin(t-1)  // accumulate
```

| Waveform | Transcript |
|:---:|:---:|
| <img src="screenshots/PartA_PE/A_pe_waveform.png" width="420"/> | <img src="screenshots/PartA_PE/A_pe_transcript.png" width="420"/> |

---

## 🧱 Part B: The 4×4 Systolic Array

[`rtl/systolic_array_4x4.v`](rtl/systolic_array_4x4.v) instantiates 16 PEs with `generate` loops and wires `aout → ain` horizontally and `bout → bin` vertically. The testbench [`tb/tb_systolic.v`](tb/tb_systolic.v) skews the inputs and checks against a behavioural reference.

### B(i): 4×4 · 4×4 in 10 cycles

| Waveform | Transcript |
|:---:|:---:|
| <img src="screenshots/PartB_SystolicArray/B1_systolic_4x4_waveform.png" width="420"/> | <img src="screenshots/PartB_SystolicArray/B1_systolic_4x4_transcript.png" width="420"/> |

### B(ii): 4×8 · 8×4 on the same hardware in 14 cycles

| Waveform | Transcript |
|:---:|:---:|
| <img src="screenshots/PartB_SystolicArray/B2_systolic_4x8_waveform.png" width="420"/> | <img src="screenshots/PartB_SystolicArray/B2_systolic_4x8_transcript.png" width="420"/> |

---

## 🧠 Part C: Running a CNN on the array

### C(i): The network

A compact MNIST CNN with **33,928 parameters**, trained in Keras ([`python/train_cnn.py`](python/train_cnn.py)):

```
Input 28×28×1
 └─ conv1  3×3, 5 filters, ReLU   → 26×26×5      (50 params)
 └─ pool1  2×2 max                → 13×13×5
 └─ conv2  3×3, 10 filters, ReLU  → 11×11×10     (460 params)
 └─ pool2  2×2 max                → 5×5×10
 └─ flatten → dropout             → 250
 └─ dense1 128, ReLU                             (32,128 params)
 └─ dense2 10, softmax                           (1,290 params)
```

| Accuracy vs epoch | Loss vs epoch |
|:---:|:---:|
| <img src="screenshots/PartC_CNN/C1_accuracy_vs_epoch.png" width="420"/> | <img src="screenshots/PartC_CNN/C1_loss_vs_epoch.png" width="420"/> |

### C(ii): Lowering every layer to the 4×4 array

**im2col** turns each convolution into a matrix product. Each product is then cut into **4×4 output tiles** and streamed through the array one tile at a time.

<div align="center"><img src="screenshots/PartC_CNN/C2_im2col_mapping.png" width="680" alt="im2col mapping"/></div>

| Layer | Matrix product | 4×4 tiles / image | MACs / image |
|---|---|---:|---:|
| conv1  | A[676 × 9] · W[9 × 5]       | 169 × 2 = **338** | 30,420 |
| conv2  | A[121 × 45] · W[45 × 10]    | 31 × 3 = **93**   | 54,450 |
| dense1 | A[1 × 250] · W[250 × 128]   | 1 × 32 = **32**   | 32,000 |
| dense2 | A[1 × 128] · W[128 × 10]    | 1 × 3 = **3**     | 1,280 |
| **Total** | | **466** | **118,150** |

466 tiles × 100 images = **46,600 tiles**, which matches the simulation log exactly. Full inference takes **18,873 clock cycles per image** (1,887,302 for all 100).

### ⚙️ int8 quantisation (bit-exact in Python and Verilog)

[`python/quantize_export.py`](python/quantize_export.py) builds an integer-only reference model, and [`tb/tb_cnn.v`](tb/tb_cnn.v) uses **exactly the same arithmetic**:

```
x_q   = round(x · 127)                                   pixels → 0..127
acc   = A_q @ W_q + b_q                                  int32, from the systolic array
a_q   = clamp((acc · M + 2^(S−1)) >> S, 0, 127)          ReLU + requantise, S = 24
class = argmax(acc4 + b4_q)
```

- Weights: symmetric per-tensor scales, `s_w = max|w| / 127`
- Activations: scales calibrated on 2,000 training images
- Requantisation: fixed-point multipliers `M = [48674, 69979, 47775]`, shift 24
- Exported to `data/*.hex` and `data/quant_params.vh` for `$readmemh`

### 🎯 Simulation results

| Tile-level waveform | 100-image transcript |
|:---:|:---:|
| <img src="screenshots/PartC_CNN/C2_cnn_tiles_waveform.png" width="420"/> | <img src="screenshots/PartC_CNN/C2_cnn_100images_transcript.png" width="420"/> |

| Predictions (100 test digits) | Confusion matrix |
|:---:|:---:|
| <img src="screenshots/PartC_CNN/C2_predictions_grid.png" width="420"/> | <img src="screenshots/PartC_CNN/C2_confusion_matrix.png" width="420"/> |

<details>
<summary>📜 Tile-check transcript</summary>
<br/>
<img src="screenshots/PartC_CNN/C2_cnn_tiles_transcript.png" width="720"/>
</details>

```
# Systolic tiles executed   : 46600   tile mismatches vs reference: 0
# Total clock cycles        : 1887302  (18873 per image)
# Agreement with python int8 model : 100 / 100
# FINAL TEST ACCURACY (systolic array simulation): 100 / 100 = 100 %
```

---

## 🔌 FPGA synthesis (Quartus)

| Quartus project | Compilation |
|:---:|:---:|
| <img src="screenshots/PartB_SystolicArray/B0_quartus_project.png" width="420"/> | <img src="screenshots/PartB_SystolicArray/B0_quartus_compile.png" width="420"/> |

| Resource (EP4CE22F17C6) | Used |
|---|---|
| Logic elements | 768 / 22,320 (**3 %**) |
| Registers | 768 |
| Embedded 9-bit multipliers | 16 / 132 (**12 %**), one per PE |
| Memory bits | 0 |

| Timing corner | Setup slack | Hold slack |
|---|---:|---:|
| Slow 1200 mV 85 °C | **+3.794 ns** | +0.372 ns |
| Slow 1200 mV 0 °C  | +4.294 ns | +0.337 ns |
| Fast 1200 mV 0 °C  | +6.331 ns | +0.193 ns |

All corners meet timing with TNS = 0. Full reports are in [`quartus/output_files/`](quartus/output_files).

---

## 📁 Repository layout

```
.
├── rtl/                      Design
│   ├── pe.v                    Part A: MAC processing element
│   └── systolic_array_4x4.v    Part B: 4×4 output-stationary array
├── tb/                       Testbenches
│   ├── tb_pe.v                 Part A
│   ├── tb_systolic.v           Part B(i) K=4 / B(ii) K=8
│   └── tb_cnn.v                Part C(ii): full CNN on the array
├── sim/                      ModelSim .do scripts, results, screenshot automation
├── quartus/                  Quartus Prime Lite 18.1 project + compile/timing reports
├── python/                   Training, quantisation, analysis, figures, report builder
├── data/                     Trained model, int8 weights/biases/images (.hex), logs
├── screenshots/              All waveforms, transcripts and figures (Parts A, B, C)
├── report/                   Final report (PDF + DOCX) and presentation slides
└── requirements.txt
```

<details>
<summary>📂 What is in <code>data/</code></summary>

| File | Contents |
|---|---|
| `cnn_mnist.keras` | Trained float Keras model |
| `w1..w4.hex`, `b1..b4.hex` | int8 weights / int32 biases per layer |
| `images.hex`, `labels.hex` | 100 test images (10 per digit) and labels |
| `py_int_pred.hex`, `py_logits.txt` | Python int8 reference predictions and logits |
| `quant_params.vh` | `SHIFT`, `M1..M3`, `NIMG` for the testbench |
| `quant_info.json` | Scales, multipliers, accuracies, selected test indices |
| `history.json`, `train_log.txt`, `C1_model_summary.txt` | Training record |
| `cnn_sim_log.txt`, `sim_summary.json` | ModelSim results |

</details>

---

## 🔁 Reproduce everything

### 1. Hardware simulation (ModelSim, run from `sim/`)

```bash
vsim -do wave_pe.do          # Part A
vsim -do wave_sys4.do        # Part B(i)   4x4 · 4x4
vsim -do wave_sys8.do        # Part B(ii)  4x8 · 8x4
vsim -do wave_cnn_tile.do    # Part C(ii)  tile-level waveform, 1 image
vsim -do wave_cnn_full.do    # Part C(ii)  all 100 images
```

### 2. FPGA (Quartus Prime Lite 18.1)

```bash
quartus_sh -t quartus/create_project.tcl    # or open quartus/systolic_cnn.qpf
```

### 3. Software pipeline (Python 3.13)

```bash
pip install -r requirements.txt
cd python
python train_cnn.py          # C(i):  train the CNN        → data/cnn_mnist.keras
python quantize_export.py    # C(ii): int8 + im2col export → data/*.hex
#   → run tb_cnn in ModelSim (wave_cnn_full.do)
python analyze_sim.py        # compare simulation vs Python
python make_figures.py       # plots, confusion matrix, predictions grid
python build_report.py       # regenerate the report
```

---

## 📄 Report & slides

- 📘 **Final report:** [`report/EE224_CourseProject_Report.pdf`](report/EE224_CourseProject_Report.pdf) (editable [`.docx`](report/EE224_CourseProject_Report.docx))
- 🎤 **Presentation:** [`report/EE224_Presentation_Slides.pdf`](report/EE224_Presentation_Slides.pdf)

---

<div align="center">

**EE 224 · Digital Systems · Course Project**

*PE → systolic array → CNN, verified bit for bit.*

</div>
