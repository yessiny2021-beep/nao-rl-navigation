#!/bin/bash
# Script to install NAO meshes into the workspace

SOURCE_MESHES_DIR="${1:-.}"
DEST_MESHES_DIR="/home/yessin/ros2_ws/src/nao_meshes/meshes"

if [ ! -d "$SOURCE_MESHES_DIR" ]; then
    echo "Error: Source directory $SOURCE_MESHES_DIR not found"
    exit 1
fi

echo "Copying meshes from $SOURCE_MESHES_DIR to $DEST_MESHES_DIR..."
cp -r "$SOURCE_MESHES_DIR"/* "$DEST_MESHES_DIR/" 2>/dev/null

if [ $? -eq 0 ]; then
    echo "✓ Meshes copied successfully!"
    echo "Rebuilding nao_meshes package..."
    cd /home/yessin/ros2_ws
    colcon build --packages-select nao_meshes nao_description
    echo "✓ Build complete! Launch with: ros2 launch nao_description display.launch.py"
else
    echo "Error copying meshes. Please check:"
    echo "  1. Source directory: $SOURCE_MESHES_DIR"
    echo "  2. Mesh files exist (*.dae, *.stl)"
    echo "  3. Permissions are correct"
fi
