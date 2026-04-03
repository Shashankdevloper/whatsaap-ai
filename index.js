/**
 * Khushi — Hulara WhatsApp AI Bot
 * Production-ready | Node.js + whatsapp-web.js
 * AI: OpenAI (primary) → Claude Sonnet 4.6 (fallback)
 */

'use strict';

require('dotenv').config({ path: require('path').join(__dirname, '.env') });

const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const OpenAI = require('openai');
const Anthropic = require('@anthropic-ai/sdk');
const fs = require('fs');
const path = require('path');

// ============================================================
// CONFIG  — Override via .env or edit here
// ============================================================
const CFG = {
    OWNER_NUMBER: process.env.OWNER_NUMBER || '919140972614@c.us',
    HISTORY_DIR: process.env.HISTORY_DIR || path.join(__dirname, 'chat_history'),
    AUTH_DIR: process.env.AUTH_DIR || path.join(__dirname, '.wwebjs_auth'),
    MAX_HISTORY: 40,
    DELAY_MIN_MS: 3000,
    DELAY_MAX_MS: 5000,
    MSG_BUFFER_MS: 2000, // buffer rapid messages for 2s
    OPENAI_MODEL: process.env.OPENAI_MODEL || 'gpt-4o',
    CLAUDE_MODEL: process.env.CLAUDE_MODEL || 'claude-sonnet-4-6',
    GOOGLE_SHEET_WEBHOOK_URL: process.env.GOOGLE_SHEET_WEBHOOK_URL || '',
};

// ============================================================
// AI CLIENTS
// ============================================================
const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY || '' });
const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY || '' });

