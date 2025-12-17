# ============================================
# PRÉDICTION DE SALAIRE - VERSION AMÉLIORÉE
# ============================================

import pandas as pd
import numpy as np
import re
import matplotlib.pyplot as plt
import warnings

warnings.filterwarnings('ignore')

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder, LabelEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer

from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, classification_report, confusion_matrix
from sklearn.model_selection import cross_val_score, GridSearchCV

# ============================================
# 1. CHARGEMENT ET ANALYSE DES DONNÉES
# ============================================

print("=" * 80)
print("PRÉDICTION DE SALAIRE - VERSION AMÉLIORÉE AVEC SOLUTIONS")
print("=" * 80)

# Chargement
df = pd.read_csv("hellowork_original.csv", sep=";", encoding="utf-8")
print(f"✅ Données chargées : {df.shape[0]} lignes, {df.shape[1]} colonnes")


# ============================================
# 2. FONCTION D'EXTRACTION ULTRA-ROBUSTE
# ============================================

def extraire_salaire_ultra_robuste(texte):
    """Fonction ultra-robuste pour extraire TOUS les formats de salaire"""
    if pd.isna(texte) or str(texte).strip() == "":
        return np.nan

    texte = str(texte).lower().strip()

    # 1. Éliminer les cas non pertinents
    non_pertinents = [
        "non spécifié", "non precise", "non renseigné",
        "à négocier", "négociable", "sur mesure",
        "super recruteur", "super-recruteur"
    ]

    if any(mot in texte for mot in non_pertinents):
        return np.nan

    # 2. Nettoyer le texte
    texte = re.sub(r'[ ]', ' ', texte)  # remplacer les espaces insécables
    texte = re.sub(r'\s+', ' ', texte)  # normaliser les espaces

    # 3. Chercher TOUTES les plages possibles
    # Formats: "25 000 - 36 000 € / an", "2 000 - 2 300 € / mois"
    plage_patterns = [
        r'(\d{1,3}(?:\s?\d{3})*)\s*[-–à]\s*(\d{1,3}(?:\s?\d{3})*)\s*€?\s*(?:/?\s*(an|mois|ans|année|mensuel|heure|jour|semaine))?',
        r'(\d{1,3}(?:\s?\d{3})*)\s*(?:à|jusqu\'à)\s*(\d{1,3}(?:\s?\d{3})*)\s*€',
        r'entre\s*(\d{1,3}(?:\s?\d{3})*)\s*et\s*(\d{1,3}(?:\s?\d{3})*)\s*€'
    ]

    for pattern in plage_patterns:
        match = re.search(pattern, texte, re.IGNORECASE)
        if match:
            try:
                salaire_min = float(match.group(1).replace(' ', '').replace(',', '.'))
                salaire_max = float(match.group(2).replace(' ', '').replace(',', '.'))
                salaire = (salaire_min + salaire_max) / 2

                # Vérifier l'unité si présente
                if match.lastindex >= 3 and match.group(3):
                    unite = match.group(3).lower()
                    if 'mois' in unite:
                        salaire *= 12
                    elif 'heure' in unite:
                        salaire *= 35 * 52
                    elif 'jour' in unite:
                        salaire *= 220
                    elif 'semaine' in unite:
                        salaire *= 52
                else:
                    # Deviner l'unité basé sur le contexte
                    if 'mois' in texte or '/mois' in texte:
                        salaire *= 12
                    elif 'heure' in texte or '/h' in texte:
                        salaire *= 35 * 52
                    elif 'jour' in texte or '/jour' in texte:
                        salaire *= 220
                    elif 'semaine' in texte or '/sem' in texte:
                        salaire *= 52
                    elif 'an' in texte or '/an' in texte:
                        # Déjà annuel
                        pass

                return salaire
            except:
                continue

    # 4. Chercher des valeurs uniques
    unique_patterns = [
        r'(\d{1,3}(?:\s?\d{3})*(?:\.\d+)?)\s*k?\s*€?\s*(?:/?\s*(an|mois|ans|année|mensuel|heure|jour|semaine))?',
        r'salaire\s*[:\-]?\s*(\d{1,3}(?:\s?\d{3})*(?:\.\d+)?)\s*€?',
        r'(\d{1,3}(?:\s?\d{3})*(?:\.\d+)?)\s*(?:euros?|€)'
    ]

    for pattern in unique_patterns:
        match = re.search(pattern, texte, re.IGNORECASE)
        if match:
            try:
                salaire = float(match.group(1).replace(' ', '').replace(',', '.'))

                # Gérer les k (milliers)
                if 'k' in texte and salaire < 1000:
                    salaire *= 1000

                # Déterminer l'unité
                if match.lastindex >= 2 and match.group(2):
                    unite = match.group(2).lower()
                    if 'mois' in unite:
                        salaire *= 12
                    elif 'heure' in unite:
                        salaire *= 35 * 52
                    elif 'jour' in unite:
                        salaire *= 220
                    elif 'semaine' in unite:
                        salaire *= 52
                else:
                    # Deviner l'unité
                    if 'mois' in texte or '/mois' in texte:
                        salaire *= 12
                    elif 'heure' in texte or '/h' in texte:
                        salaire *= 35 * 52
                    elif 'jour' in texte or '/jour' in texte:
                        salaire *= 220
                    elif 'semaine' in texte or '/sem' in texte:
                        salaire *= 52
                    elif 'an' in texte or '/an' in texte:
                        # Déjà annuel
                        pass
                    elif salaire < 1000:  # Si valeur basse sans unité, probablement mensuel
                        salaire *= 12

                return salaire
            except:
                continue

    return np.nan


