import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

# 0. ЗАГРУЗКА ДАТАСЕТА И ПУТИ

# Путь к файлу с учетом твоей структуры папок на Mac
file_path = os.path.expanduser('~/Documents/ITMO/СИИ/Модуль 2/3/california_housing.csv')
df = pd.read_csv(file_path)

# 1. СТАТИСТИКА И EDA (ПЕРВИЧНЫЙ АНАЛИЗ)

print("1: Описательная статистика ")
stats = pd.DataFrame({
    'count': df.count(),
    'mean': df.mean(),
    'std': df.std(ddof=1),
    'min': df.min(),
    '5%': df.quantile(0.05),
    '25%': df.quantile(0.25),
    '50% (median)': df.quantile(0.50),
    '75%': df.quantile(0.75),
    '95%': df.quantile(0.95),
    'max': df.max(),
    'missing': df.isnull().sum()
})
print(stats.round(3))


# 2. ПРЕДОБРАБОТКА И РАЗБИЕНИЕ ДАННЫХ

print("\n  2: Предобработка и сплит 80/20 ")
np.random.seed(42)
indices = np.random.permutation(len(df))
train_size = int(0.8 * len(df))

train_df = df.iloc[indices[:train_size]].copy()
test_df = df.iloc[indices[train_size:]].copy()

print(f"Размер train: {len(train_df)} строк | Размер test: {len(test_df)} строк")

features_all = [
    'longitude', 'latitude', 'housing_median_age', 'total_rooms', 
    'total_bedrooms', 'population', 'households', 'median_income'
]
target = 'median_house_value'

X_train_raw = train_df[features_all].values
y_train = train_df[target].values
X_test_raw = test_df[features_all].values
y_test = test_df[target].values

# Z-score нормализация (fit строго по train!)
mean_train = np.mean(X_train_raw, axis=0)
std_train = np.std(X_train_raw, axis=0, ddof=1)

X_train_scaled = (X_train_raw - mean_train) / std_train
X_test_scaled = (X_test_raw - mean_train) / std_train


# 3. РЕАЛИЗАЦИЯ МНК И ОБУЧЕНИЕ МОДЕЛЕЙ

print("\n  3 & 4: Обучение МНК и оценка моделей ")

def fit_ols(X, y):
    X_b = np.column_stack([np.ones(len(X)), X])
    theta = np.linalg.pinv(X_b.T @ X_b) @ X_b.T @ y
    return theta

def predict_ols(X, theta):
    X_b = np.column_stack([np.ones(len(X)), X])
    return X_b @ theta

def r2_score_manual(y_true, y_pred):
    ss_res = np.sum((y_true - y_pred) ** 2)
    ss_tot = np.sum((y_true - np.mean(y_true)) ** 2)
    return 1 - (ss_res / ss_tot)

def rmse_score_manual(y_true, y_pred):
    return np.sqrt(np.mean((y_true - y_pred) ** 2))

models_config = {
    '1. income': ['median_income'],
    '2. income_location_age': ['median_income', 'longitude', 'latitude', 'housing_median_age'],
    '3. all_features': features_all
}

results = {}
for model_name, cols in models_config.items():
    # Индексы признаков для масштабированных данных
    col_indices = [features_all.index(c) for c in cols]
    X_tr = X_train_scaled[:, col_indices]
    X_te = X_test_scaled[:, col_indices]
    
    theta = fit_ols(X_tr, y_train)
    pred_tr = predict_ols(X_tr, theta)
    pred_te = predict_ols(X_te, theta)
    
    results[model_name] = {
        'theta': theta,
        'pred_test': pred_te,
        'r2_train': r2_score_manual(y_train, pred_tr),
        'r2_test': r2_score_manual(y_test, pred_te),
        'rmse_test': rmse_score_manual(y_test, pred_te)
    }
    
    print(f"Модель: {model_name}")
    print(f"  R² (train): {results[model_name]['r2_train']:.4f} | R² (test): {results[model_name]['r2_test']:.4f} | RMSE (test): {results[model_name]['rmse_test']:.2f}\n")


# 4. ПОСТОРОЕНИЕ И СРАВНЕНИЕ МОДЕЛЕЙ

summary_df = pd.DataFrame([
    {
        'Model': name, 
        'Features Count': len(models_config[name]),
        'R2 Train': round(res['r2_train'], 4),
        'R2 Test': round(res['r2_test'], 4),
        'RMSE Test ($)': round(res['rmse_test'], 2)
    }
    for name, res in results.items()
])
print(summary_df.to_string(index=False))


# 5. СИНТЕТИЧЕСКИЙ ПРИЗНАК

print("Синтетические признаки ")
train_b = train_df.copy()
test_b = test_df.copy()

for d in [train_b, test_b]:
    d['rooms_per_household'] = d['total_rooms'] / d['households']
    d['bedrooms_per_room'] = d['total_bedrooms'] / d['total_rooms']

bonus_features = features_all + ['rooms_per_household', 'bedrooms_per_room']
X_tr_b_raw = train_b[bonus_features].values
X_te_b_raw = test_b[bonus_features].values

mean_b = np.mean(X_tr_b_raw, axis=0)
std_b = np.std(X_tr_b_raw, axis=0, ddof=1)

X_tr_b_scaled = (X_tr_b_raw - mean_b) / std_b
X_te_b_scaled = (X_te_b_raw - mean_b) / std_b

theta_bonus = fit_ols(X_tr_b_scaled, y_train)
pred_bonus = predict_ols(X_te_b_scaled, theta_bonus)
r2_b = r2_score_manual(y_test, pred_bonus)
rmse_b = rmse_score_manual(y_test, pred_bonus)

