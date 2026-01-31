#!/usr/bin/env python3
"""
Version simplifiée de l'environnement NAO pour tester le pipeline RL.
Ne nécessite pas ROS2/Gazebo, utilise une simulation interne simple.
"""

import numpy as np
import gymnasium as gym
from gymnasium import spaces
import math


class NAOSimpleEnv(gym.Env):
    """
    Environnement NAO simplifié pour tests rapides.
    
    Simule un robot se déplaçant dans un plan 2D avec des obstacles simples.
    Pas de dépendance ROS2/Gazebo - pure simulation Python.
    """
    
    metadata = {'render_modes': ['human']}
    
    def __init__(self, 
                 max_episode_steps=500,
                 goal_threshold=0.3,
                 collision_threshold=0.2,
                 max_linear_vel=0.5,
                 max_angular_vel=1.0,
                 dt=0.1):
        """
        Initialise l'environnement simplifié.
        
        Args:
            max_episode_steps: Nombre max de pas par épisode
            goal_threshold: Distance pour considérer la cible atteinte (m)
            collision_threshold: Distance minimale aux obstacles (m)
            max_linear_vel: Vitesse linéaire maximale (m/s)
            max_angular_vel: Vitesse angulaire maximale (rad/s)
            dt: Pas de temps simulation (s)
        """
        super().__init__()
        
        # Paramètres
        self.max_episode_steps = max_episode_steps
        self.goal_threshold = goal_threshold
        self.collision_threshold = collision_threshold
        self.max_linear_vel = max_linear_vel
        self.max_angular_vel = max_angular_vel
        self.dt = dt
        
        # Espace d'actions: [vitesse_lineaire, vitesse_angulaire]
        self.action_space = spaces.Box(
            low=np.array([-max_linear_vel, -max_angular_vel]),
            high=np.array([max_linear_vel, max_angular_vel]),
            dtype=np.float32
        )
        
        # Espace d'observations
        # [laser_scan (10 rayons), distance_to_goal, angle_to_goal, vel_x, vel_theta]
        self.observation_space = spaces.Box(
            low=np.array([0.0]*10 + [-np.inf, -np.pi, -max_linear_vel, -max_angular_vel]),
            high=np.array([10.0]*10 + [np.inf, np.pi, max_linear_vel, max_angular_vel]),
            dtype=np.float32
        )
        
        # État du robot [x, y, theta, vx, vtheta]
        self.robot_state = np.zeros(5)
        self.goal_pos = np.array([0.0, 0.0])
        
        # Obstacles statiques (cercles: [x, y, rayon])
        self.obstacles = np.array([
            [1.5, 1.0, 0.3],
            [-1.5, -1.0, 0.3],
            [0.0, 2.0, 0.4],
            [-2.0, 0.5, 0.25],
            [1.0, -1.5, 0.35]
        ])
        
        # Statistiques
        self.step_count = 0
        self.previous_distance = None
        self.episode_count = 0
        
        print("✅ NAOSimpleEnv initialisé (mode simulation pure)")
    
    def reset(self, seed=None, options=None):
        """Réinitialise l'environnement."""
        super().reset(seed=seed)
        
        self.step_count = 0
        self.episode_count += 1
        
        # Position initiale aléatoire
        self.robot_state = np.array([
            np.random.uniform(-2.5, 2.5),  # x
            np.random.uniform(-2.5, 2.5),  # y
            np.random.uniform(-np.pi, np.pi),  # theta
            0.0,  # vx
            0.0   # vtheta
        ])
        
        # Position cible aléatoire (loin du départ)
        while True:
            self.goal_pos = np.array([
                np.random.uniform(-2.5, 2.5),
                np.random.uniform(-2.5, 2.5)
            ])
            
            distance = np.linalg.norm(self.goal_pos - self.robot_state[:2])
            if distance > 1.5:  # Au moins 1.5m de distance
                break
        
        self.previous_distance = self._calculate_distance_to_goal()
        
        observation = self._get_observation()
        info = {
            'episode': self.episode_count,
            'goal_pos': self.goal_pos.copy(),
            'start_pos': self.robot_state[:2].copy()
        }
        
        return observation, info
    
    def step(self, action):
        """Exécute une action."""
        self.step_count += 1
        
        # Limiter l'action
        linear_vel = np.clip(action[0], -self.max_linear_vel, self.max_linear_vel)
        angular_vel = np.clip(action[1], -self.max_angular_vel, self.max_angular_vel)
        
        # Mettre à jour les vitesses
        self.robot_state[3] = linear_vel
        self.robot_state[4] = angular_vel
        
        # Intégration cinématique simple (modèle différentiel)
        x, y, theta = self.robot_state[:3]
        
        # Nouvelle position
        x_new = x + linear_vel * np.cos(theta) * self.dt
        y_new = y + linear_vel * np.sin(theta) * self.dt
        theta_new = theta + angular_vel * self.dt
        
        # Normaliser theta entre -pi et pi
        theta_new = np.arctan2(np.sin(theta_new), np.cos(theta_new))
        
        # Mettre à jour l'état
        self.robot_state[:3] = [x_new, y_new, theta_new]
        
        # Observer
        observation = self._get_observation()
        
        # Calculer récompense
        reward, terminated, info = self._calculate_reward()
        
        # Vérifier timeout
        truncated = self.step_count >= self.max_episode_steps
        
        info['step'] = self.step_count
        
        return observation, reward, terminated, truncated, info
    
    def _get_observation(self):
        """Construit l'observation."""
        # Simuler un laser scan (10 rayons)
        laser_ranges = self._simulate_laser_scan(num_rays=10, max_range=10.0)
        
        # Distance et angle vers la cible
        distance_to_goal = self._calculate_distance_to_goal()
        angle_to_goal = self._calculate_angle_to_goal()
        
        # Vitesses
        vel_x = self.robot_state[3]
        vel_theta = self.robot_state[4]
        
        observation = np.concatenate([
            laser_ranges,
            [distance_to_goal, angle_to_goal, vel_x, vel_theta]
        ]).astype(np.float32)
        
        return observation
    
    def _simulate_laser_scan(self, num_rays, max_range):
        """
        Simule un laser scan en calculant les distances aux obstacles.
        """
        x, y, theta = self.robot_state[:3]
        ranges = []
        
        # Angles des rayons (de -90° à +90° devant le robot)
        angles = np.linspace(-np.pi/2, np.pi/2, num_rays)
        
        for angle in angles:
            # Angle global du rayon
            ray_angle = theta + angle
            
            # Vecteur direction du rayon
            ray_dir = np.array([np.cos(ray_angle), np.sin(ray_angle)])
            
            min_distance = max_range
            
            # Vérifier intersection avec chaque obstacle
            for obstacle in self.obstacles:
                obs_x, obs_y, obs_radius = obstacle
                
                # Distance au centre de l'obstacle
                to_obstacle = np.array([obs_x - x, obs_y - y])
                
                # Projection sur le rayon
                projection = np.dot(to_obstacle, ray_dir)
                
                if projection > 0:  # Obstacle devant
                    # Point le plus proche sur le rayon
                    closest_point = np.array([x, y]) + projection * ray_dir
                    
                    # Distance entre ce point et le centre de l'obstacle
                    distance_to_center = np.linalg.norm(
                        closest_point - np.array([obs_x, obs_y])
                    )
                    
                    if distance_to_center < obs_radius:
                        # Intersection! Calculer distance exacte
                        distance_to_surface = projection - np.sqrt(
                            obs_radius**2 - distance_to_center**2
                        )
                        min_distance = min(min_distance, max(0.0, distance_to_surface))
            
            # Vérifier limites du monde (-5m à +5m)
            world_limit = 5.0
            for dx, dy in [(1,0), (-1,0), (0,1), (0,-1)]:
                if dx * ray_dir[0] + dy * ray_dir[1] > 0:
                    if dx != 0:
                        t = (dx * world_limit - x) / ray_dir[0]
                    else:
                        t = (dy * world_limit - y) / ray_dir[1]
                    
                    if t > 0:
                        min_distance = min(min_distance, t)
            
            ranges.append(min_distance)
        
        return np.array(ranges, dtype=np.float32)
    
    def _calculate_reward(self):
        """Calcule la récompense."""
        reward = 0.0
        terminated = False
        info = {'reason': 'ongoing'}
        
        # Vérifier collision
        if self._check_collision():
            reward = -100.0
            terminated = True
            info['reason'] = 'collision'
            return reward, terminated, info
        
        # Distance actuelle
        current_distance = self._calculate_distance_to_goal()
        
        # Récompense pour progression
        if self.previous_distance is not None:
            progress = self.previous_distance - current_distance
            reward += progress * 10.0
        
        self.previous_distance = current_distance
        
        # Vérifier si cible atteinte
        if current_distance < self.goal_threshold:
            reward += 200.0
            terminated = True
            info['reason'] = 'goal_reached'
            return reward, terminated, info
        
        # Vérifier hors limites
        x, y = self.robot_state[:2]
        if abs(x) > 5.0 or abs(y) > 5.0:
            reward = -50.0
            terminated = True
            info['reason'] = 'out_of_bounds'
            return reward, terminated, info
        
        # Pénalité temporelle
        reward -= 0.1
        
        return reward, terminated, info
    
    def _check_collision(self):
        """Vérifie collision avec obstacles."""
        x, y = self.robot_state[:2]
        robot_radius = 0.15  # Rayon du robot
        
        for obstacle in self.obstacles:
            obs_x, obs_y, obs_radius = obstacle
            distance = np.sqrt((x - obs_x)**2 + (y - obs_y)**2)
            
            if distance < (robot_radius + obs_radius + self.collision_threshold):
                return True
        
        return False
    
    def _calculate_distance_to_goal(self):
        """Distance euclidienne à la cible."""
        return np.linalg.norm(self.goal_pos - self.robot_state[:2])
    
    def _calculate_angle_to_goal(self):
        """Angle vers la cible."""
        dx = self.goal_pos[0] - self.robot_state[0]
        dy = self.goal_pos[1] - self.robot_state[1]
        
        angle_to_goal = np.arctan2(dy, dx)
        angle_diff = angle_to_goal - self.robot_state[2]
        
        # Normaliser entre -pi et pi
        angle_diff = np.arctan2(np.sin(angle_diff), np.cos(angle_diff))
        
        return angle_diff
    
    def render(self):
        """Affichage (non implémenté)."""
        pass
    
    def close(self):
        """Nettoyage."""
        pass


# Test rapide
if __name__ == '__main__':
    print("🚀 Test NAOSimpleEnv")
    
    env = NAOSimpleEnv()
    
    # Test reset
    obs, info = env.reset()
    print(f"✅ Reset OK - Observation shape: {obs.shape}")
    print(f"   Goal: {info['goal_pos']}")
    print(f"   Start: {info['start_pos']}")
    
    # Test quelques steps
    total_reward = 0
    for i in range(10):
        action = env.action_space.sample()
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += reward
        
        if terminated or truncated:
            print(f"   Episode terminé au step {i}: {info['reason']}")
            break
    
    print(f"✅ Steps OK - Reward total: {total_reward:.2f}")
    env.close()
    print("✅ Test terminé avec succès!")
