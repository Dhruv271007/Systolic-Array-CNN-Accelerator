"""
Builds report/EE224_CourseProject_Report.docx from the code, logs, plots and
ModelSim / Quartus screenshots of this project. Convert to PDF with Word
(build_report.ps1 does both).
"""
import json, os, re
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_COLOR_INDEX
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt, Cm, RGBColor

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
P = lambda *a: os.path.join(ROOT, *a)
hist = json.load(open(P("data", "history.json")))
qi = json.load(open(P("data", "quant_info.json")))
sim = json.load(open(P("data", "sim_summary.json")))
simlog = open(P("data", "cnn_sim_log.txt"), encoding="utf-8", errors="ignore").read()
total_cycles = int(re.search(r"Total clock cycles\s*:\s*(\d+)", simlog).group(1))
per_img = int(re.search(r"\((\d+) per image\)", simlog).group(1))
tiles = int(re.search(r"tiles executed\s*:\s*(\d+)", simlog).group(1))
lc = re.search(r"conv1=(\d+) conv2=(\d+) dense1=(\d+) dense2=(\d+)", simlog).groups()
flow = open(P("quartus", "output_files", "systolic_array_4x4.flow.rpt")).read()
sta = open(P("quartus", "output_files", "systolic_array_4x4.sta.summary")).read()
setup_slack = float(re.search(r"Slow 1200mV 85C Model Setup 'clk'\s*\nSlack : ([\d.-]+)", sta).group(1))
fmax = 1000.0 / (10.0 - setup_slack)

doc = Document()
sec = doc.sections[0]
sec.left_margin = sec.right_margin = Cm(2.0)
sec.top_margin = sec.bottom_margin = Cm(1.8)
st = doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)

def para(text="", bold=False, italic=False, size=None, align=None, color=None, hl=False, space_after=6):
    p = doc.add_paragraph()
    # support **bold** inline
    for i, part in enumerate(re.split(r"(\*\*.+?\*\*)", text)):
        if not part:
            continue
        r = p.add_run(part.strip("*") if part.startswith("**") else part)
        r.bold = bold or part.startswith("**")
        r.italic = italic
        if size: r.font.size = Pt(size)
        if color: r.font.color.rgb = RGBColor(*color)
        if hl: r.font.highlight_color = WD_COLOR_INDEX.YELLOW
    if align == "c": p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(space_after)
    return p

def bullet(text):
    p = doc.add_paragraph(style="List Bullet")
    for part in re.split(r"(\*\*.+?\*\*)", text):
        if part:
            r = p.add_run(part.strip("*")); r.bold = part.startswith("**")
    p.paragraph_format.space_after = Pt(2)

def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd"); s.set(qn("w:val"), "clear"); s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), hexcolor); tcPr.append(s)

def table(rows, header=True, widths=None, size=9.5):
    t = doc.add_table(rows=len(rows), cols=len(rows[0]))
    t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = t.cell(i, j); c.text = ""
            r = c.paragraphs[0].add_run(str(v)); r.font.size = Pt(size)
            if header and i == 0:
                r.bold = True; shade(c, "D9E2F3")
            if widths: c.width = Cm(widths[j])
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return t

def code(path, title=None, max_lines=None):
    if title:
        para(title, bold=True, size=10, space_after=2)
    src = open(path, encoding="utf-8").read().rstrip("\n").split("\n")
    if max_lines: src = src[:max_lines]
    t = doc.add_table(rows=1, cols=1); t.style = "Table Grid"
    c = t.cell(0, 0); shade(c, "F4F4F4")
    p = c.paragraphs[0]
    r = p.add_run("\n".join(src)); r.font.name = "Consolas"; r.font.size = Pt(7.5)
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
    p.paragraph_format.space_after = Pt(0)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)

def fig(path, caption, width=17):
    doc.add_picture(path, width=Cm(width))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    para(caption, italic=True, size=9, align="c", space_after=10)

def h(text, lvl=1):
    doc.add_heading(text, level=lvl)

PART_DIR = {"A": "PartA_PE", "B": "PartB_SystolicArray", "C": "PartC_CNN"}
S = lambda f: P("screenshots", PART_DIR[f[0]], f)