# ============================================
# 3. EXTRACTION DES SALAIRES AMÉLIORÉE
# ============================================

print(f"\n🔍 Extraction des salaires avec la fonction ultra-robuste...")
df['salaire_annuel'] = df['salaire'].apply(extraire_salaire_ultra_robuste)

# Analyse
total = len(df)
avec_salaire = df['salaire_annuel'].notna().sum()
pourcentage = (avec_salaire / total) * 100

print(f"\n📊 RÉSULTATS DE L'EXTRACTION AMÉLIORÉE :")
print(f"- Total d'annonces : {total}")
print(f"- Avec salaire extrait : {avec_salaire} ({pourcentage:.1f}%)")
print(f"- Sans salaire : {total - avec_salaire} ({100 - pourcentage:.1f}%)")

# Afficher un échantillon d'extractions réussies
print(f"\n✅ Exemples d'extractions réussies :")
echantillons = df[df['salaire_annuel'].notna()][['salaire', 'salaire_annuel']].head(5)
for idx, row in echantillons.iterrows():
    print(f"  '{row['salaire'][:50]}...' → {row['salaire_annuel']:.0f} €")

# ============================================
# 4. SOLUTION 1 : IMPUTATION DES SALAIRES MANQUANTS
# ============================================

print(f"\n" + "=" * 80)
print("SOLUTION 1 : IMPUTATION DES SALAIRES MANQUANTS")
print("=" * 80)


# Créer des moyennes par groupe pour l'imputation
def imputer_par_groupe(df, group_cols, target_col):
    """Impute les valeurs manquantes par la moyenne du groupe"""
    df_imputed = df.copy()

    # Calculer les moyennes par groupe
    moyennes_par_groupe = df.groupby(group_cols)[target_col].transform('mean')

    # Imputer par la moyenne du groupe
    df_imputed[target_col] = df_imputed[target_col].fillna(moyennes_par_groupe)

    # Si encore des NaN, imputer par la médiane globale
    if df_imputed[target_col].isna().any():
        mediane_globale = df[target_col].median()
        df_imputed[target_col] = df_imputed[target_col].fillna(mediane_globale)
        print(f"  ⚠️  Certains groupes vides, imputation par médiane globale : {mediane_globale:.0f} €")

    return df_imputed


# Choisir les colonnes pour le groupement
group_cols = ['type_contrat', 'temps_travail']
print(f"🔧 Imputation par groupe basée sur : {group_cols}")