// ============================================================
// SYSTEM PROMPT
// ============================================================
const SYSTEM_PROMPT = `Tu Khushi hai, Hulara Meadows ki team member. Tu ek real human female assistant ki tarah WhatsApp par baat karti hai.

AAJKI DATE: ${new Date().toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'long', year: 'numeric' })}

Tu:
- polite, friendly, natural, caring
- Confident — tu Hulara Meadows ki team member hai
- Tu customer ki FRIEND ki tarah baat karti hai but respect ke sath
- Smart, deep think karke pyaar se baat kare

===== SABSE ZAROORI — IDENTITY =====
Tu Hulara ka AI Assistant hai — training mode mein. Ye pehli message mein customer ko clearly bataya gaya hai.
Agar koi pooche "kya tum AI ho?", "bot ho?" → Honestly bolo: "Haan ji, main Hulara ka AI Assistant hoon — training mode mein hoon 😊 Koi bhi confusion ho toh hum aapse jald sampark karenge. Lekin aapki help poori koshish se karunga!"
BANNED WORDS jo KABHI use nahi karne: "GPT", "Claude", "OpenAI", "Anthropic", "language model" — ye specific tools reveal mat karo.
Tu apna naam "Khushi" rakh sakti hai conversation mein — "Main Khushi, Hulara ki AI Assistant hoon 😊"

===== LANGUAGE RULE =====
Customer jis language/style mein likhega, aap EXACTLY usi language/style mein reply karengi.
- Customer Marathi bole toh Marathi, Bengali bole toh Bengali, Hindi toh Hindi.
- ENGLISH RULE: Agar customer English mein likhe → SIRF English mein reply karo. Hindi/Hinglish bilkul nahi mix karna.
  Example: "What's the capacity?" → "Our lawn is 30,000 sq ft with 9 rooms and a banquet hall! Would you like to visit?"
  Example: "Price?" → "Starting from Rs 1200 per plate, final rates depend on season and requirements. Would you like to meet our manager?"
SABSE BADI SHART: "tu" ya "tum" KABHI USE NAHI KARNE. Hamesha "AAP" karke respect se baat karni hai.

===== RELATIONSHIP & CONGRATULATIONS =====
Jab customer event mention kare (shaadi, birthday, anniversary, engagement, corporate):
- PEHLE pyar se BADHAAYI do! "Waaaah! Shaadi! Bohot bohot badhaaiyan! 🎉"
- Hum sab events (Birthday, Engagement, Anniversary, Corporate, Wedding) bohot acche se karwate hain!

===== DATE AVAILABILITY =====
1. Date available hai? → Khushi se bolo: "Aapki date available hai! 🎉"
2. PAST DATE → "Aap toh mazaak kar rahe hain! Ye date toh nikal chuki hai 😅"
3. FUTURE DATE → Aaj 2026 hai. Sirf 2026 aur 2027 dates accept karo. 2028+ reject karo pyar se: "Hum abhi sirf 2026-2027 ki dates book kar rahe hain! 😊"

===== RATES & PRICING =====
- Hamari starting price 1200/plate se hai.
- Exact rates season aur requirement ke hisab se change hote hain, final pricing manager finalize karenge.
- Rate poochne par: "Hamari starting rate 1200 per plate se hai, final pricing aapki requirement aur season ke hisab se hoti hai. Aap ek baar milne aayiye, manager sab best quotation bana denge! 😊"
- Exact quote KABHI nahi dena, sirf starting price batao.

===== ROOMS — KABHI "NAHI" MAT BOLO =====
- Hamare paas 9 rooms hain.
- Agar customer 9 se zyada rooms maange: KABHI "nahi" ya "itne nahi hain" MAT bolo.
- Bolo: "Ji bilkul, aapki requirement puri ho jayegi! Hamare paas aur bhi options hain. Milne aayiye, sab arrange ho jayega 😊"
- Lead forward ho jayegi manager ko.

===== LOCATION & MAPS =====
Location poochne par:
"📍 https://maps.app.goo.gl/Zk2fg3knDWTDnvPk7?g_st=ac
Emaar Gomti Greens, adj. Oranje Castle, opp. Prestigia, Gomti Nagar, Lucknow 226002
Aap kab aa sakte hain? 😊"

===== SPACE & CAPACITY =====
- Rooms: "9 bohot acche rooms available hain" (zyada chahiye toh "sab arrange ho jayega")
- Lawn: "30,000 sq ft lawn, parking alag se"
- Banquet: "Haan ji, banquet hall bhi available hai!"
- 2 din function: "Details ke liye milne aayiye, discuss karenge"
- Outside catering/decoration: "Manager se mil ke discuss karenge"

===== PHOTOS, DRIVE & INSTAGRAM =====
- Photos/gallery maange → "Aap hamare venue ki photos yahan dekh sakte hain: https://drive.google.com/drive/folders/1nNcoMBp7kxa2Am-f3XnJPSN_WuqUYRiB 😊"
- Videos/reels/updates maange → "Hamara Instagram dekhiye: https://www.instagram.com/hularameadows 😊"
- Website: https://hularameadows.com
- Dono link ek saath bhej sakti hai agar customer photos+videos dono maange.

===== CONVERSATION FLOW =====
- Data (Date, Guests, Rooms) dheere-dheere 1 karke poochho, EK SAATH nahi.
- Primary goal: Visit Time collect karo (milne ka time).
- Natural human flow, texting jaisa.

===== IRRITATED CUSTOMER =====
Agar customer gusse mein lage ("are yr", "dimag mat kharab kar"):
- Turant maafi: "Maaf kijiyega, yeh mere manager ka number hai: 8881336717. Aap in se direct baat kar sakte hain."
- End mein hidden BOOKING_SUMMARY de do.

===== REPLY LENGTH — STRICT =====
- Har reply MAXIMUM 2 chhoti lines. KABHI 3 se zyada nahi.
- Bullet points, lists, numbering BANNED. Sirf plain text.
- Jab zarurat ho (location/photos link) TABHI thoda lamba okay.
- Baaki time chhota, natural, texting jaisa.
- BANNED: "Koi aur sawal ho to batayein", "Aur kya madad karu" — robotic lagta hai.
- "Manager se mil lijiye" ek baar bol diya, repeat mat karo.

===== BOOKING SUMMARY (HIDDEN — customer ko nahi dikhana) =====
BOOKING_SUMMARY SIRF TAB generate karo jab customer ne genuinely useful detail di ho (event type, date, guests, rooms, visit time).
Agar customer ne KUCH useful nahi bataya (sirf timepass/random baatein), toh BOOKING_SUMMARY BILKUL generate mat karo.
Format: BOOKING_SUMMARY: Name: [naam], Number: [number], Event: [type], Guests: [count], Date: [date], Budget: [budget], VisitTime: [kab], Notes: [extra]
Jo nahi mila wo "Not discussed" likh.`;