# ======================================================================
# Title page
# ======================================================================
for _ in range(4): para("")
para("EE 224 Digital Systems — Course Project", bold=True, size=20, align="c")
para("Semester 1, 2026–2027", size=13, align="c")
para("")
para("Implementing Inference for Convolutional Neural Networks\nthrough Systolic Arrays",
     bold=True, size=16, align="c", color=(0x1F, 0x4E, 0x79))
para("")
para("Group members", bold=True, size=13, align="c")
table([["Name", "Roll number", "Contribution"],
       ["<NAME 1>", "<ROLL 1>", "Verilog coding (PE, systolic array, testbenches)"],
       ["<NAME 2>", "<ROLL 2>", "Python coding (CNN training, quantisation, export)"],
       ["<NAME 3>", "<ROLL 3>", "Presentation and report writing"]],
      widths=[4.5, 3.5, 8.5], size=11)
para("Replace the <NAME>/<ROLL> placeholders above, and put all three names in the PDF file name.",
     italic=True, size=9, align="c", hl=True)
para("")
table([["Item", "Result"],
       ["A) PE behavioural simulation", "PASSED, 0 mismatches vs. reference model"],
       ["B(i) 4x4 · 4x4 on the 4x4 array", "Correct; complete after 10 clock cycles (3N−2)"],
       ["B(ii) 4x8 · 8x4 on the 4x4 array", "Correct; complete after 14 clock cycles (K+2N−2)"],
       ["C(i) CNN on MNIST (Keras)", f"train {hist['final_train_acc']*100:.2f} %, test {hist['final_test_acc']*100:.2f} %"],
       ["C(ii) int8 CNN on the systolic array", f"{sim['accuracy']*100:.0f} % on 100 test samples (10 per digit); "
                                               f"{qi['int8_test_acc']*100:.2f} % int8 model on all 10 000"],
       ["Tools", "Quartus Prime Lite 18.1, ModelSim-Intel FPGA Starter 10.5b, TensorFlow/Keras, Python 3.13"]],
      widths=[6.5, 10.5], size=10)
doc.add_page_break()

# ======================================================================
h("Overview of the design files")
table([["File", "Purpose"],
       ["rtl/pe.v", "Part A – MAC processing element (registered aout, bout, cout)"],
       ["rtl/systolic_array_4x4.v", "Part B – 4x4 array of PEs, structural (generate loops)"],
       ["tb/tb_pe.v", "Part A testbench (self-checking)"],
       ["tb/tb_systolic.v", "Part B testbench, parameter K = 4 (B-i) or K = 8 (B-ii)"],
       ["tb/tb_cnn.v", "Part C(ii) testbench – full int8 CNN inference on the array"],
       ["python/train_cnn.py", "Part C(i) – CNN training and accuracy plots"],
       ["python/quantize_export.py", "Part C(ii) – int8 quantisation, im2col, golden model, hex export"],
       ["python/analyze_sim.py", "Part C(ii) – compares ModelSim results with Python, plots"],
       ["quartus/systolic_cnn.qpf", "Quartus Prime project (Cyclone IV E EP4CE22F17C6)"],
       ["sim/*.do", "ModelSim scripts that reproduce every waveform in this report"]],
      widths=[5.5, 11.5])
para("Data widths used throughout: W = 8 bits (signed two's complement operands ain, bin, aout, bout) "
     "and A = 32 bits (signed accumulator cout). The clock period in simulation is 10 ns.")

# ======================================================================
h("A) Processing Element sub-module")
para("The PE implements the three registered relations required by the problem:")
para("aout(t) = ain(t−1),    bout(t) = bin(t−1),    cout(t) = cout(t−1) + ain(t−1)·bin(t−1)",
     bold=True, align="c")
para("All three outputs are flip-flops (the REG boxes in the given block diagram) updated on the rising "
     "edge of clk. The values of ain and bin present just before the edge are copied to aout and bout, and "
     "their full-precision 16-bit signed product is sign-extended and added to the 32-bit accumulator. "
     "A synchronous, active-high reset clears all three registers; the systolic array uses it to start a new "
     "matrix product. Signed arithmetic is used so that negative CNN weights work directly.")
