#!/usr/bin/env bash
set -e

INSTALL_DIR="$HOME/.local/bin"
mkdir -p "$INSTALL_DIR"

echo "Downloading rename3d..."
curl -fsSL "https://raw.githubusercontent.com/Namrah-87/rename3d/refs/heads/main/rename3d.py" -o "$INSTALL_DIR/rename3d"
chmod +x "$INSTALL_DIR/rename3d"

# Add ~/.local/bin to PATH in ~/.zshrc if not already present
if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
  echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.zshrc"
  echo "Added $INSTALL_DIR to ~/.zshrc"
fi

echo "Installed! Restart Terminal or run 'source ~/.zshrc', then use: rename3d <file>"