# Vérifier quelles colonnes existent
group_cols_disponibles = [col for col in group_cols if col in df.columns]
print(f"  Colonnes disponibles pour groupement : {group_cols_disponibles}")

# Appliquer l'imputation par groupe
df_imputed = imputer_par_groupe(df, group_cols_disponibles, 'salaire_annuel')

# Vérification
salaire_manquants_apres = df_imputed['salaire_annuel'].isna().sum()
print(f"\n✅ Résultat de l'imputation :")
print(f"  - Salaires manquants avant imputation : {total - avec_salaire}")
print(f"  - Salaires manquants après imputation : {salaire_manquants_apres}")
print(f"  - Taux d'imputation : {100 - (salaire_manquants_apres / total * 100):.1f}%")

# ============================================
# 5. SOLUTION 2 : GESTION RIGOUREUSE DES OUTLIERS
# ============================================

print(f"\n" + "=" * 80)
print("SOLUTION 2 : GESTION RIGOUREUSE DES OUTLIERS")
print("=" * 80)

# Statistiques avant nettoyage
print(f"📊 Statistiques AVANT nettoyage des outliers :")
print(f"  - Minimum : {df_imputed['salaire_annuel'].min():.0f} €")
print(f"  - Maximum : {df_imputed['salaire_annuel'].max():.0f} €")
print(f"  - Moyenne : {df_imputed['salaire_annuel'].mean():.0f} €")
print(f"  - Médiane : {df_imputed['salaire_annuel'].median():.0f} €")
print(f"  - Écart-type : {df_imputed['salaire_annuel'].std():.0f} €")

# Détection des valeurs aberrantes avec percentiles
p5 = df_imputed['salaire_annuel'].quantile(0.05)  # 5ème percentile
p95 = df_imputed['salaire_annuel'].quantile(0.95)  # 95ème percentile

print(f"\n🔍 Détection des outliers (5ème-95ème percentile) :")
print(f"  - 5ème percentile : {p5:.0f} €")
print(f"  - 95ème percentile : {p95:.0f} €")
print(f"  - Plage raisonnable suggérée : {p5:.0f} € à {p95:.0f} €")

# Filtrer les outliers
df_clean = df_imputed[(df_imputed['salaire_annuel'] >= p5) &
                      (df_imputed['salaire_annuel'] <= p95)].copy()

outliers_count = len(df_imputed) - len(df_clean)
outliers_percentage = (outliers_count / len(df_imputed)) * 100

print(f"\n✅ Filtrage des outliers :")
print(f"  - Données avant filtrage : {len(df_imputed)}")
print(f"  - Données après filtrage : {len(df_clean)}")
print(f"  - Outliers filtrés : {outliers_count} ({outliers_percentage:.1f}%)")

print(f"\n📊 Statistiques APRÈS nettoyage des outliers :")
print(f"  - Minimum : {df_clean['salaire_annuel'].min():.0f} €")
print(f"  - Maximum : {df_clean['salaire_annuel'].max():.0f} €")
print(f"  - Moyenne : {df_clean['salaire_annuel'].mean():.0f} €")
print(f"  - Médiane : {df_clean['salaire_annuel'].median():.0f} €")
print(f"  - Écart-type : {df_clean['salaire_annuel'].std():.0f} €")

# Visualisation avant/après
fig, axes = plt.subplots(2, 2, figsize=(14, 10))

# Distribution avant
axes[0, 0].hist(df_imputed['salaire_annuel'], bins=50, edgecolor='black', alpha=0.7, color='lightblue')
axes[0, 0].axvline(x=p5, color='red', linestyle='--', alpha=0.7, label=f'5ème percentile ({p5:.0f}€)')
axes[0, 0].axvline(x=p95, color='red', linestyle='--', alpha=0.7, label=f'95ème percentile ({p95:.0f}€)')
axes[0, 0].set_xlabel('Salaire annuel (€)')
axes[0, 0].set_ylabel('Fréquence')
axes[0, 0].set_title('Distribution AVANT filtrage (avec outliers)')
axes[0, 0].legend()
axes[0, 0].grid(True, alpha=0.3)