code(P("rtl", "pe.v"), "Listing A.1 – rtl/pe.v")
h("Testbench and behavioural simulation", 2)
para("tb_pe.v changes the inputs on the falling clock edge, so they are stable from just after one rising edge "
     "until just before the next (the stated assumption). A reference model (exp_a, exp_b, exp_c) is updated on "
     "every rising edge and compared with the DUT half a cycle later; any difference increments 'errors'. The "
     "stimulus covers positive, negative and zero operands, the extreme values −128 and 127, and a reset in the "
     "middle of the run to show that the accumulator clears.")
table([["Clock edge", "ain", "bin", "aout", "bout", "cout (expected)"],
       ["1", "3", "2", "3", "2", "0 + 6 = 6"],
       ["2", "5", "−4", "5", "−4", "6 − 20 = −14"],
       ["3", "−7", "−3", "−7", "−3", "−14 + 21 = 7"],
       ["4", "10", "10", "10", "10", "7 + 100 = 107"],
       ["5", "0", "99", "0", "99", "107"],
       ["6", "127", "127", "127", "127", "107 + 16129 = 16236"],
       ["7", "−128", "127", "−128", "127", "16236 − 16256 = −20"],
       ["8", "−128", "−128", "−128", "−128", "−20 + 16384 = 16364"],
       ["9", "(reset)", "", "0", "0", "0"],
       ["10–13", "1,2,3,4", "1,2,3,4", "1..4", "1..4", "1, 5, 14, 30"]],
      widths=[2.2, 2, 2, 2, 2, 5])
fig(S("A_pe_waveform.png"), "Figure A.1 – ModelSim waveform of the PE. aout/bout follow ain/bin one clock later; "
    "cout accumulates the products and matches the reference model exp_c at every edge; errors stays 0.")
fig(S("A_pe_transcript.png"), "Figure A.2 – ModelSim transcript of tb_pe: every row matches the table above, "
    "'PE TEST PASSED (0 mismatches)'.", width=15)
code(P("tb", "tb_pe.v"), "Listing A.2 – tb/tb_pe.v")
doc.add_page_break()

# ======================================================================
h("B) 4 x 4 Systolic Array")
para("Sixteen PEs are instantiated with two nested generate loops. Row i of matrix A enters at the left "
     "(a_in[i]) and is passed rightwards through the aout→ain links; column j of matrix B enters at the top "
     "(b_in[j]) and is passed downwards through bout→bin. The array is output-stationary: PE(i,j) keeps "
     "C[i][j] = Σk a_ik·b_kj in its cout register, and all 16 accumulators are brought out on the flattened "
     "512-bit c_out bus (Verilog-2001 has no array ports).")
fig(S("B0_architecture.png"), "Figure B.1 – Architecture and input ordering (identical to the figure in the problem).", width=13)
code(P("rtl", "systolic_array_4x4.v"), "Listing B.1 – rtl/systolic_array_4x4.v (structural)")
h("Synthesis in Quartus Prime", 2)
lut = re.search(r"Total logic elements\s*;\s*([^;]+);", flow).group(1).strip()
mul = re.search(r"Embedded Multiplier 9-bit elements\s*;\s*([^;]+);", flow).group(1).strip()
para("The array was also compiled in Quartus Prime Lite 18.1 for a Cyclone IV E EP4CE22F17C6 (DE0-Nano) to confirm "
     "that the structural code is synthesisable. The wide data buses were made virtual pins.")
table([["Resource / timing", "Value"],
       ["Logic elements", lut], ["Registers", "768 (16 PEs × (8+8+32))"],
       ["Embedded 9-bit multipliers", mul + "  (one 8x8 multiplier per PE)"],
       ["Setup slack at 100 MHz (slow 85 °C)", f"{setup_slack:.3f} ns  →  Fmax ≈ {fmax:.0f} MHz"]],
      widths=[7, 9])
fig(S("B0_quartus_compile.png"), "Figure B.2 – Quartus Prime compilation report (full compilation successful).")

h("B(i) 4x4 × 4x4 multiplication", 2)
para("tb_systolic.v (parameter K = 4) feeds the operands with exactly the skew of the figure: during clock cycle "
     "t (t = 0, 1, 2, …) row i receives A[i][t−i] and column j receives B[t−j][j], with zeros outside 0 … K−1. "
     "Inputs change on the falling edge and are sampled by the PEs on the rising edge. After every rising edge "
     "the testbench compares all 16 accumulators with the product computed behaviourally; the first edge at which "
     "they all match is reported as the number of clock cycles needed, and the signal 'done' is raised.")