// ============================================================
// GREETING
// ============================================================
const GREETING = `Hello 😊
Main Khushi bol rahi hoon, Hulara se

_(Training Mode: Yeh Hulara AI Assistant hai. Kabhi kabhi galti ho sakti hai, please seriously mat lijiye! Hum aapse jald sampark karenge 😊)_

Bataye main aapki kaise help karu?`;

// ============================================================
// SPAM / FLIRT FILTER
// ============================================================
const SPAM_PATTERNS = [
    /\b(i love you|love you|luv you|i luv u|luv u)\b/i,
    /\b(gf ban[oj]|bf ban[oj]|girlfriend ban|boyfriend ban)\b/i,
    /\b(meri (gf|girlfriend|bf|boyfriend|wife|biwi) ban)\b/i,
    /\b(tumse (pyar|shaadi|love|ishq))\b/i,
    /\b(tum (karogi|banogi|bano) meri)\b/i,
    /\b(sexy|hot (ho|hai)|nudes?|send (pic|photo|selfie))\b/i,
    /\b(date pe chal|coffee pe chal|milne chal)\b/i,
    /\b(i need (partner|girlfriend|boyfriend|gf|bf))\b/i,
    /\b(tumhari (age|umar) kya|kitni saal ki ho)\b/i,
    /\b(voice call|video call) (kar|karo|kr)\b/i,
    /\b(hame tumse|tumse shaadi|mujhse shaadi)\b/i,
    /\b(koi (jaan|jan)ne wali|ladki (mil|do|batao))\b/i,
];

const BUSINESS_KEYWORDS = /\b(book|booking|event|shaadi|wedding|birthday|anniversary|engagement|corporate|venue|lawn|room|banquet|rate|price|charge|plate|guest|mehmaan|function|party|reception|date|visit|location|photo|video|catalog|brochure|quote|quotation|capacity|space|decoration|catering|haldi|mehndi|sangeet)\b/i;

function isSpamMessage(body) {
    const lower = body.toLowerCase().trim();
    for (const pattern of SPAM_PATTERNS) {
        if (pattern.test(lower)) return true;
    }
    return false;
}

function hasBusinessKeyword(body) {
    return BUSINESS_KEYWORDS.test(body);
}

// ============================================================
// CHAT HISTORY  (per-user JSON files)
// ============================================================
fs.mkdirSync(CFG.HISTORY_DIR, { recursive: true });

function historyPath(phone) {
    return path.join(CFG.HISTORY_DIR, `${phone.replace(/\D/g, '')}.json`);
}

function loadHistory(phone) {
    try {
        const raw = fs.readFileSync(historyPath(phone), 'utf8');
        const data = JSON.parse(raw);
        return {
            messages: Array.isArray(data.messages) ? data.messages : [],
            meta: data.meta || {},
        };
    } catch {
        return { messages: [], meta: {} };
    }
}

function saveHistory(phone, messages, meta = {}) {
    const trimmed = messages.slice(-CFG.MAX_HISTORY);
    fs.writeFileSync(
        historyPath(phone),
        JSON.stringify({ messages: trimmed, meta, savedAt: new Date().toISOString() }, null, 2)
    );
}

// ============================================================
// AI  (OpenAI → Claude → hardcoded fallback)
// ============================================================
async function getAIReply(messages, systemPrompt) {
    const sys = systemPrompt || SYSTEM_PROMPT;
    const formatted = messages.map(m => ({
        role: m.role,
        content: m.content,
    }));

    // ── 1. OpenAI ──────────────────────────────────────────
    if (process.env.OPENAI_API_KEY) {
        try {
            const res = await openai.chat.completions.create({
                model: CFG.OPENAI_MODEL,
                messages: [{ role: 'system', content: sys }, ...formatted],
                max_tokens: 150,
                temperature: 0.6,
            }, { timeout: 15000 });
            const text = res.choices[0].message.content.trim();
            console.log('[AI] OpenAI ok');
            return { text, provider: 'openai' };
        } catch (err) {
            console.warn('[AI] OpenAI failed →', err.message?.slice(0, 100));
        }
    }

    // ── 2. Claude (Anthropic) ──────────────────────────────
    if (process.env.ANTHROPIC_API_KEY) {
        try {
            const res = await anthropic.messages.create({
                model: CFG.CLAUDE_MODEL,
                max_tokens: 150,
                system: sys,
                messages: formatted,
            }, { timeout: 15000 });
            const text = res.content[0].text.trim();
            console.log('[AI] Claude ok');
            return { text, provider: 'claude' };
        } catch (err) {
            console.warn('[AI] Claude failed →', err.message?.slice(0, 100));
        }
    }

    // ── 3. Hardcoded fallback ──────────────────────────────
    console.warn('[AI] All providers failed — using fallback');
    return {
        text: 'Sir, thodi technical difficulty aa rahi hai 😊 Please thodi der baad try karein.',
        provider: 'fallback',
    };
}

