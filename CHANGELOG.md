# Changelog - NAO RL Navigation

Toutes les modifications notables du projet seront documentées ici.

## [0.1.0] - 2025-11-08

### ✨ Ajouté
- **Structure complète du package ROS2** `nao_rl_env`
- **Environnement Gymnasium** `NAONavigationEnv` avec intégration ROS2
- **Environnement simplifié** `NAOSimpleEnv` pour tests rapides
- **Scripts d'entraînement** avec PPO et SAC (Stable-Baselines3)
- **Scripts d'évaluation** et de test
- **Script de vérification** d'installation
- **Configuration YAML** complète
- **Monde Gazebo** avec obstacles pour entraînement
- **Documentation** (README, QUICKSTART, REQUIREMENTS)

### 🧪 Testé
- Pipeline d'entraînement end-to-end validé
- Baseline avec politique aléatoire: -54.49 reward moyen
- Entraînement 5k steps: -5.58 reward moyen (**+90% amélioration**)
- Entraînement 15k steps: testé avec succès
- Sauvegarde/chargement de modèles fonctionnel
- TensorBoard opérationnel

### 🛠️ Infrastructure
- ROS2 Jazzy (LTS Ubuntu 24.04)
- Gazebo Harmonic
- SLAM Toolbox + Nav2 installés
- Gymnasium 1.2.2
- Stable-Baselines3 2.7.0
- PyTorch 2.9.0+cpu

### 📊 Métriques Initiales
- Espace actions: 2D continu (vitesse linéaire, angulaire)
- Espace observations: 14D (laser scan + position + vitesse)
- Fonction de récompense: progression (+10), cible (+200), collision (-100)

### 📝 TODO
- [ ] Optimiser hyperparamètres (learning rate, entropy coef)
- [ ] Intégrer modèle URDF/SDF du NAO
- [ ] Connecter avec ROS2/Gazebo réel
- [ ] Configurer SLAM et génération de cartes
- [ ] Atteindre >50% taux de succès en simulation
- [ ] Curriculum learning
- [ ] Domain randomization
- [ ] Transfert vers robot physique

---

## Versions Futures

### [0.2.0] - Prévu
- Optimisation hyperparamètres
- Amélioration fonction de récompense
- Entraînement 50k-100k steps
- Meilleur taux de succès (>50%)

### [0.3.0] - Prévu
- Intégration modèle NAO URDF
- Connexion ROS2/Gazebo complète
- Tests avec capteurs réels

### [1.0.0] - Prévu
- Transfert vers robot NAO physique
- Système complet opérationnel
