#!/usr/bin/env python3
"""
Script de test d'entraînement rapide avec l'environnement simplifié.
Permet de valider le pipeline complet sans dépendances ROS2.
"""

import os
import sys
from datetime import datetime

# Ajouter le chemin du package
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, VecNormalize
from stable_baselines3.common.callbacks import CheckpointCallback, EvalCallback
from stable_baselines3.common.monitor import Monitor

from nao_rl_env.envs.nao_simple_env import NAOSimpleEnv


def quick_train(timesteps=5000, use_tensorboard=True):
    """
    Entraînement rapide pour validation du pipeline.
    
    Args:
        timesteps: Nombre de pas d'entraînement (default: 5000)
        use_tensorboard: Activer TensorBoard
    """
    print("="*70)
    print("🚀 TEST D'ENTRAÎNEMENT RAPIDE - NAO Navigation")
    print("="*70)
    print(f"Environnement: NAOSimpleEnv (simulation pure Python)")
    print(f"Algorithme: PPO")
    print(f"Steps: {timesteps:,}")
    print(f"TensorBoard: {'Activé' if use_tensorboard else 'Désactivé'}")
    print("-"*70)
    
    # Créer répertoires
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    save_dir = f'./quick_test_{timestamp}'
    os.makedirs(save_dir, exist_ok=True)
    
    tensorboard_dir = f'{save_dir}/tensorboard' if use_tensorboard else None
    if tensorboard_dir:
        os.makedirs(tensorboard_dir, exist_ok=True)
    
    # Créer environnement
    print("\n📦 Création de l'environnement...")
    
    def make_env():
        env = NAOSimpleEnv(max_episode_steps=200)
        env = Monitor(env)
        return env
    
    env = DummyVecEnv([make_env])
    env = VecNormalize(env, norm_obs=True, norm_reward=True, clip_obs=10.0)
    
    # Créer modèle PPO (config simplifiée pour test rapide)
    print("🧠 Création du modèle PPO...")
    model = PPO(
        policy='MlpPolicy',
        env=env,
        learning_rate=3e-4,
        n_steps=512,  # Réduit pour test rapide
        batch_size=64,
        n_epochs=10,
        gamma=0.99,
        verbose=1,
        tensorboard_log=tensorboard_dir,
        device='cpu'
    )
    
    print(f"   Policy: {model.policy}")
    print(f"   Device: {model.device}")
    
    # Callbacks
    checkpoint_callback = CheckpointCallback(
        save_freq=max(1000, timesteps // 5),
        save_path=save_dir,
        name_prefix='nao_quick_test',
        save_vecnormalize=True
    )
    
    # Entraînement
    print(f"\n{'='*70}")
    print("🏋️  DÉBUT DE L'ENTRAÎNEMENT")
    print(f"{'='*70}")
    
    if use_tensorboard:
        print(f"\n💡 Pour voir les métriques en temps réel:")
        print(f"   tensorboard --logdir {tensorboard_dir}")
        print(f"   Puis ouvrir: http://localhost:6006\n")
    
    try:
        model.learn(
            total_timesteps=timesteps,
            callback=checkpoint_callback,
            log_interval=1,
            tb_log_name=f"Quick_Test_{timestamp}"
        )
        
        print(f"\n{'='*70}")
        print("✅ ENTRAÎNEMENT TERMINÉ AVEC SUCCÈS!")
        print(f"{'='*70}")
        
        # Sauvegarder le modèle final
        final_path = f'{save_dir}/nao_quick_test_final'
        model.save(final_path)
        env.save(f'{save_dir}/vec_normalize.pkl')
        
        print(f"\n📁 Fichiers sauvegardés dans: {save_dir}/")
        print(f"   - Modèle final: {final_path}.zip")
        print(f"   - VecNormalize: vec_normalize.pkl")
        
        # Test rapide du modèle
        print(f"\n{'='*70}")
        print("🧪 TEST DU MODÈLE ENTRAÎNÉ")
        print(f"{'='*70}")
        
        test_model(model, env, n_episodes=3)
        
        if use_tensorboard:
            print(f"\n💡 Visualiser les résultats:")
            print(f"   tensorboard --logdir {tensorboard_dir}")
        
        return model, env, save_dir
        
    except KeyboardInterrupt:
        print("\n⚠️  Entraînement interrompu par l'utilisateur")
        model.save(f'{save_dir}/nao_quick_test_interrupted')
        env.save(f'{save_dir}/vec_normalize_interrupted.pkl')
        return None, None, save_dir
    
    finally:
        env.close()


def test_model(model, env, n_episodes=3):
    """Test rapide du modèle entraîné."""
    
    successes = 0
    collisions = 0
    total_rewards = []
    
    for episode in range(n_episodes):
        obs = env.reset()
        episode_reward = 0
        done = False
        steps = 0
        
        while not done:
            action, _ = model.predict(obs, deterministic=True)
            obs, reward, done, info = env.step(action)
            episode_reward += reward[0]
            steps += 1
            
            if done[0]:
                reason = info[0].get('reason', 'unknown')
                if reason == 'goal_reached':
                    successes += 1
                    result = "✅"
                elif reason == 'collision':
                    collisions += 1
                    result = "💥"
                else:
                    result = "⏱️"
                
                print(f"   Épisode {episode+1}: {result} | "
                      f"Reward: {episode_reward:7.2f} | "
                      f"Steps: {steps:3d}")
                
                total_rewards.append(episode_reward)
                break
    
    print(f"\n📊 Résultats:")
    print(f"   Succès: {successes}/{n_episodes} ({100*successes/n_episodes:.0f}%)")
    print(f"   Collisions: {collisions}/{n_episodes}")
    print(f"   Reward moyen: {sum(total_rewards)/len(total_rewards):.2f}")


def baseline_test():
    """Test avec politique aléatoire (baseline)."""
    print("="*70)
    print("🎲 TEST BASELINE - Politique Aléatoire")
    print("="*70)
    
    env = NAOSimpleEnv(max_episode_steps=200)
    
    successes = 0
    rewards = []
    
    for episode in range(5):
        obs, _ = env.reset()
        episode_reward = 0
        done = False
        steps = 0
        
        while not done:
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            episode_reward += reward
            steps += 1
            done = terminated or truncated
            
            if done:
                if info.get('reason') == 'goal_reached':
                    successes += 1
                    result = "✅"
                else:
                    result = "❌"
                
                print(f"   Épisode {episode+1}: {result} | "
                      f"Reward: {episode_reward:7.2f} | Steps: {steps:3d}")
                rewards.append(episode_reward)
                break
    
    print(f"\n📊 Baseline:")
    print(f"   Succès: {successes}/5")
    print(f"   Reward moyen: {sum(rewards)/len(rewards):.2f}")
    print("="*70)
    
    env.close()


def main():
    """Point d'entrée."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Test rapide du pipeline d\'entraînement NAO'
    )
    parser.add_argument('--timesteps', type=int, default=5000,
                        help='Nombre de pas d\'entraînement (default: 5000)')
    parser.add_argument('--baseline', action='store_true',
                        help='Tester uniquement la baseline aléatoire')
    parser.add_argument('--no-tensorboard', action='store_true',
                        help='Désactiver TensorBoard')
    
    args = parser.parse_args()
    
    if args.baseline:
        baseline_test()
    else:
        quick_train(
            timesteps=args.timesteps,
            use_tensorboard=not args.no_tensorboard
        )


if __name__ == '__main__':
    main()