print(f"Модель с синтетическими признаками:")
print(f"  - R² (test): {r2_b:.4f}")
print(f"  - RMSE (test): {rmse_b:.2f}\n")

# 6. ГЕНЕРАЦИЯ И ВИЗУАЛИЗАЦИЯ ГРАФИКОВ

#0. Анализ датасета
stats_table_df = pd.DataFrame({
    'Признак': df.columns,
    'Количество': [f"{int(df[c].count()):,}" for c in df.columns],
    'Среднее': [f"{df[c].mean():,.3f}" for c in df.columns],
    'Станд. откл.': [f"{df[c].std(ddof=1):,.3f}" for c in df.columns],
    'Минимум': [f"{df[c].min():,.3f}" for c in df.columns],
    '5%': [f"{df[c].quantile(0.05):,.3f}" for c in df.columns],
    '25%': [f"{df[c].quantile(0.25):,.3f}" for c in df.columns],
    '50%': [f"{df[c].quantile(0.50):,.3f}" for c in df.columns],
    '75%': [f"{df[c].quantile(0.75):,.3f}" for c in df.columns],
    '95%': [f"{df[c].quantile(0.95):,.3f}" for c in df.columns],
    'Максимум': [f"{df[c].max():,.3f}" for c in df.columns],
    'Пропуски': [f"{int(df[c].isnull().sum())}" for c in df.columns]
})

fig, ax = plt.subplots(figsize=(16, 4.5))
ax.axis('off')
ax.set_title(
    f'California Housing: описательная статистика ({len(df):,} строк)',
    fontsize=14, pad=12, fontweight='bold'
)

table = ax.table(
    cellText=stats_table_df.values,
    colLabels=stats_table_df.columns,
    loc='center',
    cellLoc='right',
    colWidths=[0.15, 0.075, 0.085, 0.085, 0.085, 0.075, 0.08, 0.08, 0.08, 0.085, 0.085, 0.06]
)

table.auto_set_font_size(False)
table.set_fontsize(8.5)
table.scale(1, 1.6)

for (row, col), cell in table.get_celld().items():
    cell.set_edgecolor('#ffffff')
    cell.set_linewidth(1)
    if row == 0:
        cell.set_facecolor('#234563')
        cell.get_text().set_color('white')
        cell.get_text().set_weight('bold')
        cell.get_text().set_horizontalalignment('center')
    else:
        cell.set_facecolor('#eef3f8' if row % 2 == 1 else '#f8fafc')
        if col == 0:
            cell.get_text().set_horizontalalignment('left')

plt.tight_layout()
plt.savefig('descriptive_stats_table.png', dpi=200, bbox_inches='tight')
plt.close()

# 1. Гистограммы распределений
df.hist(bins=30, figsize=(12, 10), edgecolor='black')
plt.suptitle('Гистограммы распределения признаков', fontsize=16)
plt.tight_layout()
plt.savefig('distributions.png', dpi=150)
plt.close()

# 2. Матрица корреляций
plt.figure(figsize=(10, 8))
sns.heatmap(df.corr(), annot=True, fmt='.2f', cmap='coolwarm', center=0, square=True)
plt.title('Матрица корреляций', fontsize=14)
plt.tight_layout()
plt.savefig('correlation_heatmap.png', dpi=150)
plt.close()

# 3. Географическая карта цен
plt.figure(figsize=(9, 6))
sc = plt.scatter(df['longitude'], df['latitude'], c=df['median_house_value'], 
                 cmap='viridis', alpha=0.5, s=df['population']/100)
plt.colorbar(sc, label='Стоимость дома ($)')
plt.xlabel('Longitude')
plt.ylabel('Latitude')
plt.title('Географическое распределение цен в Калифорнии')
plt.tight_layout()
plt.savefig('geo_map.png', dpi=150)
plt.close()

# 4. Факт vs Прогноз для 3 моделей
fig, axes = plt.subplots(1, 3, figsize=(16, 5), sharey=True)
colors = ['#e76f51', '#2a9d8f', '#264653']
for idx, (name, res) in enumerate(results.items()):
    ax = axes[idx]
    ax.scatter(y_test, res['pred_test'], alpha=0.25, s=12, color=colors[idx])
    ax.plot([0, 500000], [0, 500000], 'r--', lw=2)
    ax.set_title(f"{name}\nR² = {res['r2_test']:.4f}", fontsize=11)
    ax.set_xlabel('Фактическая цена ($)')
    if idx == 0:
        ax.set_ylabel('Предсказанная цена ($)')
    ax.grid(True, alpha=0.3)
plt.suptitle('Сравнение моделей: Факт vs Прогноз', fontsize=14)
plt.tight_layout()
plt.savefig('actual_vs_predicted.png', dpi=150)
plt.close()

# 5. Анализ остатков (для all_features)
residuals = y_test - results['3. all_features']['pred_test']
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
axes[0].scatter(results['3. all_features']['pred_test'], residuals, alpha=0.25, s=12, color='#457b9d')
axes[0].axhline(0, color='red', linestyle='--', lw=2)
axes[0].set_title('Остатки vs Предсказания')
axes[0].set_xlabel('Предсказанная цена')
axes[0].set_ylabel('Ошибка (y_true - y_pred)')
axes[0].grid(True, alpha=0.3)

sns.histplot(residuals, bins=40, kde=True, ax=axes[1], color='#457b9d')
axes[1].axvline(0, color='red', linestyle='--', lw=2)
axes[1].set_title('Распределение ошибок')
axes[1].set_xlabel('Ошибка')
plt.tight_layout()
plt.savefig('residuals_analysis.png', dpi=150)
plt.close()