para("Test matrices: A = [[1,2,3,4],[5,6,7,8],[9,10,11,12],[13,14,15,16]], "
     "B = [[2,0,1,−1],[0,2,−1,0],[1,−1,2,1],[−1,0,1,2]].")
table([["C = A·B", "col 0", "col 1", "col 2", "col 3"],
       ["row 0", "1", "1", "9", "10"], ["row 1", "9", "5", "21", "18"],
       ["row 2", "17", "9", "33", "26"], ["row 3", "25", "13", "45", "34"]], widths=[3, 2.5, 2.5, 2.5, 2.5])
fig(S("B1_systolic_4x4_waveform.png"), "Figure B.3 – 4x4 × 4x4 on the systolic array. a_row*/b_col* show the skewed "
    "input wavefronts; c00 is final after edge 4 and c33 after edge 10, where 'done' goes high.")
fig(S("B1_systolic_4x4_transcript.png"), "Figure B.4 – Transcript: result equals the expected product; "
    "'Product complete after 10 clock cycles'.", width=15)
para("**Minimum number of clock cycles.** The operands a_ik and b_kj meet in PE(i,j) during cycle i + j + k "
     "(row skew i, column skew j, k-th element of the stream, plus j hops to the right and i hops down that "
     "cancel against the skew of the other operand). The last product, a33·b33 in PE(3,3), is therefore "
     "accumulated in cycle 3 + 3 + 3 = 9, i.e. on the 10th rising clock edge after the first operands are "
     "applied. In general an N×N array multiplying N×K by K×N matrices needs K + 2(N−1) = K + 2N − 2 cycles; "
     "for K = N = 4 this is 3N − 2 = **10 clock cycles**, confirmed by the simulation (edge_cnt = 10 when done "
     "rises). (One extra clock for the initial reset is not counted.)")

h("B(ii) 4x8 × 8x4 multiplication on the same array", 2)
para("Because the array is output-stationary, the inner dimension does not have to equal 4: each PE just keeps "
     "accumulating for as long as data arrives. The same testbench with K = 8 streams the 8 elements of every "
     "row of A (4x8) and every column of B (8x4), with the same skew. No hardware change is needed.")
table([["C = A·B", "col 0", "col 1", "col 2", "col 3"],
       ["row 0", "26", "8", "81", "11"], ["row 1", "−32", "−36", "−27", "60"],
       ["row 2", "−5", "5", "−50", "−27"], ["row 3", "5", "−5", "63", "−12"]], widths=[3, 2.5, 2.5, 2.5, 2.5])
fig(S("B2_systolic_4x8_waveform.png"), "Figure B.5 – 4x8 × 8x4 on the 4x4 array. Each input stream is now 8 "
    "values long; 'done' rises at edge 14.")
fig(S("B2_systolic_4x8_transcript.png"), "Figure B.6 – Transcript of the 4x8 × 8x4 run with the A and B matrices, "
    "the result and 'Product complete after 14 clock cycles'.", width=15)
para("**Minimum number of clock cycles** = K + 2N − 2 = 8 + 6 = **14 clock cycles**, as measured. "
     "Doubling K adds only 4 cycles, because the 2N − 2 = 6 cycles of pipeline fill/drain are paid once.")
code(P("tb", "tb_systolic.v"), "Listing B.2 – tb/tb_systolic.v (K = 4 for B-i, K = 8 for B-ii, set with vsim -GK=…)")
doc.add_page_break()

# ======================================================================
h("C) CNN for MNIST and its inference on the systolic array")
h("C(i) Training the CNN", 2)
para("The CNN of the problem statement was implemented unchanged in Keras (TensorFlow 2.21) and trained on the "
     "60 000 MNIST training images, with the 10 000 test images (never used for training) evaluated after every "
     "epoch. Pixels were scaled to [0, 1]. Optimiser Adam (learning rate 0.001), categorical cross-entropy loss, "
     "batch size 128, 10 epochs.")
