#!/usr/bin/env python3
"""
Environnement Gymnasium pour la navigation autonome du robot NAO avec ROS2.
Intègre ROS2, Gazebo et apprentissage par renforcement.
"""

import numpy as np
import gymnasium as gym
from gymnasium import spaces
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist, Pose
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from std_srvs.srv import Empty
import time
import math


class NAONavigationEnv(gym.Env):
    """
    Environnement Gymnasium pour la navigation autonome du NAO.
    
    Observation:
        - Laser scan (distances aux obstacles)
        - Position relative à la cible
        - Vitesse actuelle
    
    Actions:
        - Vitesse linéaire (forward/backward)
        - Vitesse angulaire (rotation)
    
    Récompense:
        - Positive: progression vers la cible
        - Négative: collision, sortie de zone
        - Bonus: atteinte de la cible
    """
    
    metadata = {'render_modes': ['human']}
    
    def __init__(self, 
                 max_episode_steps=500,
                 goal_threshold=0.3,
                 collision_threshold=0.2,
                 max_linear_vel=0.5,
                 max_angular_vel=1.0):
        """
        Initialise l'environnement NAO.
        
        Args:
            max_episode_steps: Nombre max de pas par épisode
            goal_threshold: Distance pour considérer la cible atteinte (m)
            collision_threshold: Distance minimale aux obstacles (m)
            max_linear_vel: Vitesse linéaire maximale (m/s)
            max_angular_vel: Vitesse angulaire maximale (rad/s)
        """
        super().__init__()
        
        # Paramètres
        self.max_episode_steps = max_episode_steps
        self.goal_threshold = goal_threshold
        self.collision_threshold = collision_threshold
        self.max_linear_vel = max_linear_vel
        self.max_angular_vel = max_angular_vel
        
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
        
        # Variables d'état
        self.current_pos = None
        self.current_orientation = None
        self.current_vel = None
        self.goal_pos = None
        self.laser_scan = None
        self.step_count = 0
        self.previous_distance = None
        
        # Initialisation ROS2
        if not rclpy.ok():
            rclpy.init()
        
        self.node = NAOEnvNode(self)
        
        print("✅ NAONavigationEnv initialisé")
    
    def reset(self, seed=None, options=None):
        """
        Réinitialise l'environnement pour un nouvel épisode.
        
        Returns:
            observation: État initial
            info: Informations supplémentaires
        """
        super().reset(seed=seed)
        
        # Réinitialiser le compteur
        self.step_count = 0
        
        # Réinitialiser la simulation Gazebo
        self.node.reset_simulation()
        time.sleep(0.5)  # Attendre la stabilisation
        
        # Positionner le NAO à une position aléatoire
        self._spawn_nao()
        
        # Définir une nouvelle cible aléatoire
        self._generate_goal()
        
        # Collecter l'observation initiale
        observation = self._get_observation()
        
        # Initialiser la distance précédente
        self.previous_distance = self._calculate_distance_to_goal()
        
        info = {
            'episode': 0,
            'goal_pos': self.goal_pos,
            'start_pos': self.current_pos
        }
        
        return observation, info
    
    def step(self, action):
        """
        Exécute une action dans l'environnement.
        
        Args:
            action: [vitesse_lineaire, vitesse_angulaire]
        
        Returns:
            observation: Nouvel état
            reward: Récompense obtenue
            terminated: Épisode terminé (succès/échec)
            truncated: Épisode tronqué (timeout)
            info: Informations supplémentaires
        """
        self.step_count += 1
        
        # Appliquer l'action
        linear_vel = np.clip(action[0], -self.max_linear_vel, self.max_linear_vel)
        angular_vel = np.clip(action[1], -self.max_angular_vel, self.max_angular_vel)
        self.node.publish_velocity(linear_vel, angular_vel)
        
        # Attendre l'effet de l'action
        time.sleep(0.1)  # 10 Hz
        
        # Collecter la nouvelle observation
        observation = self._get_observation()
        
        # Calculer la récompense
        reward, terminated, info = self._calculate_reward()
        
        # Vérifier le timeout
        truncated = self.step_count >= self.max_episode_steps
        
        # Arrêter le robot si l'épisode est terminé
        if terminated or truncated:
            self.node.publish_velocity(0.0, 0.0)
        
        info['step'] = self.step_count
        
        return observation, reward, terminated, truncated, info
    
    def _get_observation(self):
        """Construit le vecteur d'observation."""
        # Attendre que les données soient disponibles
        max_wait = 50  # 5 secondes max
        wait_count = 0
        while (self.laser_scan is None or self.current_pos is None) and wait_count < max_wait:
            rclpy.spin_once(self.node, timeout_sec=0.1)
            wait_count += 1
        
        if self.laser_scan is None or self.current_pos is None:
            print("⚠️  Timeout: données non disponibles")
            return np.zeros(14, dtype=np.float32)
        
        # Réduire le laser scan à 10 rayons uniformément espacés
        laser_data = self._downsample_laser_scan(self.laser_scan, 10)
        
        # Distance et angle vers la cible
        distance_to_goal = self._calculate_distance_to_goal()
        angle_to_goal = self._calculate_angle_to_goal()
        
        # Vitesse actuelle
        vel_x = self.current_vel[0] if self.current_vel else 0.0
        vel_theta = self.current_vel[1] if self.current_vel else 0.0
        
        # Construire l'observation
        observation = np.concatenate([
            laser_data,
            [distance_to_goal, angle_to_goal, vel_x, vel_theta]
        ]).astype(np.float32)
        
        return observation
    
    def _calculate_reward(self):
        """
        Calcule la récompense basée sur l'état actuel.
        
        Returns:
            reward: Récompense numérique
            terminated: Booléen indiquant si l'épisode est terminé
            info: Dictionnaire d'informations
        """
        reward = 0.0
        terminated = False
        info = {'reason': 'ongoing'}
        
        # Vérifier collision
        if self._check_collision():
            reward = -100.0
            terminated = True
            info['reason'] = 'collision'
            print("💥 Collision détectée!")
            return reward, terminated, info
        
        # Calculer la distance actuelle à la cible
        current_distance = self._calculate_distance_to_goal()
        
        # Récompense pour progression vers la cible
        if self.previous_distance is not None:
            progress = self.previous_distance - current_distance
            reward += progress * 10.0  # Échelle x10
        
        self.previous_distance = current_distance
        
        # Vérifier si la cible est atteinte
        if current_distance < self.goal_threshold:
            reward += 200.0
            terminated = True
            info['reason'] = 'goal_reached'
            print(f"🎯 Cible atteinte! Distance: {current_distance:.2f}m")
            return reward, terminated, info
        
        # Pénalité pour être trop loin
        if current_distance > 10.0:
            reward = -50.0
            terminated = True
            info['reason'] = 'out_of_bounds'
            return reward, terminated, info
        
        # Petite pénalité temporelle pour encourager l'efficacité
        reward -= 0.1
        
        return reward, terminated, info
    
    def _check_collision(self):
        """Vérifie si le robot est en collision."""
        if self.laser_scan is None:
            return False
        
        min_distance = np.min(self.laser_scan)
        return min_distance < self.collision_threshold
    
    def _calculate_distance_to_goal(self):
        """Calcule la distance euclidienne à la cible."""
        if self.current_pos is None or self.goal_pos is None:
            return 0.0
        
        dx = self.goal_pos[0] - self.current_pos[0]
        dy = self.goal_pos[1] - self.current_pos[1]
        return math.sqrt(dx**2 + dy**2)
    
    def _calculate_angle_to_goal(self):
        """Calcule l'angle vers la cible par rapport à l'orientation du robot."""
        if self.current_pos is None or self.goal_pos is None or self.current_orientation is None:
            return 0.0
        
        dx = self.goal_pos[0] - self.current_pos[0]
        dy = self.goal_pos[1] - self.current_pos[1]
        
        angle_to_goal = math.atan2(dy, dx)
        angle_diff = angle_to_goal - self.current_orientation
        
        # Normaliser entre -pi et pi
        angle_diff = math.atan2(math.sin(angle_diff), math.cos(angle_diff))
        
        return angle_diff
    
    def _downsample_laser_scan(self, scan, num_rays):
        """Réduit le nombre de rayons du laser scan."""
        if len(scan) == 0:
            return np.zeros(num_rays)
        
        indices = np.linspace(0, len(scan) - 1, num_rays, dtype=int)
        return np.array([scan[i] for i in indices])
    
    def _spawn_nao(self):
        """Positionne le NAO à une position de départ aléatoire."""
        # Position aléatoire dans un carré de 4x4m
        x = np.random.uniform(-2.0, 2.0)
        y = np.random.uniform(-2.0, 2.0)
        theta = np.random.uniform(-np.pi, np.pi)
        
        # TODO: Implémenter le service de spawn/reset du NAO
        self.current_pos = [x, y]
        self.current_orientation = theta
        
        print(f"📍 NAO spawné à ({x:.2f}, {y:.2f}), θ={theta:.2f}")
    
    def _generate_goal(self):
        """Génère une nouvelle position cible aléatoire."""
        # Position cible dans un carré de 4x4m, différente du départ
        while True:
            x = np.random.uniform(-2.0, 2.0)
            y = np.random.uniform(-2.0, 2.0)
            
            # Vérifier que la cible est assez loin du départ
            if self.current_pos is not None:
                distance = math.sqrt((x - self.current_pos[0])**2 + (y - self.current_pos[1])**2)
                if distance > 1.5:  # Au moins 1.5m
                    break
            else:
                break
        
        self.goal_pos = [x, y]
        print(f"🎯 Nouvelle cible: ({x:.2f}, {y:.2f})")
    
    def close(self):
        """Nettoie les ressources."""
        if hasattr(self, 'node'):
            self.node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