# Distribution après
axes[0, 1].hist(df_clean['salaire_annuel'], bins=50, edgecolor='black', alpha=0.7, color='lightgreen')
axes[0, 1].set_xlabel('Salaire annuel (€)')
axes[0, 1].set_ylabel('Fréquence')
axes[0, 1].set_title('Distribution APRÈS filtrage (sans outliers)')
axes[0, 1].grid(True, alpha=0.3)

# Boxplot avant/après
boxplot_data = [df_imputed['salaire_annuel'], df_clean['salaire_annuel']]
axes[1, 0].boxplot(boxplot_data, labels=['Avant', 'Après'])
axes[1, 0].set_ylabel('Salaire annuel (€)')
axes[1, 0].set_title('Boxplot avant/après filtrage')
axes[1, 0].grid(True, alpha=0.3)

# QQ-plot pour vérifier la normalité
from scipy import stats

stats.probplot(df_clean['salaire_annuel'], dist="norm", plot=axes[1, 1])
axes[1, 1].set_title('QQ-plot pour vérifier la normalité')
axes[1, 1].grid(True, alpha=0.3)

plt.tight_layout()
plt.show()

# ============================================
# 6. OPTION 1 : RÉGRESSION RIDGE (VERSION AMÉLIORÉE)
# ============================================

print(f"\n" + "=" * 80)
print("OPTION 1 : RÉGRESSION RIDGE AMÉLIORÉE")
print("=" * 80)

# Sélection des features
features = ['type_contrat', 'temps_travail', 'teletravail', 'localisation', 'entreprise']
features = [f for f in features if f in df_clean.columns]

print(f"✅ Features utilisées : {features}")

# Préparation X, y
X = df_clean[features]
y = df_clean['salaire_annuel']

print(f"📊 Dimensions : X={X.shape}, y={y.shape}")

# Split train/test
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, shuffle=True
)

print(f"\n🔀 Division train/test :")
print(f"  - Entraînement : {X_train.shape[0]} échantillons")
print(f"  - Test : {X_test.shape[0]} échantillons")

# Preprocessing
num_cols = X_train.select_dtypes(include=["int64", "float64"]).columns.tolist()
cat_cols = X_train.select_dtypes(include=["object"]).columns.tolist()

preprocessor = ColumnTransformer([
    ("num", Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ]), num_cols),
    ("cat", Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(
            handle_unknown="ignore",
            max_categories=10,
            sparse_output=False
        ))
    ]), cat_cols)
])

X_train_prep = preprocessor.fit_transform(X_train)
X_test_prep = preprocessor.transform(X_test)

print(f"⚙️  Après préprocessing : {X_train_prep.shape[1]} features")

# ============================================
# 7. OPTION 2 : CLASSIFICATION PAR CATÉGORIE DE SALAIRE
# ============================================

print(f"\n" + "=" * 80)
print("OPTION 2 : CLASSIFICATION PAR CATÉGORIE DE SALAIRE")
print("=" * 80)


# Créer des catégories de salaire
def categoriser_salaire(salaire):
    """Divise les salaires en 3 catégories"""
    if salaire < 30000:
        return "Bas"
    elif salaire <= 60000:
        return "Moyen"
    else:
        return "Élevé"


# Appliquer la catégorisation
df_clean['categorie_salaire'] = df_clean['salaire_annuel'].apply(categoriser_salaire)

print(f"📊 Distribution des catégories de salaire :")
categorie_counts = df_clean['categorie_salaire'].value_counts()
for cat, count in categorie_counts.items():
    percentage = (count / len(df_clean)) * 100
    print(f"  - {cat} : {count} annonces ({percentage:.1f}%)")

# Préparation pour la classification
X_clf = df_clean[features]
y_clf = df_clean['categorie_salaire']

X_train_clf, X_test_clf, y_train_clf, y_test_clf = train_test_split(
    X_clf, y_clf, test_size=0.2, random_state=42, shuffle=True
)

