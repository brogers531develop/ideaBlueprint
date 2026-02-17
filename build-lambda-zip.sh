#!/usr/bin/env bash
set -euo pipefail

ZIP_NAME="lambda.zip"
BUILD_DIR=".lambda_build"

echo "Cleaning old build..."
rm -rf "$BUILD_DIR" "$ZIP_NAME"

mkdir -p "$BUILD_DIR"

echo "Copying required files..."
rsync -av \
  --exclude "__pycache__" \
  --exclude "*.pyc" \
  --exclude ".DS_Store" \
  --exclude ".git" \
  --exclude "node_modules" \
  --exclude "venv" \
  --exclude ".venv" \
  --exclude "*.zip" \
  ./lambda_handler.py ./orchestrator.py ./agents ./engine \
  "$BUILD_DIR"/

echo "Zipping..."
(
  cd "$BUILD_DIR"
  zip -r9 "../$ZIP_NAME" . \
    -x "*__pycache__*" "*.pyc" ".DS_Store"
)

echo "Done:"
ls -lh "$ZIP_NAME"
echo "Contents:"
unzip -l "$ZIP_NAME" | sed -n '1,120p'
