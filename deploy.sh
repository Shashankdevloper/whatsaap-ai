#!/bin/bash
# Deploy script for Khushi Bot on AWS
# Run this on the AWS server after SSHing in

set -e

BOT_DIR="/home/ubuntu/whatsapp-bot"

echo "=== Khushi Bot Deploy ==="
cd "$BOT_DIR"

echo "[1] Pulling latest code..."
git pull origin master

echo "[2] Installing dependencies..."
npm install --production

echo "[3] Creating logs dir..."
mkdir -p logs

echo "[4] Restarting bot with PM2..."
pm2 restart khushi-bot 2>/dev/null || pm2 start ecosystem.config.js

echo "[5] Saving PM2 process list..."
pm2 save

echo "=== Deploy complete! ==="
pm2 status khushi-bot