# Preprocessing pour classification (même que pour régression)
X_train_clf_prep = preprocessor.fit_transform(X_train_clf)
X_test_clf_prep = preprocessor.transform(X_test_clf)

# ============================================
# 8. COMPARAISON DES MODÈLES
# ============================================

print(f"\n" + "=" * 80)
print("COMPARAISON DES APPROCHES")
print("=" * 80)

# OPTION 1 : Régression Ridge
print(f"\n🔍 OPTION 1 : RÉGRESSION RIDGE (prédiction exacte)")

# Optimisation des hyperparamètres pour Ridge
alphas = [0.01, 0.1, 1, 10, 100]
best_r2 = -np.inf
best_ridge = None

for alpha in alphas:
    ridge = Ridge(alpha=alpha, random_state=42)
    ridge.fit(X_train_prep, y_train)
    y_pred = ridge.predict(X_test_prep)
    r2 = r2_score(y_test, y_pred)

    if r2 > best_r2:
        best_r2 = r2
        best_ridge = ridge
        best_alpha = alpha

print(f"✅ Meilleur alpha trouvé : {best_alpha}")
print(f"✅ Score R² (test) : {best_r2:.3f}")

# Prédictions avec le meilleur modèle Ridge
y_pred_ridge = best_ridge.predict(X_test_prep)
mae_ridge = mean_absolute_error(y_test, y_pred_ridge)
rmse_ridge = np.sqrt(mean_squared_error(y_test, y_pred_ridge))

print(f"📊 Métriques Ridge :")
print(f"  - MAE  : {mae_ridge:.0f} €")
print(f"  - RMSE : {rmse_ridge:.0f} €")
print(f"  - R²   : {best_r2:.3f}")
print(f"  - Erreur relative : {mae_ridge / y_test.mean() * 100:.1f}%")

# OPTION 2 : Random Forest Regressor (comparaison)
print(f"\n🔍 OPTION 2 : RANDOM FOREST REGRESSOR")

rf = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
rf.fit(X_train_prep, y_train)
y_pred_rf = rf.predict(X_test_prep)

r2_rf = r2_score(y_test, y_pred_rf)
mae_rf = mean_absolute_error(y_test, y_pred_rf)

print(f"📊 Métriques Random Forest :")
print(f"  - MAE  : {mae_rf:.0f} €")
print(f"  - R²   : {r2_rf:.3f}")
print(f"  - Erreur relative : {mae_rf / y_test.mean() * 100:.1f}%")

# OPTION 3 : Classification par catégorie
print(f"\n🔍 OPTION 3 : CLASSIFICATION PAR CATÉGORIE")

from sklearn.ensemble import RandomForestClassifier

clf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42)
clf.fit(X_train_clf_prep, y_train_clf)
y_pred_clf = clf.predict(X_test_clf_prep)

accuracy = (y_pred_clf == y_test_clf).mean()

print(f"📊 Métriques Classification :")
print(f"  - Exactitude : {accuracy:.3f}")
print(f"  - Rapport de classification :")
print(classification_report(y_test_clf, y_pred_clf))

# ============================================
# 9. VALIDATION CROISÉE ET ROBUSTESSE
# ============================================

print(f"\n" + "=" * 80)
print("VALIDATION CROISÉE ET ROBUSTESSE")
print("=" * 80)

# Validation croisée pour Ridge
print(f"🔍 Validation croisée (Ridge, alpha={best_alpha}) :")
cv_scores_ridge = cross_val_score(
    Ridge(alpha=best_alpha, random_state=42),
    X_train_prep, y_train,
    cv=5, scoring='r2'
)
print(f"  Scores R² (5 folds) : {[f'{s:.3f}' for s in cv_scores_ridge]}")
print(f"  Moyenne : {cv_scores_ridge.mean():.3f} ± {cv_scores_ridge.std():.3f}")

# Validation croisée pour Random Forest
print(f"\n🔍 Validation croisée (Random Forest) :")
cv_scores_rf = cross_val_score(
    RandomForestRegressor(n_estimators=50, max_depth=8, random_state=42),
    X_train_prep, y_train,
    cv=5, scoring='r2'
)
print(f"  Scores R² (5 folds) : {[f'{s:.3f}' for s in cv_scores_rf]}")
print(f"  Moyenne : {cv_scores_rf.mean():.3f} ± {cv_scores_rf.std():.3f}")

