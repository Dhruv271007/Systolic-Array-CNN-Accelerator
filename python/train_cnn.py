"""
EE 224 Course Project - Part C(i)
Train the CNN from the problem statement on MNIST (60k train / 10k test) and
plot train-accuracy vs epoch and test-accuracy vs epoch.

Outputs (in ../data and ../screenshots):
    cnn_mnist.keras            trained model
    history.json               per-epoch accuracies / losses
    C1_accuracy_vs_epoch.png   train & test accuracy plots
    C1_loss_vs_epoch.png       train & test loss plots
    C1_model_summary.txt       model.summary() text
"""
import json, os
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import keras
from keras import layers, models, optimizers

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
SHOTS = os.path.join(HERE, "..", "screenshots", "PartC_CNN")
os.makedirs(SHOTS, exist_ok=True)
EPOCHS = 10
keras.utils.set_random_seed(224)

# ---------------- data ----------------------------------------------------
(x_train, y_train), (x_test, y_test) = keras.datasets.mnist.load_data()
x_train = (x_train.astype("float32") / 255.0)[..., None]   # (60000,28,28,1)
x_test = (x_test.astype("float32") / 255.0)[..., None]     # (10000,28,28,1)
y_train_oh = keras.utils.to_categorical(y_train, 10)
y_test_oh = keras.utils.to_categorical(y_test, 10)
print("train:", x_train.shape, " test:", x_test.shape)

# ---------------- CNN 1 design (exactly as in the problem statement) -------
inputs = layers.Input(shape=(28, 28, 1))
x1 = layers.Conv2D(5, kernel_size=(3, 3), activation="relu", name="conv1")(inputs)
x2 = layers.MaxPooling2D(pool_size=(2, 2), name="pool1")(x1)
x3 = layers.Conv2D(10, (3, 3), activation="relu", name="conv2")(x2)
x4 = layers.MaxPooling2D(pool_size=(2, 2), name="pool2")(x3)
x5 = layers.Flatten(name="flat")(x4)
x6 = layers.Dropout(0.45, name="drop")(x5)
x7 = layers.Dense(128, activation="relu", name="dense1")(x6)
outputs = layers.Dense(10, activation="softmax", name="dense2")(x7)
CNN1 = models.Model(inputs=inputs, outputs=outputs)

lines = []
CNN1.summary(print_fn=lambda s, **k: lines.append(s))
summary = "\n".join(lines)
print(summary)
with open(os.path.join(DATA, "C1_model_summary.txt"), "w", encoding="utf-8") as f:
    f.write(summary)

# ---------------- training ------------------------------------------------
adam = optimizers.Adam(learning_rate=0.001)
CNN1.compile(loss=keras.losses.categorical_crossentropy, optimizer=adam,
             metrics=["accuracy"])
hist = CNN1.fit(x_train, y_train_oh, batch_size=128, epochs=EPOCHS,
                validation_data=(x_test, y_test_oh), verbose=2)

h = {k: [float(v) for v in vals] for k, vals in hist.history.items()}
train_loss, train_acc = CNN1.evaluate(x_train, y_train_oh, verbose=0)
test_loss, test_acc = CNN1.evaluate(x_test, y_test_oh, verbose=0)
h["final_train_acc"] = float(train_acc)
h["final_test_acc"] = float(test_acc)
print(f"FINAL  train acc = {train_acc*100:.2f} %   test acc = {test_acc*100:.2f} %")
with open(os.path.join(DATA, "history.json"), "w") as f:
    json.dump(h, f, indent=2)
CNN1.save(os.path.join(DATA, "cnn_mnist.keras"))

# ---------------- plots ----------------------------------------------------
ep = np.arange(1, EPOCHS + 1)
fig, ax = plt.subplots(1, 2, figsize=(11, 4))
ax[0].plot(ep, np.array(h["accuracy"]) * 100, "o-", color="tab:blue")
ax[0].set_title("Train accuracy vs epoch"); ax[0].set_xlabel("Epoch")
ax[0].set_ylabel("Accuracy (%)"); ax[0].grid(alpha=.3); ax[0].set_xticks(ep)
ax[1].plot(ep, np.array(h["val_accuracy"]) * 100, "s-", color="tab:orange")
ax[1].set_title("Test accuracy vs epoch"); ax[1].set_xlabel("Epoch")
ax[1].set_ylabel("Accuracy (%)"); ax[1].grid(alpha=.3); ax[1].set_xticks(ep)
for a, key in zip(ax, ["accuracy", "val_accuracy"]):
    v = h[key][-1] * 100
    a.annotate(f"{v:.2f} %", (EPOCHS, v), textcoords="offset points",
               xytext=(-30, -18))
fig.suptitle("CNN 1 on MNIST (60k train / 10k test)")
fig.tight_layout()
fig.savefig(os.path.join(SHOTS, "C1_accuracy_vs_epoch.png"), dpi=150)

fig, ax = plt.subplots(figsize=(6, 4))
ax.plot(ep, h["loss"], "o-", label="train loss")
ax.plot(ep, h["val_loss"], "s-", label="test loss")
ax.set_xlabel("Epoch"); ax.set_ylabel("Categorical cross-entropy")
ax.set_title("Loss vs epoch"); ax.grid(alpha=.3); ax.legend(); ax.set_xticks(ep)
fig.tight_layout()
fig.savefig(os.path.join(SHOTS, "C1_loss_vs_epoch.png"), dpi=150)
print("saved plots")
