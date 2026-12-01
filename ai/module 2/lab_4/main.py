from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

folder = Path(__file__).parent
df = pd.read_csv(folder / "WineDataset.csv")
cols = [c for c in df.columns if c != "Wine"]

# 1. Анализ датасета
print("Размер:", df.shape)
print("Первые строки:")
print(df.head().to_string(index=False))
print("Пропуски:")
print(df.isna().sum().to_string())
print("Классы:")
print(df["Wine"].value_counts().sort_index().to_string())

# 2. Статистика и простые графики
stats = df[cols].describe(percentiles=[.10, .25, .50, .75, .90]).T
print(stats.round(2).to_string())
stats.to_csv(folder / "statistics.csv", encoding="utf-8-sig")
fig, ax = plt.subplots(figsize=(13, 5))
ax.axis("off")
tab = ax.table(cellText=stats.round(2).values, rowLabels=stats.index,
               colLabels=stats.columns, loc="center", cellLoc="center")
tab.auto_set_font_size(False)
tab.set_fontsize(7)
tab.scale(1, 1.4)
ax.set_title("Описательная статистика")
fig.savefig(folder / "01_statistics.png", dpi=150, bbox_inches="tight")
plt.close(fig)

counts = df["Wine"].value_counts().sort_index()
fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(counts.index.astype(str), counts.values)
ax.set(title="Количество вин по классам", xlabel="Класс", ylabel="Количество")
for i, value in enumerate(counts.values):
    ax.text(i, value + 1, str(value), ha="center")
fig.tight_layout()
fig.savefig(folder / "02_classes.png", dpi=150)
plt.close(fig)

low = df[cols].min()
size = (df[cols].max() - low).replace(0, 1)
view = (df[cols] - low) / size
fig, ax = plt.subplots(figsize=(12, 5))
view.boxplot(ax=ax, rot=65)
ax.set(title="Распределение признаков", ylabel="Значение от 0 до 1")
fig.tight_layout()
fig.savefig(folder / "03_boxplots.png", dpi=150)
plt.close(fig)

# 3. Десять 3D-графиков с разными тройками признаков
sets = [
    ("Alcohol", "Flavanoids", "Color intensity"),
    ("Alcohol", "Malic Acid", "Proline"),
    ("Total phenols", "Flavanoids", "Proanthocyanins"),
    ("Magnesium", "Ash", "Alcalinity of ash"),
    ("Hue", "Color intensity", "OD280/OD315 of diluted wines"),
    ("Proline", "Nonflavanoid phenols", "Total phenols"),
    ("Alcohol", "Hue", "Magnesium"),
    ("Malic Acid", "Flavanoids", "Hue"),
    ("Ash", "Color intensity", "Proline"),
    ("Alcalinity of ash", "Proanthocyanins", "OD280/OD315 of diluted wines"),
]
fig = plt.figure(figsize=(18, 30), layout="constrained")
for i, (a, b, c) in enumerate(sets):
    ax = fig.add_subplot(5, 2, i + 1, projection="3d")
    for cl in sorted(df["Wine"].unique()):
        part = df[df["Wine"] == cl]
        ax.scatter(part[a], part[b], part[c], label=f"Класс {cl}", s=16)
    ax.set_xlabel(a, fontsize=8)
    ax.set_ylabel(b, fontsize=8)
    ax.set_zlabel(c, fontsize=8)
    ax.tick_params(labelsize=7)
    ax.legend(fontsize=7)
fig.savefig(folder / "04_features_3d.png", dpi=150)
plt.close(fig)

# 4. Обработка данных и разделение 80/20
# В этом файле признаков-строк и пропусков нет, но код умеет их обработать.
df = df.dropna(subset=["Wine"]).copy()
ids = np.random.default_rng(42).permutation(len(df))
n = int(len(df) * .8)
train = df.iloc[ids[:n]].copy()
test = df.iloc[ids[n:]].copy()
cat = train[cols].select_dtypes(exclude="number").columns.tolist()
for col in cat:
    mode = train[col].mode()
    value = mode.iloc[0] if len(mode) else "unknown"
    train[col] = train[col].fillna(value)
    test[col] = test[col].fillna(value)
x = pd.get_dummies(train[cols], columns=cat, dtype=float)
t = pd.get_dummies(test[cols], columns=cat, dtype=float)
t = t.reindex(columns=x.columns, fill_value=0)
med = x.median().fillna(0)
x = x.fillna(med)
t = t.fillna(med)
mean = x.mean()
std = x.std(ddof=0).replace(0, 1)
x = (x - mean) / std
t = (t - mean) / std
y = train["Wine"].to_numpy()
real = test["Wine"].to_numpy()
classes = sorted(df["Wine"].unique())
print("Обучение:", len(train), "Тест:", len(test))

# 5. Свой метод k-ближайших соседей
def knn(x, y, t, k):
    answer = []
    for row in t:
        dist = np.sqrt(((x - row) ** 2).sum(axis=1))
        near = np.argsort(dist)[:k]
        labels, counts = np.unique(y[near], return_counts=True)
        answer.append(labels[np.argmax(counts)])
    return np.array(answer)

def confusion(real, pred):
    matrix = np.zeros((len(classes), len(classes)), dtype=int)
    for a, b in zip(real, pred):
        matrix[classes.index(a), classes.index(b)] += 1
    return matrix