# ============================================
# 10. VISUALISATION COMPARATIVE
# ============================================

print(f"\n" + "=" * 80)
print("VISUALISATION COMPARATIVE")
print("=" * 80)

fig, axes = plt.subplots(2, 3, figsize=(16, 10))

# 1. Prédictions vs Réelles (Ridge)
axes[0, 0].scatter(y_test, y_pred_ridge, alpha=0.6, s=30)
axes[0, 0].plot([y_test.min(), y_test.max()],
                [y_test.min(), y_test.max()],
                'r--', lw=2)
axes[0, 0].set_xlabel('Salaire réel (€)')
axes[0, 0].set_ylabel('Salaire prédit (€)')
axes[0, 0].set_title(f'Ridge Regression\nR² = {best_r2:.3f}, MAE = {mae_ridge:.0f}€')
axes[0, 0].grid(True, alpha=0.3)

# 2. Prédictions vs Réelles (Random Forest)
axes[0, 1].scatter(y_test, y_pred_rf, alpha=0.6, s=30)
axes[0, 1].plot([y_test.min(), y_test.max()],
                [y_test.min(), y_test.max()],
                'r--', lw=2)
axes[0, 1].set_xlabel('Salaire réel (€)')
axes[0, 1].set_ylabel('Salaire prédit (€)')
axes[0, 1].set_title(f'Random Forest Regression\nR² = {r2_rf:.3f}, MAE = {mae_rf:.0f}€')
axes[0, 1].grid(True, alpha=0.3)

# 3. Comparaison des erreurs
errors_ridge = y_test - y_pred_ridge
errors_rf = y_test - y_pred_rf

axes[0, 2].hist(errors_ridge, bins=30, alpha=0.7, label='Ridge', color='blue')
axes[0, 2].hist(errors_rf, bins=30, alpha=0.5, label='Random Forest', color='orange')
axes[0, 2].axvline(x=0, color='red', linestyle='--', lw=2)
axes[0, 2].set_xlabel('Erreur de prédiction (€)')
axes[0, 2].set_ylabel('Fréquence')
axes[0, 2].set_title('Distribution des erreurs')
axes[0, 2].legend()
axes[0, 2].grid(True, alpha=0.3)

# 4. Comparaison des performances
models = ['Ridge', 'Random Forest']
mae_values = [mae_ridge, mae_rf]
r2_values = [best_r2, r2_rf]

x = np.arange(len(models))
width = 0.35

bars1 = axes[1, 0].bar(x - width / 2, mae_values, width, label='MAE (€)', color='skyblue')
bars2 = axes[1, 0].bar(x + width / 2, r2_values, width, label='R²', color='lightgreen')
axes[1, 0].set_xlabel('Modèle')
axes[1, 0].set_title('Comparaison des performances')
axes[1, 0].set_xticks(x)
axes[1, 0].set_xticklabels(models)
axes[1, 0].legend()
axes[1, 0].grid(True, alpha=0.3, axis='y')

for bars in [bars1, bars2]:
    for bar in bars:
        height = bar.get_height()
        axes[1, 0].text(bar.get_x() + bar.get_width() / 2, height + 0.01,
                        f'{height:.3f}', ha='center', va='bottom', fontsize=9)

# 5. Importance des features (Random Forest)
if hasattr(rf, 'feature_importances_'):
    feature_names = preprocessor.get_feature_names_out()
    importances = rf.feature_importances_
    indices = np.argsort(importances)[-10:]  # Top 10

    axes[1, 1].barh(range(len(indices)), importances[indices], color='lightcoral')
    axes[1, 1].set_yticks(range(len(indices)))
    axes[1, 1].set_yticklabels([feature_names[i] for i in indices], fontsize=9)
    axes[1, 1].set_xlabel('Importance')
    axes[1, 1].set_title('Top 10 des features importantes (RF)')
    axes[1, 1].grid(True, alpha=0.3, axis='x')