class NAOEnvNode(Node):
    """
    Nœud ROS2 pour interfacer l'environnement avec ROS2/Gazebo.
    """
    
    def __init__(self, env):
        super().__init__('nao_env_node')
        self.env = env
        
        # Publisher pour les commandes de vitesse
        self.vel_publisher = self.create_publisher(
            Twist,
            '/cmd_vel',
            10
        )
        
        # Subscribers
        self.laser_subscription = self.create_subscription(
            LaserScan,
            '/scan',
            self.laser_callback,
            10
        )
        
        self.odom_subscription = self.create_subscription(
            Odometry,
            '/odom',
            self.odom_callback,
            10
        )
        
        # Client pour reset Gazebo
        self.reset_client = self.create_client(Empty, '/reset_simulation')
        
        self.get_logger().info("NAOEnvNode initialisé")
    
    def laser_callback(self, msg):
        """Callback pour les données du laser scan."""
        # Filtrer les valeurs infinies
        ranges = np.array(msg.ranges)
        ranges[np.isinf(ranges)] = msg.range_max
        self.env.laser_scan = ranges
    
    def odom_callback(self, msg):
        """Callback pour l'odométrie."""
        # Position
        self.env.current_pos = [
            msg.pose.pose.position.x,
            msg.pose.pose.position.y
        ]
        
        # Orientation (convertir quaternion en angle yaw)
        orientation_q = msg.pose.pose.orientation
        siny_cosp = 2.0 * (orientation_q.w * orientation_q.z + orientation_q.x * orientation_q.y)
        cosy_cosp = 1.0 - 2.0 * (orientation_q.y**2 + orientation_q.z**2)
        yaw = math.atan2(siny_cosp, cosy_cosp)
        self.env.current_orientation = yaw
        
        # Vitesse
        self.env.current_vel = [
            msg.twist.twist.linear.x,
            msg.twist.twist.angular.z
        ]
    
    def publish_velocity(self, linear, angular):
        """Publie une commande de vitesse."""
        msg = Twist()
        msg.linear.x = float(linear)
        msg.angular.z = float(angular)
        self.vel_publisher.publish(msg)
    
    def reset_simulation(self):
        """Réinitialise la simulation Gazebo."""
        if not self.reset_client.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn('Service reset_simulation non disponible')
            return
        
        request = Empty.Request()
        future = self.reset_client.call_async(request)
        rclpy.spin_until_future_complete(self, future, timeout_sec=2.0)


# Test de l'environnement
if __name__ == '__main__':
    print("🚀 Test de l'environnement NAO Navigation")
    
    env = NAONavigationEnv()
    
    try:
        # Test reset
        obs, info = env.reset()
        print(f"Observation initiale shape: {obs.shape}")
        print(f"Info: {info}")
        
        # Test quelques steps
        for i in range(5):
            action = env.action_space.sample()
            obs, reward, terminated, truncated, info = env.step(action)
            print(f"Step {i}: reward={reward:.2f}, terminated={terminated}, truncated={truncated}")
            
            if terminated or truncated:
                break
    
    except KeyboardInterrupt:
        print("\n⚠️  Interruption utilisateur")
    
    finally:
        env.close()
        print("✅ Environnement fermé")