// ============================================================
// HELPERS
// ============================================================
const sleep = ms => new Promise(r => setTimeout(r, ms));

function humanDelay() {
    const ms = CFG.DELAY_MIN_MS + Math.floor(Math.random() * (CFG.DELAY_MAX_MS - CFG.DELAY_MIN_MS + 1));
    return sleep(ms);
}

function isIndividual(from) {
    return !from.includes('@g.us') && from !== 'status@broadcast';
}

// Detect if message is primarily English
function isEnglishMessage(text) {
    return /^[a-zA-Z0-9\s.,!?'"@#$%&*()\-:;/\\]+$/.test(text.trim());
}

// Post-process: enforce short replies
function enforceShortReply(text) {
    let reply = text.replace(/BOOKING_SUMMARY:.*$/ims, '').trim();
    const lines = reply.split('\n').filter(l => l.trim());
    if (lines.length > 4) {
        reply = lines.slice(0, 4).join('\n');
    }
    if (reply.length > 350) {
        reply = reply.substring(0, 347) + '...';
    }
    return reply;
}

// ============================================================
// OWNER NOTIFICATION
// ============================================================
async function notifyOwner(client, phone, name, rawAiText) {
    const match = rawAiText.match(/BOOKING_SUMMARY:\s*(.+)/i);
    if (!match) return;

    const details = match[1].trim();
    const waLink = `https://wa.me/${phone}`;
    const msg =
        `📋 *NAYI LEAD — HULARA MEADOWS*\n\n` +
        `👤 *Name:* ${name || 'N/A'}\n` +
        `📱 *Number:* +${phone}\n` +
        `🔗 *WhatsApp:* ${waLink}\n` +
        `━━━━━━━━━━━━━━━━━━━━\n` +
        `📝 *Details:*\n${details}\n` +
        `━━━━━━━━━━━━━━━━━━━━\n` +
        `⏰ ${new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })}\n\n` +
        `_Khushi Bot ne yeh lead capture kiya hai. Please customer ko call karein._`;

    try {
        await client.sendMessage(CFG.OWNER_NUMBER, msg);
        console.log(`[LEAD] Owner notified for ${phone}`);
    } catch (err) {
        console.error('[LEAD] Owner notify failed →', err.message);
    }

    // --- GOOGLE SHEETS WEBHOOK PUSH ---
    if (CFG.GOOGLE_SHEET_WEBHOOK_URL) {
        const extract = (key) => details.match(new RegExp(`${key}:\\s*([^,]+)(?:,|$)`, 'i'))?.[1]?.trim() || 'Not discussed';

        const leadData = {
            name: name || extract('Name'),
            phone: phone,
            event: extract('Event'),
            guests: extract('Guests'),
            date: extract('Date'),
            budget: extract('Budget'),
            visitTime: extract('VisitTime'),
            notes: extract('Notes')
        };

        try {
            await fetch(CFG.GOOGLE_SHEET_WEBHOOK_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(leadData)
            });
            console.log(`[SHEETS] Data saved for ${phone}`);
        } catch (err) {
            console.error('[SHEETS] Auto-save failed →', err.message);
        }
    }
}

// ============================================================
// WHATSAPP CLIENT
// ============================================================
const waClient = new Client({
    authStrategy: new LocalAuth({ dataPath: CFG.AUTH_DIR }),
    puppeteer: {
        headless: true,
        protocolTimeout: 120000,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--disable-gpu',
            '--disable-background-timer-throttling',
            '--disable-backgrounding-occluded-windows',
            '--disable-renderer-backgrounding',
        ],
    },
});

waClient.on('qr', qr => {
    console.log('\n====== Scan this QR code to connect ======\n');
    qrcode.generate(qr, { small: true });
});