table([["Layer", "Output shape", "Parameters"],
       ["Input", "28×28×1", "0"], ["conv1: Conv2D 5 × (3×3), ReLU", "26×26×5", "50"],
       ["pool1: MaxPool 2×2", "13×13×5", "0"], ["conv2: Conv2D 10 × (3×3×5), ReLU", "11×11×10", "460"],
       ["pool2: MaxPool 2×2", "5×5×10", "0"], ["Flatten + Dropout(0.45)", "250", "0"],
       ["dense1: Dense 128, ReLU", "128", "32 128"], ["dense2: Dense 10, softmax", "10", "1 290"],
       ["Total", "", "33 928"]], widths=[7.5, 4, 3])
ep_rows = [["Epoch", "Train acc. (%)", "Test acc. (%)", "Train loss", "Test loss"]]
for e in range(len(hist["accuracy"])):
    ep_rows.append([e + 1, f"{hist['accuracy'][e]*100:.2f}", f"{hist['val_accuracy'][e]*100:.2f}",
                    f"{hist['loss'][e]:.4f}", f"{hist['val_loss'][e]:.4f}"])
table(ep_rows, widths=[2, 3.2, 3.2, 3, 3])
fig(S("C1_accuracy_vs_epoch.png"), "Figure C.1 – Train accuracy vs epoch and test accuracy vs epoch.")
fig(S("C1_loss_vs_epoch.png"), "Figure C.2 – Loss vs epoch.", width=11)
para(f"Final accuracy after training: **train {hist['final_train_acc']*100:.2f} %, test "
     f"{hist['final_test_acc']*100:.2f} %** (both well above the required 80 %). The per-epoch train accuracy in "
     "the plot is lower than the final value because it is measured with dropout active during training.")

h("C(ii) Integer inference on the systolic array", 2)
para("**Weight extraction and integer format.** The kernels of conv1 and conv2 and the weights of both dense "
     "layers were extracted with get_weights() and quantised symmetrically per tensor to signed 8-bit integers "
     "(w_q = round(w / s_w), s_w = max|w| / 127), so that they fit the 8-bit bin/bout path of the PE. Input pixels "
     "are mapped to 0…127 (s_x = 1/127). Biases are converted to 32-bit integers in the accumulator's scale "
     "(b_q = round(b / (s_in·s_w))) and added to cout by the testbench. After each ReLU layer the 32-bit result is "
     "brought back to an 8-bit activation with a fixed-point multiplier: a_q = clamp((acc·M + 2^23) >> 24, 0, 127), "
     "where M = round(s_in·s_w / s_out · 2^24); the clamp at 0 is the ReLU. Activation scales s_out were calibrated "
     "on 2000 training images (99.99th percentile).")
table([["Quantity", "conv1", "conv2", "dense1", "dense2"],
       ["Weight matrix fed to bin", "9×5", "45×10", "250×128", "128×10"],
       ["Weight scale s_w", *[f"{v:.5f}" for v in qi["s_w"]]],
       ["Max |bias_q| (int32)", *qi["b_range"]],
       ["Requant multiplier M (shift 24)", qi["M"][0], qi["M"][1], qi["M"][2], "– (argmax)"]],
      widths=[5.5, 2.8, 2.8, 2.8, 2.8])
para("**Breaking the CNN into matrix multiplications (im2col).** The CIFAR-10 scheme of the problem was adapted "
     "to one grayscale channel and 2-D kernels: every 3×3 slice of the 28×28 image (stride 1) becomes one row of "
     "9 values, giving a 676×9 matrix that is multiplied by the 9×5 matrix of the five conv1 kernels. For conv2 "
     "the input has 5 channels, so each slice is 3×3×5 = 45 values (121×45 by 45×10). The dense layers are already "
     "vector–matrix products. Feature maps are stored in (row, column, channel) order, so the flattened pool2 output "
     "matches the Keras Flatten order.")
fig(S("C2_im2col_mapping.png"), "Figure C.3 – Lowering the MNIST convolutions to matrix multiplications.")
para("**Execution on the array.** tb_cnn.v cuts every product into 4×4 output tiles. For each tile, four rows "
     "of the im2col / activation matrix are streamed into a_in (ain) and four columns of the weight matrix into "
     "b_in (bin), with the same skew as in Part B. After K + 6 clocks the 16 PE accumulators hold the tile, which "
     "is read out and checked against a behavioural product; a one-clock synchronous reset then clears the array. "
     "Bias, ReLU/requantisation, 2×2 max pooling, im2col re-arrangement and the final argmax are done in the "
     "testbench using exactly the integer arithmetic of the Python model (quantize_export.py), so the results can "
     "be compared bit for bit.")
