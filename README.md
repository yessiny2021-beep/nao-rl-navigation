# NAO RL Navigation - Navigation Autonome avec Apprentissage par Renforcement

Projet de navigation autonome pour le robot humanoïde NAO utilisant l'apprentissage par renforcement (Reinforcement Learning) avec ROS2 Jazzy et Gazebo Harmonic.

## 📋 Description

Ce projet implémente un système de navigation autonome pour le robot NAO en utilisant:
- **ROS2 Jazzy** (LTS pour Ubuntu 24.04)
- **Gazebo Harmonic** (simulation)
- **Gymnasium** (environnement RL)
- **Stable-Baselines3** (algorithmes RL: PPO, SAC)
- **PyTorch** (backend CPU)

## 🏗️ Architecture

```
nao_rl_env/
├── nao_rl_env/
│   ├── envs/
│   │   └── nao_navigation_env.py    # Environnement Gymnasium principal
│   ├── nodes/                        # Nœuds ROS2 (à venir)
│   └── utils/                        # Utilitaires
├── scripts/
│   ├── train_nao.py                  # Script d'entraînement
│   └── test_nao.py                   # Script d'évaluation
├── config/
│   └── nao_config.yaml               # Configuration
├── launch/                           # Fichiers de lancement ROS2
├── worlds/                           # Mondes Gazebo
└── models/                           # Modèles URDF/SDF du NAO
```

## 🚀 Installation

### Prérequis
- Ubuntu 24.04 LTS
- ROS2 Jazzy ✅
- Gazebo Harmonic ✅
- Python 3.12 ✅

### Environnement Python (déjà configuré)

L'environnement virtuel `~/nao_rl_env` contient:
- Gymnasium 1.2.2
- Stable-Baselines3 2.7.0
- PyTorch 2.9.0+cpu
- TensorBoard 2.20.0

Activer l'environnement:
```bash
source ~/nao_rl_env/bin/activate
```

### Build du workspace ROS2

```bash
cd ~/nao_rl_ws
colcon build
source install/setup.bash
```

## 📖 Utilisation

### 1. Entraînement

#### Avec PPO (recommandé pour débuter)
```bash
source ~/nao_rl_env/bin/activate
cd ~/nao_rl_ws/src/nao_rl_env
python3 scripts/train_nao.py --algo ppo --timesteps 100000
```

#### Avec SAC (pour actions continues)
```bash
python3 scripts/train_nao.py --algo sac --timesteps 100000
```

#### Options disponibles
```bash
python3 scripts/train_nao.py --help

Options:
  --algo {ppo,sac}           Algorithme RL (default: ppo)
  --timesteps INT            Nombre total de pas (default: 100000)
  --log-dir PATH             Répertoire logs (default: ./logs)
  --save-dir PATH            Répertoire modèles (default: ./models)
  --tensorboard-log PATH     Répertoire TensorBoard (default: ./tensorboard)
```

### 2. Visualisation avec TensorBoard

Pendant l'entraînement, lancer TensorBoard:
```bash
tensorboard --logdir ~/nao_rl_ws/src/nao_rl_env/tensorboard
```

Ouvrir dans le navigateur: http://localhost:6006

### 3. Évaluation

#### Tester un modèle entraîné
```bash
source ~/nao_rl_env/bin/activate
cd ~/nao_rl_ws/src/nao_rl_env
python3 scripts/test_nao.py --model ./models/nao_ppo_final --algo ppo --episodes 10 --deterministic
```

#### Baseline avec politique aléatoire
```bash
python3 scripts/test_nao.py --random --episodes 5
```

## 🎯 Espace d'Actions et d'Observations

### Actions (continues)
- **Vitesse linéaire**: [-0.5, 0.5] m/s
- **Vitesse angulaire**: [-1.0, 1.0] rad/s

### Observations (14 dimensions)
- **Laser scan** (10 rayons): distances aux obstacles
- **Distance à la cible**: distance euclidienne
- **Angle vers la cible**: angle relatif (-π, π)
- **Vitesse linéaire actuelle**: m/s
- **Vitesse angulaire actuelle**: rad/s

## 🏆 Fonction de Récompense

- ✅ **Cible atteinte** (distance < 0.3m): +200
- 💥 **Collision** (obstacle < 0.2m): -100
- 🚫 **Hors limites** (distance > 10m): -50
- 📈 **Progression**: +10 × (distance_précédente - distance_actuelle)
- ⏱️ **Pénalité temporelle**: -0.1 par step

## 📊 Métriques de Performance

L'évaluation fournit:
- Taux de succès (%)
- Taux de collision (%)
- Récompense moyenne
- Longueur moyenne des épisodes
- Distance finale moyenne à la cible

## 🔧 Configuration

Modifier les paramètres dans `config/nao_config.yaml`:
- Hyperparamètres RL (learning rate, batch size, etc.)
- Paramètres environnement (seuils, vitesses max)
- Récompenses
- Topics ROS2

## 📝 Prochaines Étapes

### Phase 1: Environnement Simulé (en cours)
- [x] Structure package ROS2
- [x] Environnement Gymnasium de base
- [x] Scripts entraînement/évaluation
- [ ] Intégration modèle URDF NAO
- [ ] Monde Gazebo avec obstacles
- [ ] Tests simulation complète

### Phase 2: SLAM et Navigation
- [ ] Configuration SLAM Toolbox
- [ ] Génération de cartes
- [ ] Intégration Nav2
- [ ] Planification de trajectoires

### Phase 3: Transfert Réel
- [ ] Domain randomization
- [ ] Adaptation capteurs réels
- [ ] Tests progressifs NAO physique
- [ ] Fine-tuning sur robot réel

## 🛠️ Dépannage

### Gazebo ne démarre pas (GUI)
Conflit avec snap. Utiliser le mode headless:
```bash
gz sim -s world.sdf
```

### Erreur import rclpy
Sourcer l'environnement ROS2:
```bash
source /opt/ros/jazzy/setup.bash
source ~/nao_rl_ws/install/setup.bash
```

### Erreur import gymnasium
Activer l'environnement virtuel:
```bash
source ~/nao_rl_env/bin/activate
```

## 📚 Ressources

- [ROS2 Jazzy Documentation](https://docs.ros.org/en/jazzy/)
- [Gazebo Harmonic](https://gazebosim.org/)
- [Stable-Baselines3](https://stable-baselines3.readthedocs.io/)
- [Gymnasium](https://gymnasium.farama.org/)
- [NAO Documentation](https://www.aldebaran.com/en/nao)

## 👥 Équipe

- Développeur principal
- Encadrant académique
- Membre équipe

## 📄 Licence

TODO: Définir licence

## 🎓 Citation

Si vous utilisez ce projet, veuillez citer:
```
@misc{nao_rl_navigation,
  title={NAO Autonomous Navigation with Reinforcement Learning},
  author={Your Name},
  year={2025},
  publisher={GitHub},
  howpublished={\url{https://github.com/yourusername/nao_rl_env}}
}
```

---

**Date de création**: Novembre 2025  
**Dernière mise à jour**: Novembre 2025  
**Status**: 🚧 En développement actif