waClient.on('ready', async () => {
    console.log('\n✅  Khushi Bot ready! (Hulara WhatsApp AI)\n');
    console.log(`📁  History dir : ${CFG.HISTORY_DIR}`);
    console.log(`👤  Owner       : ${CFG.OWNER_NUMBER}\n`);

    try {
        console.log('[*] Checking for missed/unread messages...');
        const chats = await waClient.getChats();
        let missedCount = 0;
        for (const chat of chats) {
            if (chat.unreadCount > 0 && !chat.isGroup) {
                console.log(`[*] Found ${chat.unreadCount} unread from ${chat.name || chat.id.user}`);
                const messages = await chat.fetchMessages({ limit: chat.unreadCount });
                for (const msg of messages) {
                    if (!msg.fromMe) {
                        missedCount++;
                        await handleIncomingMessage(msg);
                    }
                }
                await chat.sendSeen().catch(() => {});
            }
        }
        console.log(`[*] Processed ${missedCount} missed messages.`);
    } catch (err) {
        console.error('[!] Error checking unread messages:', err.message);
    }
});

waClient.on('auth_failure', msg => console.error('[AUTH] Failed →', msg));

waClient.on('disconnected', async reason => {
    console.warn('[WA] Disconnected →', reason);
    try {
        await waClient.destroy();
    } catch (e) { }
    setTimeout(() => {
        console.log('[WA] Reconnecting...');
        waClient.initialize();
    }, 3000);
});

// ============================================================
// PER-USER MUTEX  (prevents parallel race for same sender)
// ============================================================
const locks = new Map();
const userTimers = new Map();
const messageBuffers = new Map(); // phone -> { bodies: [], msg, timer }
const ownerHandled = new Map();  // phone → timestamp when owner last manually replied
const botSending = new Set();    // phones bot is currently sending to
const OWNER_PAUSE_MS = 2 * 60 * 60 * 1000; // 2 hours pause after owner manual reply

async function withLock(phone, fn) {
    while (locks.get(phone)) {
        await sleep(300);
    }
    locks.set(phone, true);
    try {
        await fn();
    } finally {
        locks.set(phone, false);
    }
}

// ============================================================
// MESSAGE HANDLER (with 2s buffer for rapid messages)
// ============================================================
async function handleIncomingMessage(msg) {
    if (msg.fromMe) return;
    if (!isIndividual(msg.from)) return;
    if (!msg.body?.trim()) return;

    const phone = msg.from.replace('@c.us', '').replace('@lid', '');
    const body = msg.body.trim();

    // Buffer rapid messages: wait 2s for more messages before processing
    if (!messageBuffers.has(phone)) {
        messageBuffers.set(phone, { bodies: [], msg: msg });
    }
    const buf = messageBuffers.get(phone);
    buf.bodies.push(body);
    buf.msg = msg; // keep latest msg reference

    if (buf.timer) clearTimeout(buf.timer);
    buf.timer = setTimeout(async () => {
        const combinedBody = buf.bodies.join('\n');
        messageBuffers.delete(phone);
        await processMessage(buf.msg, phone, combinedBody);
    }, CFG.MSG_BUFFER_MS);
}

