#!/usr/bin/env python3
"""
Script d'entraînement du robot NAO avec Stable-Baselines3.
Utilise l'algorithme PPO (Proximal Policy Optimization).
"""

import os
import sys
import argparse
from datetime import datetime
import numpy as np

# Ajouter le chemin du package
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stable_baselines3 import PPO, SAC
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import (
    CheckpointCallback, 
    EvalCallback, 
    CallbackList
)
from stable_baselines3.common.monitor import Monitor

from nao_rl_env.envs.nao_navigation_env import NAONavigationEnv


def create_env():
    """Crée et configure l'environnement NAO."""
    env = NAONavigationEnv(
        max_episode_steps=500,
        goal_threshold=0.3,
        collision_threshold=0.2,
        max_linear_vel=0.5,
        max_angular_vel=1.0
    )
    env = Monitor(env)
    return env


def train_ppo(total_timesteps=100000, 
              log_dir='./logs',
              save_dir='./models',
              tensorboard_log='./tensorboard'):
    """
    Entraîne le NAO avec l'algorithme PPO.
    
    Args:
        total_timesteps: Nombre total de pas d'entraînement
        log_dir: Répertoire pour les logs
        save_dir: Répertoire pour sauvegarder les modèles
        tensorboard_log: Répertoire pour TensorBoard
    """
    print("=" * 60)
    print("🤖 Entraînement NAO - Navigation Autonome avec PPO")
    print("=" * 60)
    
    # Créer les répertoires
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs(save_dir, exist_ok=True)
    os.makedirs(tensorboard_log, exist_ok=True)
    
    # Créer l'environnement
    print("\n📦 Création de l'environnement...")
    env = DummyVecEnv([create_env])
    env = VecNormalize(env, norm_obs=True, norm_reward=True, clip_obs=10.0)
    
    # Créer l'environnement d'évaluation
    print("📦 Création de l'environnement d'évaluation...")
    eval_env = DummyVecEnv([create_env])
    eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=False, clip_obs=10.0)
    
    # Configuration du modèle PPO
    print("\n🧠 Configuration du modèle PPO...")
    model = PPO(
        policy='MlpPolicy',
        env=env,
        learning_rate=3e-4,
        n_steps=2048,
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
        gae_lambda=0.95,
        clip_range=0.2,
        clip_range_vf=None,
        normalize_advantage=True,
        ent_coef=0.01,
        vf_coef=0.5,
        max_grad_norm=0.5,
        tensorboard_log=tensorboard_log,
        verbose=1,
        device='cpu'  # Utiliser 'cuda' si GPU disponible
    )
    
    # Configuration des callbacks
    print("\n⚙️  Configuration des callbacks...")
    
    # Callback pour sauvegarder périodiquement
    checkpoint_callback = CheckpointCallback(
        save_freq=10000,
        save_path=save_dir,
        name_prefix='nao_ppo',
        save_replay_buffer=False,
        save_vecnormalize=True
    )
    
    # Callback pour l'évaluation périodique
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=save_dir,
        log_path=log_dir,
        eval_freq=5000,
        n_eval_episodes=5,
        deterministic=True,
        render=False
    )
    
    callback_list = CallbackList([checkpoint_callback, eval_callback])
    
    # Entraînement
    print("\n🚀 Début de l'entraînement...")
    print(f"   Total timesteps: {total_timesteps:,}")
    print(f"   Device: {model.device}")
    print(f"   TensorBoard: tensorboard --logdir {tensorboard_log}")
    print("-" * 60)
    
    try:
        model.learn(
            total_timesteps=total_timesteps,
            callback=callback_list,
            log_interval=10,
            tb_log_name=f"PPO_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        
        # Sauvegarder le modèle final
        final_model_path = os.path.join(save_dir, 'nao_ppo_final')
        model.save(final_model_path)
        env.save(os.path.join(save_dir, 'vec_normalize_final.pkl'))
        
        print("\n" + "=" * 60)
        print("✅ Entraînement terminé avec succès!")
        print(f"   Modèle sauvegardé: {final_model_path}")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n⚠️  Entraînement interrompu par l'utilisateur")
        model.save(os.path.join(save_dir, 'nao_ppo_interrupted'))
        env.save(os.path.join(save_dir, 'vec_normalize_interrupted.pkl'))
    
    finally:
        env.close()
        eval_env.close()


def train_sac(total_timesteps=100000,
              log_dir='./logs',
              save_dir='./models',
              tensorboard_log='./tensorboard'):
    """
    Entraîne le NAO avec l'algorithme SAC (Soft Actor-Critic).
    
    Args:
        total_timesteps: Nombre total de pas d'entraînement
        log_dir: Répertoire pour les logs
        save_dir: Répertoire pour sauvegarder les modèles
        tensorboard_log: Répertoire pour TensorBoard
    """
    print("=" * 60)
    print("🤖 Entraînement NAO - Navigation Autonome avec SAC")
    print("=" * 60)
    
    # Créer les répertoires
    os.makedirs(log_dir, exist_ok=True)
    os.makedirs(save_dir, exist_ok=True)
    os.makedirs(tensorboard_log, exist_ok=True)
    
    # Créer l'environnement
    print("\n📦 Création de l'environnement...")
    env = DummyVecEnv([create_env])
    env = VecNormalize(env, norm_obs=True, norm_reward=True, clip_obs=10.0)
    
    # Créer l'environnement d'évaluation
    print("📦 Création de l'environnement d'évaluation...")
    eval_env = DummyVecEnv([create_env])
    eval_env = VecNormalize(eval_env, norm_obs=True, norm_reward=False, clip_obs=10.0)
    
    # Configuration du modèle SAC
    print("\n🧠 Configuration du modèle SAC...")
    model = SAC(
        policy='MlpPolicy',
        env=env,
        learning_rate=3e-4,
        buffer_size=100000,
        learning_starts=1000,
        batch_size=256,
        tau=0.005,
        gamma=0.99,
        train_freq=1,
        gradient_steps=1,
        tensorboard_log=tensorboard_log,
        verbose=1,
        device='cpu'
    )
    
    # Configuration des callbacks
    checkpoint_callback = CheckpointCallback(
        save_freq=10000,
        save_path=save_dir,
        name_prefix='nao_sac',
        save_replay_buffer=True,
        save_vecnormalize=True
    )
    
    eval_callback = EvalCallback(
        eval_env,
        best_model_save_path=save_dir,
        log_path=log_dir,
        eval_freq=5000,
        n_eval_episodes=5,
        deterministic=True
    )
    
    callback_list = CallbackList([checkpoint_callback, eval_callback])
    
    # Entraînement
    print("\n🚀 Début de l'entraînement...")
    print(f"   Total timesteps: {total_timesteps:,}")
    print(f"   Device: {model.device}")
    print(f"   TensorBoard: tensorboard --logdir {tensorboard_log}")
    print("-" * 60)
    
    try:
        model.learn(
            total_timesteps=total_timesteps,
            callback=callback_list,
            log_interval=10,
            tb_log_name=f"SAC_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        )
        
        # Sauvegarder le modèle final
        final_model_path = os.path.join(save_dir, 'nao_sac_final')
        model.save(final_model_path)
        env.save(os.path.join(save_dir, 'vec_normalize_final.pkl'))
        
        print("\n" + "=" * 60)
        print("✅ Entraînement terminé avec succès!")
        print(f"   Modèle sauvegardé: {final_model_path}")
        print("=" * 60)
        
    except KeyboardInterrupt:
        print("\n⚠️  Entraînement interrompu par l'utilisateur")
        model.save(os.path.join(save_dir, 'nao_sac_interrupted'))
        env.save(os.path.join(save_dir, 'vec_normalize_interrupted.pkl'))
    
    finally:
        env.close()
        eval_env.close()


def main():
    """Point d'entrée principal."""
    parser = argparse.ArgumentParser(description='Entraîner le NAO en navigation autonome')
    parser.add_argument('--algo', type=str, default='ppo', choices=['ppo', 'sac'],
                        help='Algorithme RL à utiliser (default: ppo)')
    parser.add_argument('--timesteps', type=int, default=100000,
                        help='Nombre total de pas d\'entraînement (default: 100000)')
    parser.add_argument('--log-dir', type=str, default='./logs',
                        help='Répertoire pour les logs (default: ./logs)')
    parser.add_argument('--save-dir', type=str, default='./models',
                        help='Répertoire pour sauvegarder les modèles (default: ./models)')
    parser.add_argument('--tensorboard-log', type=str, default='./tensorboard',
                        help='Répertoire pour TensorBoard (default: ./tensorboard)')
    
    args = parser.parse_args()
    
    print(f"\n{'='*60}")
    print(f"Configuration:")
    print(f"  Algorithme: {args.algo.upper()}")
    print(f"  Timesteps: {args.timesteps:,}")
    print(f"  Log dir: {args.log_dir}")
    print(f"  Save dir: {args.save_dir}")
    print(f"  TensorBoard: {args.tensorboard_log}")
    print(f"{'='*60}\n")
    
    if args.algo == 'ppo':
        train_ppo(
            total_timesteps=args.timesteps,
            log_dir=args.log_dir,
            save_dir=args.save_dir,
            tensorboard_log=args.tensorboard_log
        )
    elif args.algo == 'sac':
        train_sac(
            total_timesteps=args.timesteps,
            log_dir=args.log_dir,
            save_dir=args.save_dir,
            tensorboard_log=args.tensorboard_log
        )


if __name__ == '__main__':
    main()
