# Khushi Bot — Server Command Guide

## SSH Se Connect Karo (Pehla Step)
```
ssh -i "D:\secret\key-pair-aws.txt" ubuntu@16.171.42.193
```

---

## Bot Start / Stop / Restart
```bash
# Bot start karo
pm2 start ecosystem.config.js --update-env

# Bot stop karo
pm2 stop khushi-bot

# Bot restart karo
pm2 restart khushi-bot

# Bot ka status dekho
pm2 status

# Live logs dekho (Ctrl+C se bahar aao)
pm2 logs khushi-bot

# Last 20 lines logs dekho
pm2 logs khushi-bot --lines 20 --nostream

# PM2 save karo (server reboot ke baad auto start)
pm2 save
pm2 startup
```

---

## QR Code Scan (WhatsApp Connect Karna)
Sirf tab karo jab bot "not connected" dikhe ya session expire ho jaye.

```bash
# Step 1 - Bot band karo
pm2 stop khushi-bot

# Step 2 - Purana session delete karo
rm -rf /home/ubuntu/whatsapp-bot/.wwebjs_auth

# Step 3 - QR generate karo (PNG file banega)
cd /home/ubuntu/whatsapp-bot
node -e "
const { Client, LocalAuth } = require('whatsapp-web.js');
const QRCode = require('qrcode');
const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: { args: ['--no-sandbox','--disable-setuid-sandbox'], headless: true }
});
client.on('qr', async (qr) => {
  await QRCode.toFile('/home/ubuntu/whatsapp-bot/qr_code.png', qr, { width: 400 });
  console.log('QR READY - Ab apne PC pe download karo');
});
client.on('ready', () => { console.log('CONNECTED!'); process.exit(0); });
client.initialize();
setTimeout(() => process.exit(1), 90000);
"
```

```bash
# Step 4 - Apne PC pe (CMD mein) QR download karo
scp -i "D:\secret\key-pair-aws.txt" ubuntu@16.171.42.193:/home/ubuntu/whatsapp-bot/qr_code.png "D:\whatsaap ai\qr_code_new.png"
```

```bash
# Step 5 - QR scan karne ke baad bot phir start karo
pm2 start ecosystem.config.js --update-env
pm2 save
```

---

## Chat History Delete Karna (WhatsApp Unlink NAHI Hoga)
```bash
# Saari chat history delete karo
rm -rf /home/ubuntu/whatsapp-bot/chat_history/*

# Sirf 48 ghante purani files delete karo
find /home/ubuntu/whatsapp-bot/chat_history/ -mmin +2880 -delete

# Kitni files hain dekho
ls /home/ubuntu/whatsapp-bot/chat_history/ | wc -l

# Disk space check karo
df -h
```

> WhatsApp session safe rahega — sirf conversation history delete hoti hai.

---

## Disk Space Full Ho Jaye (Emergency)

### Step 1 — Pehle check karo kitna space hai
```bash
df -h
```
> Agar `Use%` 90% se zyada ho toh neeche wale steps follow karo.

### Step 2 — Quick cleanup (pehle yeh karo)
```bash
# PM2 logs clear karo
pm2 flush

# WhatsApp cache clear karo (session safe rahega)
rm -rf /home/ubuntu/whatsapp-bot/.wwebjs_cache

# Temp files delete karo
sudo rm -rf /tmp/*

# Journal logs compress karo
sudo journalctl --vacuum-size=50M

# Old system logs delete karo
sudo rm -f /var/log/syslog.1 /var/log/auth.log.1 /var/log/btmp.1

# NPM cache clear karo
npm cache clean --force

# Phir check karo
df -h
```

### Step 3 — Agar abhi bhi kam space ho (Snap cleanup)
```bash
# Purane disabled snap versions dekho
snap list --all

# Disabled snaps remove karo (disabled wale hi hataao)
sudo snap remove core22 --revision=<purana_revision>
sudo snap remove core24 --revision=<purana_revision>
sudo snap remove cups --revision=<purana_revision>
sudo snap remove snapd --revision=<purana_revision>

# Snapd cache bhi clear karo
sudo rm -rf /var/lib/snapd/cache/*

# Phir check karo
df -h
```
> **Note:** `snap list --all` mein jo `disabled` likha ho sirf unhe remove karo. Active wale mat hatao.

### Step 4 — Apport crash reports (aur space chahiye toh)
```bash
sudo rm -rf /var/lib/apport/coredump/*
df -h
```

### Target
> Disk `85% se neeche` aana chahiye — tab Chromium/Puppeteer sahi kaam karega aur bot stable rahega.

---

## Bot Connected Hai Ya Nahi Check Karo
```bash
pm2 logs khushi-bot --lines 30 --nostream | grep -E "ready|CONNECTED|error|QR"
```

- `Khushi Bot ready!` = Connected hai, sab theek ✅
- `WhatsApp not connected after 3 min` = QR scan karna padega ⚠️
- `QR READY` = QR file ban gayi, download karo 📱

---

## Server Reboot Ke Baad Bot Auto Start
```bash
# Ye ek baar chalaiye (pehli baar setup)
pm2 startup

# Jo command aaye use copy karke run karo, phir:
pm2 save
```

---

## Useful File Paths (Server Pe)

| Cheez | Path |
|-------|------|
| Bot files | `/home/ubuntu/whatsapp-bot/` |
| Chat history | `/home/ubuntu/whatsapp-bot/chat_history/` |
| WhatsApp session | `/home/ubuntu/whatsapp-bot/.wwebjs_auth/` |
| WhatsApp cache | `/home/ubuntu/whatsapp-bot/.wwebjs_cache/` |
| Error logs | `/home/ubuntu/.pm2/logs/khushi-bot-error.log` |
| Output logs | `/home/ubuntu/.pm2/logs/khushi-bot-out.log` |
| QR code image | `/home/ubuntu/whatsapp-bot/qr_code.png` |

---

## SSH Key Path (Apne PC Pe)
```
D:\secret\key-pair-aws.txt
```

## Server IP
```
16.171.42.193
```