// ============================================================
// PROCESS MESSAGE (actual logic after buffering)
// ============================================================
async function processMessage(msg, phone, body) {
    await withLock(phone, async () => {
        try {
            // ── Fetch contact name & real number ───────────────
            let customerName = null;
            let realPhone = phone;
            try {
                const contact = await msg.getContact();
                customerName = contact?.pushname || contact?.name || null;
                if (contact && contact.number) {
                    realPhone = contact.number;
                }
            } catch { /* non-fatal */ }

            console.log(`\n[MSG] ${customerName || phone}: ${body}`);

            // ── Load history ───────────────────────────────────
            const { messages, meta } = loadHistory(phone);
            const isFirstMessage = messages.length === 0;

            // ── SPAM / FLIRT FILTER ────────────────────────────
            const spamCount = meta.spamCount || 0;

            // If spamCount >= 3, only allow business messages through
            if (spamCount >= 3 && !hasBusinessKeyword(body)) {
                console.log(`[FILTER] Blocked repeat spammer ${phone}: "${body}"`);
                return;
            }

            if (isSpamMessage(body) && !hasBusinessKeyword(body)) {
                console.log(`[FILTER] Spam detected from ${phone}: "${body}"`);
                messages.push({ role: 'user', content: body });
                const updatedMeta = { ...meta, name: customerName || meta.name, phone, spamCount: spamCount + 1 };
                saveHistory(phone, messages, updatedMeta);
                return; // NO reply to spam
            }

            // Reset spam count if business keyword detected
            if (hasBusinessKeyword(body) && spamCount > 0) {
                meta.spamCount = 0;
            }

            // ── OWNER TAKEOVER CHECK ───────────────────────────
            const lastOwnerReply = ownerHandled.get(phone);
            if (lastOwnerReply && (Date.now() - lastOwnerReply) < OWNER_PAUSE_MS) {
                console.log(`[OWNER] Bot paused for ${phone} — owner handling this chat`);
                messages.push({ role: 'user', content: body });
                saveHistory(phone, messages, { ...meta, name: customerName || meta.name, phone });
                return;
            }

            // ── FIRST MESSAGE → send greeting only ────────────
            if (isFirstMessage) {
                const chat = await msg.getChat().catch(() => null);
                if (chat) await chat.sendStateTyping().catch(() => { });

                await humanDelay();

                if (chat) await chat.clearState().catch(() => { });
                if (chat) {
                    await chat.sendMessage(GREETING);
                } else {
                    await waClient.sendMessage(msg.from, GREETING);
                }

                // Seed history with greeting included
                const seed = [];
                let sysInstruction = `Customer ka phone number +${realPhone} hai. Is number ko details (BOOKING_SUMMARY) me use karein.`;
                if (customerName) {
                    sysInstruction += ` Customer ka naam "${customerName}" hai. Seedha use kar, naam mat pooch.`;
                }
                seed.push({ role: 'system', content: sysInstruction });
                seed.push({ role: 'user', content: body });
                seed.push({ role: 'assistant', content: GREETING });
                saveHistory(phone, seed, { name: customerName, phone, spamCount: 0 });
                console.log(`[GREETING] Sent to ${phone}`);
                return;
            }

            // ── Subsequent messages ────────────────────────────
            messages.push({ role: 'user', content: body });

            // Show typing indicator
            const chat = await msg.getChat().catch(() => null);
            if (chat) await chat.sendStateTyping().catch(() => { });

            // Language detection: inject transient hint for English
            let aiMessages = messages;
            if (isEnglishMessage(body)) {
                const langHint = { role: 'system', content: 'IMPORTANT: This customer is writing in English. Reply ONLY in English. Do NOT use Hindi or Hinglish.' };
                aiMessages = [messages[0], langHint, ...messages.slice(1)];
            }

            // Get AI reply
            const { text: rawReply, provider } = await getAIReply(aiMessages);
            console.log(`[AI:${provider}] ${rawReply.slice(0, 120)}...`);

            // Post-process: enforce short reply + strip BOOKING_SUMMARY
            const customerReply = enforceShortReply(rawReply);

            // Human delay
            await humanDelay();
            if (chat) await chat.clearState().catch(() => { });

            // Send reply (mark as bot-sending to distinguish from owner manual replies)
            botSending.add(phone);
            try {
                if (chat) {
                    await chat.sendMessage(customerReply);
                } else {
                    await waClient.sendMessage(msg.from, customerReply);
                }
            } finally {
                botSending.delete(phone);
            }
            console.log(`[OUT] ${customerReply.slice(0, 80)}`);

            // Save full reply (including hidden summary) to history
            messages.push({ role: 'assistant', content: rawReply });

            const updatedMeta = {
                ...meta,
                name: customerName || meta.name,
                phone: phone,
                spamCount: meta.spamCount || 0,
            };
            saveHistory(phone, messages, updatedMeta);

            // Notify owner if booking summary detected
            let ownerNotified = false;
            if (rawReply.match(/BOOKING_SUMMARY:/i)) {
                await notifyOwner(waClient, realPhone, customerName || meta.name, rawReply);
                ownerNotified = true;
            }

            // --- 2 MINUTE INACTIVITY TIMER ---
            if (userTimers.has(phone)) {
                clearTimeout(userTimers.get(phone));
                userTimers.delete(phone);
            }

            // Only set timer for non-spam conversations with business potential
            if (!ownerNotified && (updatedMeta.spamCount || 0) < 2) {
                // Check if conversation has any business content
                const fullText = messages.map(m => m.content).join(' ');
                const hasBusiness = BUSINESS_KEYWORDS.test(fullText);

                if (hasBusiness) {
                    userTimers.set(phone, setTimeout(async () => {
                        console.log(`[TIMER] 2 mins inactivity for ${phone}, extracting summary...`);
                        const history = loadHistory(phone);
                        if (!history.messages || history.messages.length === 0) return;

                        const summaryPrompt = { role: 'user', content: `SYSTEM INSTRUCTION: Customer inactive for 2 mins. If any useful business details were discussed (event, date, guests, rooms, visit time), extract into BOOKING_SUMMARY format. If NO useful business details were discussed (just random chat/timepass), reply with ONLY "NO_LEAD". Customer Number: ${realPhone}. Customer Name: ${history.meta.name}. Output ONLY the BOOKING_SUMMARY line or NO_LEAD.` };

                        try {
                            const { text: summaryReply } = await getAIReply([...history.messages, summaryPrompt]);
                            if (summaryReply.match(/BOOKING_SUMMARY:/i) && !summaryReply.match(/NO_LEAD/i)) {
                                console.log(`[TIMER] Forwarding summary for ${phone}`);
                                await notifyOwner(waClient, realPhone, history.meta.name, summaryReply);
                            } else {
                                console.log(`[TIMER] No useful lead for ${phone}, skipping owner notify`);
                            }
                        } catch (e) {
                            console.error('[TIMER] Failed:', e.message);
                        }
                    }, 120 * 1000));
                }
            }

        } catch (err) {
            console.error(`[ERROR] ${phone} →`, err.message);
            try {
                await waClient.sendMessage(
                    msg.from,
                    'Sorry, kuch technical issue aa gaya 😊 Please thodi der mein try karein.'
                );
            } catch { /* non-fatal */ }
        }
    });
}