# 6. Две модели по пять признаков
random_cols = np.random.default_rng(42).choice(cols, 5, replace=False).tolist()
fixed_cols = ["Alcohol", "Flavanoids", "Color intensity",
              "OD280/OD315 of diluted wines", "Proline"]
models = {"Случайные": random_cols, "Фиксированные": fixed_cols}
ks = [1, 3, 5, 7, 9, 11, 15]
rows = []
matrices = {}
for name, selected in models.items():
    print("Модель:", name, "Признаки:", selected)
    a = x[selected].to_numpy()
    b = t[selected].to_numpy()
    for k in ks:
        pred = knn(a, y, b, k)
        accuracy = (pred == real).mean()
        matrix = confusion(real, pred)
        precision = []
        recall = []
        for i in range(len(classes)):
            tp = matrix[i, i]
            precision.append(tp / matrix[:, i].sum() if matrix[:, i].sum() else 0)
            recall.append(tp / matrix[i, :].sum() if matrix[i, :].sum() else 0)
        rows.append({"model": name, "k": k, "accuracy": accuracy,
                     "precision": np.mean(precision), "recall": np.mean(recall)})
        matrices[name, k] = matrix
        print(f"k={k}, accuracy={accuracy:.3f}")
        details = pd.DataFrame({
            "Класс": classes,
            "Precision": precision,
            "Recall": recall,
        })
        details.loc[len(details)] = ["Среднее", np.mean(precision), np.mean(recall)]
        print("Precision и recall по классам:")
        print(details.to_string(index=False, float_format=lambda value: f"{value:.3f}"))
        print("Матрица ошибок (строки — настоящие классы, столбцы — прогноз):")
        print(pd.DataFrame(matrices[name, k], index=classes, columns=classes).to_string())

results = pd.DataFrame(rows)
results.to_csv(folder / "results.csv", index=False, encoding="utf-8-sig")

# Пример ответов алгоритма при k=5
sample = pd.DataFrame({"Настоящий класс": real})
for name, selected in models.items():
    sample[name] = knn(x[selected].to_numpy(), y, t[selected].to_numpy(), 5)
print("Пример предсказаний для первых пяти тестовых вин:")
print(sample.head().to_string(index=False))
sample.to_csv(folder / "predictions.csv", index=False, encoding="utf-8-sig")

# 7. Точность при разных k
fig, ax = plt.subplots(figsize=(7, 4))
for name in models:
    part = results[results["model"] == name]
    ax.plot(part["k"], part["accuracy"], marker="o", label=name)
ax.set(title="Точность двух моделей", xlabel="Число соседей k", ylabel="Accuracy")
ax.set_xticks(ks)
ax.set_ylim(0, 1.05)
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(folder / "05_accuracy.png", dpi=150)
plt.close(fig)

# 8. Матрицы ошибок для каждой модели и каждого k
fig, axes = plt.subplots(2, len(ks), figsize=(18, 6), constrained_layout=True)
for i, name in enumerate(models):
    for j, k in enumerate(ks):
        matrix = matrices[name, k]
        ax = axes[i, j]
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=18)
        ax.set_title(f"{name}, k={k}", fontsize=9)
        ax.set_xticks(range(len(classes)), classes)
        ax.set_yticks(range(len(classes)), classes)
        for r in range(len(classes)):
            for c in range(len(classes)):
                ax.text(c, r, str(matrix[r, c]), ha="center", va="center")
        if j == 0:
            ax.set_ylabel("Истинный класс")
        if i == 1:
            ax.set_xlabel("Прогноз")
fig.savefig(folder / "06_confusion_matrices.png", dpi=150)
plt.close(fig)

print("Итоговая таблица:")
print(results.pivot(index="k", columns="model", values="accuracy").round(3))

# Сохраняем все числовые результаты в одном текстовом файле.
with open(folder / "data_for_report.txt", "w", encoding="utf-8") as file:
    file.write(f"Размер датасета: {df.shape[0]} строк, {len(cols)} признаков\n")
    file.write("Пропуски:\n" + df.isna().sum().to_string() + "\n")
    file.write("Количество по классам:\n" + counts.to_string() + "\n\n")
    file.write("Описательная статистика:\n" + stats.round(2).to_string() + "\n\n")
    file.write(f"Обучение: {len(train)} строк, тест: {len(test)} строк\n\n")
    for name, selected in models.items():
        file.write(f"{name}: {', '.join(selected)}\n")
        for k in ks:
            value = results[(results["model"] == name) & (results["k"] == k)]["accuracy"].iloc[0]
            file.write(f"k={k}, accuracy={value:.3f}\n")
            row = results[(results["model"] == name) & (results["k"] == k)].iloc[0]
            file.write(f"Средняя precision={row['precision']:.3f}, средняя recall={row['recall']:.3f}\n")
            matrix = matrices[name, k]
            for i, cl in enumerate(classes):
                tp = matrix[i, i]
                pr = tp / matrix[:, i].sum() if matrix[:, i].sum() else 0
                rc = tp / matrix[i, :].sum() if matrix[i, :].sum() else 0
                file.write(f"Класс {cl}: precision={pr:.3f}, recall={rc:.3f}\n")
            file.write(pd.DataFrame(matrix, index=classes,
                                    columns=classes).to_string() + "\n")
        file.write("\n")
    file.write("Итоговая таблица точности:\n")
    file.write(results.pivot(index="k", columns="model",
                             values="accuracy").round(3).to_string() + "\n")
    file.write("\nПример предсказаний при k=5:\n")
    file.write(sample.head().to_string(index=False) + "\n")
