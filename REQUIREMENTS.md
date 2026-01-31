# Requirements for NAO RL Navigation Project

## System Requirements
- Ubuntu 24.04 LTS
- Python 3.12
- Git

## ROS2 Dependencies
```bash
# ROS2 Jazzy (LTS)
sudo apt install ros-jazzy-desktop
sudo apt install ros-jazzy-slam-toolbox
sudo apt install ros-jazzy-navigation2
sudo apt install ros-jazzy-nav2-bringup

# Build tools
sudo apt install python3-colcon-common-extensions
sudo apt install python3-rosdep
sudo apt install python3-vcstool
```

## Gazebo
```bash
# Gazebo Harmonic
sudo apt install gz-harmonic

# ROS2-Gazebo bridge
sudo apt install ros-jazzy-ros-gz
```

## Python Dependencies (Virtual Environment)
```bash
# Create virtual environment
python3 -m venv ~/nao_rl_env
source ~/nao_rl_env/bin/activate

# Install RL packages
pip install gymnasium==1.2.2
pip install stable-baselines3==2.7.0
pip install torch==2.9.0+cpu torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install tensorboard==2.20.0
pip install matplotlib
pip install numpy
pip install pyyaml
```

## Installation Script
See `QUICKSTART.md` for step-by-step installation guide.

## Verification
```bash
# Check installation
cd ~/nao_rl_ws/src/nao_rl_env
python3 scripts/check_installation.py
```