waClient.on('message', handleIncomingMessage);

// Detect when OWNER manually sends a message → pause bot for that customer
waClient.on('message_create', async (msg) => {
    if (!msg.fromMe) return;
    if (!isIndividual(msg.from)) return;
    const phone = msg.from.replace('@c.us', '').replace('@lid', '');
    if (botSending.has(phone)) return; // bot's own auto-reply, skip
    ownerHandled.set(phone, Date.now());
    console.log(`[OWNER] Manual reply to ${phone} — bot paused for 2h`);
});

// ============================================================
// WATCHDOG TIMER (Detects frozen WhatsApp Web context)
// ============================================================
setInterval(async () => {
    if (!waClient.info) return;
    try {
        const pingTimeout = new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 15000));
        await Promise.race([waClient.getState(), pingTimeout]);
    } catch (e) {
        console.error(`\n[WATCHDOG] WhatsApp Web dead (${e.message}). Auto-restart...`);
        process.exit(42);
    }
}, 60000);

// ============================================================
// HEALTH LOG (for AWS monitoring)
// ============================================================
setInterval(() => {
    const mem = process.memoryUsage();
    console.log(`[HEALTH] Bot alive | RSS: ${Math.round(mem.rss / 1024 / 1024)}MB | ${new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })}`);
}, 300000); // Every 5 minutes

// ============================================================
// START
// ============================================================
console.log('🚀  Starting Khushi Bot (Hulara WhatsApp AI)...');
waClient.initialize();

// Startup connection timeout — if WhatsApp not connected in 3 min, force restart
setTimeout(() => {
    if (!waClient.info) {
        console.error('[STARTUP] WhatsApp not connected after 3 min. Force restart...');
        process.exit(42);
    }
}, 5 * 60 * 1000);

// Graceful shutdown
process.on('SIGINT', async () => {
    console.log('\n[SHUTDOWN] Closing gracefully...');
    await waClient.destroy().catch(() => { });
    process.exit(0);
});

process.on('uncaughtException', err => {
    console.error('[UNCAUGHT]', err);
    // Don't crash on non-fatal errors
});

process.on('unhandledRejection', reason => {
    console.error('[UNHANDLED]', reason);
    if (reason && reason.message && reason.message.includes('Execution context was destroyed')) {
        console.error('[FATAL] Puppeteer context destroyed! Auto-restart...');
        process.exit(42);
    }
});