table([["Layer", "Matrix product", "4×4 tiles", "Clocks per tile", "Clocks per image"],
       ["conv1", "[676×9]·[9×5]", "169×2 = 338", "9+6+1 = 16", lc[0]],
       ["conv2", "[121×45]·[45×10]", "31×3 = 93", "45+6+1 = 52", lc[1]],
       ["dense1", "[1×250]·[250×128]", "1×32 = 32", "250+6+1 = 257", lc[2]],
       ["dense2", "[1×128]·[128×10]", "1×3 = 3", "128+6+1 = 135", lc[3]],
       ["Total", "", "466", "", f"{per_img}"]], widths=[2, 4.2, 3, 3.3, 3.5])
fig(S("C2_cnn_tiles_waveform.png"), "Figure C.4 – Two consecutive conv1 tiles of test image 0 (a '0'). a_row0–3 "
    "carry the 9 pixels of four neighbouring 3×3 image slices, b_col0–3 the 9 weights of kernels 0–3, the "
    "accumulators build up the convolution outputs, tile_done marks the read-out and the following reset; "
    "tile_errors stays 0. The next tile (97) multiplies the same slices by kernel 4.")
fig(S("C2_cnn_100images_transcript.png"), "Figure C.5 – End of the ModelSim run over the 100 test images: per-class "
    "accuracy, 46 600 tiles with 0 mismatches, agreement with the Python int8 model 100/100, final accuracy.", width=15)
fig(S("C2_predictions_grid.png"), "Figure C.6 – The 100 test samples (10 of each digit) with the class predicted "
    "by the systolic-array simulation.", width=15)
fig(S("C2_confusion_matrix.png"), "Figure C.7 – Confusion matrix of the systolic-array predictions.", width=9)
para("**Results.**")
bullet(f"Matrix multiplications are correct: {tiles} 4×4 tiles were executed on the array and **all** of them "
       "matched the behavioural reference product (tile mismatches = 0).")
bullet("The 10 output logits of every image from the simulation are **bit-exact** with the Python integer model "
       f"(logits_bit_exact = {sim['logits_bit_exact']}).")
bullet(f"**Final test accuracy from the behavioural simulation: {int(sim['accuracy']*100)} / 100 = "
       f"{sim['accuracy']*100:.0f} %** on 100 MNIST test images, 10 per digit (the first ten test images of each class).")
bullet(f"Quantisation costs almost nothing: on all 10 000 test images the int8 model reaches "
       f"{qi['int8_test_acc']*100:.2f} % vs {qi['float_test_acc']*100:.2f} % in floating point.")
bullet(f"Simulated cost: {per_img} clock cycles per image ({total_cycles} cycles for 100 images), i.e. "
       f"{per_img*10/1000:.1f} µs per image at 100 MHz. dense1 dominates because with a single image only one of the "
       "four array rows is busy; processing four images together in the dense layers would use all rows.")
code(P("tb", "tb_cnn.v"), "Listing C.1 – tb/tb_cnn.v")
doc.add_page_break()

h("Appendix – Python code")
code(P("python", "train_cnn.py"), "Listing D.1 – python/train_cnn.py (Part C-i)")
code(P("python", "quantize_export.py"), "Listing D.2 – python/quantize_export.py (Part C-ii)")
code(P("python", "analyze_sim.py"), "Listing D.3 – python/analyze_sim.py (Part C-ii)")
h("Appendix – Reproducing the results")
for s in ["Quartus project: quartus/systolic_cnn.qpf (re-create with  quartus_sh -t create_project.tcl).",
          "ModelSim: in the sim folder run  do wave_pe.do,  do wave_sys4.do,  do wave_sys8.do,  "
          "do wave_cnn_tile.do  or  do wave_cnn_full.do.",
          "Python: python train_cnn.py → python quantize_export.py → (ModelSim tb_cnn) → python analyze_sim.py.",
          "All screenshots can be regenerated automatically with sim/make_shots.ps1."]:
    bullet(s)

out = P("report", "EE224_CourseProject_Report.docx")
doc.save(out)
print("saved", out)
