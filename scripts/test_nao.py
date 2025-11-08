#!/usr/bin/env python3
"""
Script pour tester un modèle entraîné du NAO.
Permet d'évaluer les performances et de visualiser le comportement.
"""

import os
import sys
import argparse
import numpy as np
import time

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stable_baselines3 import PPO, SAC
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize

from nao_rl_env.envs.nao_navigation_env import NAONavigationEnv


def evaluate_model(model_path, 
                   n_episodes=10,
                   algo='ppo',
                   render=False,
                   deterministic=True):
    """
    Évalue un modèle entraîné sur plusieurs épisodes.
    
    Args:
        model_path: Chemin vers le modèle sauvegardé
        n_episodes: Nombre d'épisodes de test
        algo: Algorithme utilisé ('ppo' ou 'sac')
        render: Afficher la simulation (si disponible)
        deterministic: Utiliser une politique déterministe
    
    Returns:
        stats: Dictionnaire avec les statistiques d'évaluation
    """
    print("=" * 70)
    print(f"🧪 Évaluation du modèle NAO - {algo.upper()}")
    print("=" * 70)
    print(f"Modèle: {model_path}")
    print(f"Épisodes: {n_episodes}")
    print(f"Déterministe: {deterministic}")
    print("-" * 70)
    
    # Charger le modèle
    print("\n📦 Chargement du modèle...")
    if algo == 'ppo':
        model = PPO.load(model_path)
    elif algo == 'sac':
        model = SAC.load(model_path)
    else:
        raise ValueError(f"Algorithme inconnu: {algo}")
    
    # Créer l'environnement
    print("📦 Création de l'environnement...")
    env = NAONavigationEnv()
    
    # Charger VecNormalize si disponible
    vec_normalize_path = os.path.join(
        os.path.dirname(model_path), 
        'vec_normalize_final.pkl'
    )
    if os.path.exists(vec_normalize_path):
        print(f"📦 Chargement de VecNormalize: {vec_normalize_path}")
        # Note: VecNormalize nécessite un VecEnv
        vec_env = DummyVecEnv([lambda: env])
        vec_env = VecNormalize.load(vec_normalize_path, vec_env)
        vec_env.training = False
        vec_env.norm_reward = False
    else:
        print("⚠️  VecNormalize non trouvé, utilisation de l'environnement standard")
        vec_env = None
    
    # Statistiques
    stats = {
        'episode_rewards': [],
        'episode_lengths': [],
        'success_count': 0,
        'collision_count': 0,
        'timeout_count': 0,
        'distances_to_goal': []
    }
    
    # Exécuter les épisodes
    print("\n🚀 Début de l'évaluation...\n")
    
    for episode in range(n_episodes):
        obs, info = env.reset()
        if vec_env:
            obs = vec_env.normalize_obs(obs)
        
        episode_reward = 0
        episode_length = 0
        done = False
        
        start_time = time.time()
        
        while not done:
            # Prédire l'action
            if vec_env:
                action, _ = model.predict(obs, deterministic=deterministic)
            else:
                action, _ = model.predict(obs, deterministic=deterministic)
            
            # Exécuter l'action
            obs, reward, terminated, truncated, info = env.step(action)
            
            if vec_env:
                obs = vec_env.normalize_obs(obs)
            
            episode_reward += reward
            episode_length += 1
            done = terminated or truncated
        
        elapsed_time = time.time() - start_time
        
        # Enregistrer les statistiques
        stats['episode_rewards'].append(episode_reward)
        stats['episode_lengths'].append(episode_length)
        
        if 'reason' in info:
            if info['reason'] == 'goal_reached':
                stats['success_count'] += 1
                result = "✅ SUCCÈS"
            elif info['reason'] == 'collision':
                stats['collision_count'] += 1
                result = "💥 COLLISION"
            elif terminated or truncated:
                stats['timeout_count'] += 1
                result = "⏱️  TIMEOUT"
            else:
                result = "❓ AUTRE"
        else:
            result = "❓ INCONNU"
        
        # Distance finale à la cible
        final_distance = env._calculate_distance_to_goal()
        stats['distances_to_goal'].append(final_distance)
        
        print(f"Épisode {episode + 1}/{n_episodes}: "
              f"{result} | "
              f"Reward: {episode_reward:7.2f} | "
              f"Steps: {episode_length:4d} | "
              f"Distance: {final_distance:5.2f}m | "
              f"Temps: {elapsed_time:5.1f}s")
    
    # Calculer les statistiques finales
    print("\n" + "=" * 70)
    print("📊 RÉSULTATS DE L'ÉVALUATION")
    print("=" * 70)
    print(f"Épisodes testés: {n_episodes}")
    print(f"\n🎯 Taux de succès: {stats['success_count']}/{n_episodes} "
          f"({100*stats['success_count']/n_episodes:.1f}%)")
    print(f"💥 Collisions: {stats['collision_count']} "
          f"({100*stats['collision_count']/n_episodes:.1f}%)")
    print(f"⏱️  Timeouts: {stats['timeout_count']} "
          f"({100*stats['timeout_count']/n_episodes:.1f}%)")
    
    print(f"\n📈 Récompenses:")
    print(f"   Moyenne: {np.mean(stats['episode_rewards']):8.2f}")
    print(f"   Écart-type: {np.std(stats['episode_rewards']):8.2f}")
    print(f"   Min: {np.min(stats['episode_rewards']):8.2f}")
    print(f"   Max: {np.max(stats['episode_rewards']):8.2f}")
    
    print(f"\n📏 Longueur des épisodes:")
    print(f"   Moyenne: {np.mean(stats['episode_lengths']):8.2f} steps")
    print(f"   Écart-type: {np.std(stats['episode_lengths']):8.2f}")
    print(f"   Min: {np.min(stats['episode_lengths']):8.0f}")
    print(f"   Max: {np.max(stats['episode_lengths']):8.0f}")
    
    print(f"\n🎯 Distance finale à la cible:")
    print(f"   Moyenne: {np.mean(stats['distances_to_goal']):8.2f}m")
    print(f"   Écart-type: {np.std(stats['distances_to_goal']):8.2f}m")
    print(f"   Min: {np.min(stats['distances_to_goal']):8.2f}m")
    print(f"   Max: {np.max(stats['distances_to_goal']):8.2f}m")
    
    print("=" * 70)
    
    # Nettoyer
    env.close()
    if vec_env:
        vec_env.close()
    
    return stats