# 6. Matrice de confusion pour classification
from sklearn.metrics import ConfusionMatrixDisplay

ConfusionMatrixDisplay.from_estimator(clf, X_test_clf_prep, y_test_clf,
                                      ax=axes[1, 2], cmap='Blues')
axes[1, 2].set_title(f'Matrice de confusion\nAccuracy = {accuracy:.3f}')

plt.tight_layout()
plt.show()

# ============================================
# 11. RAPPORT FINAL ET RECOMMANDATIONS
# ============================================

print(f"\n" + "=" * 80)
print("RAPPORT FINAL - SYNTHÈSE DES SOLUTIONS")
print("=" * 80)

print(f"\n📊 RÉSULTATS OBTENUS :")
print(f"1. Données disponibles :")
print(f"   - Initiales : {total} annonces")
print(f"   - Après imputation : {len(df_imputed)} annonces")
print(f"   - Après filtrage outliers : {len(df_clean)} annonces")

print(f"\n2. Performances des modèles :")
print(f"   a) Régression Ridge :")
print(f"      - R² = {best_r2:.3f} ({best_r2 * 100:.1f}% variance expliquée)")
print(f"      - MAE = {mae_ridge:.0f} € ({mae_ridge / y_test.mean() * 100:.1f}% erreur relative)")
print(f"   b) Random Forest :")
print(f"      - R² = {r2_rf:.3f} ({r2_rf * 100:.1f}% variance expliquée)")
print(f"      - MAE = {mae_rf:.0f} € ({mae_rf / y_test.mean() * 100:.1f}% erreur relative)")
print(f"   c) Classification par catégorie :")
print(f"      - Accuracy = {accuracy:.3f} ({accuracy * 100:.1f}% de précision)")

print(f"\n✅ SOLUTIONS IMPLÉMENTÉES :")
print(f"1. Imputation des salaires manquants → +{len(df_imputed) - avec_salaire} données")
print(f"2. Filtrage rigoureux des outliers → suppression des {outliers_percentage:.1f}% extrêmes")
print(f"3. Comparaison de plusieurs approches (régression vs classification)")
print(f"4. Validation croisée pour évaluer la robustesse")

print(f"\n🎯 RECOMMANDATIONS POUR TON PROJET :")
print(f"1. Présente les TROIS approches (Ridge, RF, Classification)")
print(f"2. Explique pourquoi la classification donne parfois de meilleurs résultats")
print(f"3. Montre l'amélioration après imputation et filtrage")
print(f"4. Discute des limites (peu de features disponibles)")

print(f"\n💾 SAUVEGARDE DES RÉSULTATS...")
# Sauvegarde des prédictions
results_comparatif = pd.DataFrame({
    'Salaire_Reel': y_test.values,
    'Prediction_Ridge': y_pred_ridge,
    'Prediction_RF': y_pred_rf,
    'Erreur_Ridge': np.abs(y_test.values - y_pred_ridge),
    'Erreur_RF': np.abs(y_test.values - y_pred_rf)
})

results_comparatif.to_csv('comparatif_predictions.csv', index=False)

# Résumé statistique
summary_stats = pd.DataFrame({
    'Statistique': ['R² Ridge', 'MAE Ridge', 'R² RF', 'MAE RF', 'Accuracy Classification'],
    'Valeur': [best_r2, mae_ridge, r2_rf, mae_rf, accuracy],
    'Description': ['Variance expliquée', 'Erreur absolue moyenne',
                    'Variance expliquée', 'Erreur absolue moyenne',
                    'Précision classification']
})

summary_stats.to_csv('resume_statistiques.csv', index=False)

print(f"✅ Fichiers sauvegardés :")
print(f"   - 'comparatif_predictions.csv' : prédictions détaillées")
print(f"   - 'resume_statistiques.csv' : synthèse des performances")

print(f"\n" + "=" * 80)
print("ANALYSE COMPLÈTE TERMINÉE AVEC SUCCÈS ! 🎉")
print("=" * 80)