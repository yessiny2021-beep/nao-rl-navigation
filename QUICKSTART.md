# 🚀 Guide de Démarrage Rapide - NAO RL Navigation

## ✅ Vérification de l'installation

### 1. Vérifier ROS2
```bash
source /opt/ros/jazzy/setup.bash
ros2 topic list
```

### 2. Vérifier l'environnement Python RL
```bash
source ~/nao_rl_env/bin/activate
python3 -c "import gymnasium; import stable_baselines3; import torch; print('✅ Tous les packages RL disponibles')"
```

### 3. Vérifier le package NAO
```bash
source ~/nao_rl_ws/install/setup.bash
ros2 pkg list | grep nao_rl_env
```

## 🎯 Premier Test

### Option 1: Test simple de l'environnement (sans Gazebo)

```bash
# Terminal 1: Activer l'environnement
source ~/nao_rl_env/bin/activate
cd ~/nao_rl_ws/src/nao_rl_env

# Tester l'environnement
python3 -c "from nao_rl_env.envs.nao_navigation_env import NAONavigationEnv; print('✅ Import réussi')"
```

### Option 2: Test avec politique aléatoire

```bash
source ~/nao_rl_env/bin/activate
cd ~/nao_rl_ws/src/nao_rl_env
python3 scripts/test_nao.py --random --episodes 3
```

## 🏋️ Premier Entraînement (Mode Démo)

### Entraînement court pour tester (1000 steps)

```bash
# Terminal 1: Préparer l'environnement
source ~/nao_rl_env/bin/activate
source ~/nao_rl_ws/install/setup.bash
cd ~/nao_rl_ws/src/nao_rl_env

# Lancer l'entraînement de test
python3 scripts/train_nao.py --algo ppo --timesteps 1000
```

### Terminal 2 (optionnel): Monitorer avec TensorBoard
```bash
cd ~/nao_rl_ws/src/nao_rl_env
tensorboard --logdir ./tensorboard
```
Ouvrir http://localhost:6006

## 🎓 Entraînement Complet

### PPO - Recommandé pour débuter
```bash
source ~/nao_rl_env/bin/activate
source ~/nao_rl_ws/install/setup.bash
cd ~/nao_rl_ws/src/nao_rl_env

# Entraînement standard (100k steps ≈ 1-2h sur CPU)
python3 scripts/train_nao.py \
    --algo ppo \
    --timesteps 100000 \
    --save-dir ./models \
    --log-dir ./logs \
    --tensorboard-log ./tensorboard
```

### SAC - Pour actions continues avancées
```bash
python3 scripts/train_nao.py \
    --algo sac \
    --timesteps 100000
```

## 📊 Évaluation du Modèle

### Tester le modèle entraîné
```bash
source ~/nao_rl_env/bin/activate
cd ~/nao_rl_ws/src/nao_rl_env

# Évaluation avec 10 épisodes
python3 scripts/test_nao.py \
    --model ./models/nao_ppo_final \
    --algo ppo \
    --episodes 10 \
    --deterministic
```

## 🔧 Résolution de Problèmes

### Erreur: "ModuleNotFoundError: No module named 'rclpy'"
```bash
source /opt/ros/jazzy/setup.bash
source ~/nao_rl_ws/install/setup.bash
```

### Erreur: "ModuleNotFoundError: No module named 'gymnasium'"
```bash
source ~/nao_rl_env/bin/activate
```

### Erreur: "Package 'nao_rl_env' not found"
```bash
cd ~/nao_rl_ws
colcon build --packages-select nao_rl_env
source install/setup.bash
```

### Gazebo ne démarre pas
C'est normal pour le moment! L'environnement fonctionne en mode "headless" sans GUI.
Pour utiliser Gazebo plus tard:
```bash
gz sim -s nao_training_world.sdf
```

## 📁 Structure des Fichiers Générés

```
~/nao_rl_ws/src/nao_rl_env/
├── models/              # Modèles entraînés (.zip)
│   ├── nao_ppo_final.zip
│   ├── nao_ppo_10000_steps.zip
│   └── vec_normalize_final.pkl
├── logs/                # Logs d'évaluation
│   └── evaluations.npz
├── tensorboard/         # Logs TensorBoard
│   └── PPO_*/
└── scripts/
    ├── train_nao.py
    └── test_nao.py
```

## 🎯 Prochaines Étapes

1. **Intégration Gazebo complète**
   - Ajouter modèle URDF du NAO
   - Lancer simulation Gazebo avec ROS2
   - Tester navigation en temps réel

2. **Optimisation**
   - Ajuster hyperparamètres
   - Tester différents designs de récompense
   - Augmenter durée entraînement

3. **SLAM et Cartographie**
   - Configurer SLAM Toolbox
   - Générer cartes d'environnement
   - Intégrer Nav2

4. **Transfert vers Robot Réel**
   - Domain randomization
   - Tests sur NAO physique

## 📚 Commandes Utiles

### Visualiser l'arborescence du projet
```bash
cd ~/nao_rl_ws/src/nao_rl_env
tree -L 2 -I '__pycache__|*.pyc'
```

### Nettoyer les fichiers générés
```bash
rm -rf ~/nao_rl_ws/src/nao_rl_env/models/*
rm -rf ~/nao_rl_ws/src/nao_rl_env/logs/*
rm -rf ~/nao_rl_ws/src/nao_rl_env/tensorboard/*
```

### Relancer un build propre
```bash
cd ~/nao_rl_ws
rm -rf build/ install/ log/
colcon build
```

## 💡 Conseils

1. **Première fois**: Commencer avec `--timesteps 1000` pour vérifier que tout fonctionne
2. **TensorBoard**: Toujours monitorer l'entraînement pour détecter les problèmes
3. **Sauvegarde**: Les modèles sont sauvegardés automatiquement tous les 10k steps
4. **Baseline**: Toujours comparer avec la politique aléatoire (`--random`)
5. **CPU vs GPU**: L'entraînement sur CPU est possible mais plus lent (PyTorch CPU-only installé)

## 🆘 Support

En cas de problème:
1. Vérifier les logs dans `./logs/`
2. Consulter TensorBoard pour les métriques
3. Tester avec `--random` pour valider l'environnement
4. Vérifier que tous les environnements sont sourcés

---

**Bonne chance avec votre projet NAO! 🤖🚀**