def demo_random_policy(n_episodes=5):
    """
    Démontre le comportement avec une politique aléatoire.
    Utile pour établir une baseline.
    """
    print("=" * 70)
    print("🎲 Démonstration - Politique Aléatoire (Baseline)")
    print("=" * 70)
    
    env = NAONavigationEnv()
    
    stats = {
        'episode_rewards': [],
        'episode_lengths': [],
        'success_count': 0
    }
    
    for episode in range(n_episodes):
        obs, info = env.reset()
        episode_reward = 0
        episode_length = 0
        done = False
        
        while not done:
            action = env.action_space.sample()  # Action aléatoire
            obs, reward, terminated, truncated, info = env.step(action)
            
            episode_reward += reward
            episode_length += 1
            done = terminated or truncated
        
        stats['episode_rewards'].append(episode_reward)
        stats['episode_lengths'].append(episode_length)
        
        if info.get('reason') == 'goal_reached':
            stats['success_count'] += 1
            result = "✅"
        else:
            result = "❌"
        
        print(f"Épisode {episode + 1}: {result} | "
              f"Reward: {episode_reward:7.2f} | "
              f"Steps: {episode_length:4d}")
    
    print(f"\n📊 Résultats:")
    print(f"   Taux de succès: {stats['success_count']}/{n_episodes}")
    print(f"   Reward moyen: {np.mean(stats['episode_rewards']):.2f}")
    print(f"   Steps moyen: {np.mean(stats['episode_lengths']):.0f}")
    print("=" * 70)
    
    env.close()
    return stats


def main():
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(
        description='Tester un modèle NAO entraîné'
    )
    parser.add_argument('--model', type=str, required=False,
                        help='Chemin vers le modèle à tester')
    parser.add_argument('--algo', type=str, default='ppo', 
                        choices=['ppo', 'sac'],
                        help='Algorithme utilisé (default: ppo)')
    parser.add_argument('--episodes', type=int, default=10,
                        help='Nombre d\'épisodes de test (default: 10)')
    parser.add_argument('--deterministic', action='store_true',
                        help='Utiliser une politique déterministe')
    parser.add_argument('--random', action='store_true',
                        help='Tester avec une politique aléatoire (baseline)')
    
    args = parser.parse_args()
    
    if args.random:
        # Tester avec une politique aléatoire
        demo_random_policy(n_episodes=args.episodes)
    elif args.model:
        # Tester un modèle entraîné
        evaluate_model(
            model_path=args.model,
            n_episodes=args.episodes,
            algo=args.algo,
            deterministic=args.deterministic
        )
    else:
        print("❌ Erreur: Spécifiez --model ou utilisez --random")
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
