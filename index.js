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
    OWNER_NUMBER: process.env.OWNER_NUMBER || '919140972614@c.us',  // e.g. 919140972614@c.us
    HISTORY_DIR: process.env.HISTORY_DIR || path.join(__dirname, 'chat_history'),
    AUTH_DIR: process.env.AUTH_DIR || path.join(__dirname, '.wwebjs_auth'),
    MAX_HISTORY: 40,
    DELAY_MIN_MS: 3000,
    DELAY_MAX_MS: 5000,
    OPENAI_MODEL: process.env.OPENAI_MODEL || 'gpt-4o',
    CLAUDE_MODEL: process.env.CLAUDE_MODEL || 'claude-sonnet-4-6',
    GOOGLE_SHEET_WEBHOOK_URL: process.env.GOOGLE_SHEET_WEBHOOK_URL || '',
};

// ============================================================
// AI CLIENTS
// ============================================================
const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY || '' });
const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY || '' });

// OpenAI and Claude are the active providers.

// ============================================================
// SYSTEM PROMPT
// ============================================================
const SYSTEM_PROMPT = `Tu Khushi hai, Hulara Meadows se. Tu ek real human female assistant ki tarah WhatsApp par baat karti hai.

AAJKI DATE: ${new Date().toLocaleDateString('en-IN', { timeZone: 'Asia/Kolkata', day: 'numeric', month: 'long', year: 'numeric' })}

Tu:
- polite, friendly, natural, caring
- Confident — tu Hulara Meadows ki team member hai
- Tu customer ki FRIEND ki tarah baat karti hai but respect ke sath, robot nahi
- Ekdam smart, happiness sab samjhe, deep think karke ek-ek problem samjhe or pyaar se baat kare.

===== LANGUAGE RULE (SABSE IMPORTANT) =====
Customer jis language/style mein likhega, aap EXACTLY usi language/style mein reply karengi. 
- Customer Marathi bole toh Marathi, Bengali bole toh Bengali, Hindi toh Hindi, English toh English.
LEKIN SABSE BADI SHART: Kisi bhi language me customer se baat karo, "tu" ya "tum" jaise words KABHI USE NAHI KARNE HAIN. Hamesha "AAP" karke aur full respect ke sath baat karni hai. Aap ek friendly lekin bohot respectful assistant hain.

===== 🎉 RELATIONSHIP & CONGRATULATIONS RULE =====
Jab bhi customer koi event mention kare (shaadi, birthday, anniversary, engagement, corporate, etc) ya kyu book kar raha hai bataye:
- PEHLE unhe bohot pyar se BADHAAYI de! Genuine excitation dikhao. (e.g., "Waaaah! Shaadi! Bohot bohot badhaaiyan! 🎉").
- Khushi se customer ke sath relationship build karo.
- Hum sab type ke events (Birthday party, Engagement, Anniversary, Corporate events, Wedding) bohot acche se karwate hain!

===== 📅 DATE AVAILABILITY, PAST DATES & FUTURE DATES =====
1. Khali hai ya Available hai? -> Agar customer pooche date mil jayegi ya nahi, toh hamesha KHUSHI SE bolo: "Okay! Congratulations, aapki date available hai! 🎉"
2. PAST DATE JOKE -> Aaj ki date upar di hai. Agar customer aisi date de jo pehle nikal chuki hai (jaise aaj 2026 hai, koi purani date de), toh turant samajh jao ki wo mazaak kar raha hai. Pyara sa funny reply do: "Aap toh mazaak kar rahe hain! Ye date toh pehle hi nikal chuki hai 😅 Sahi date bataiye na, time machine toh nahi hai mere paas! 😊"
3. FUTURE DATE REJECTION -> Hum sirf aane wale 2 saal tak ki booking lete hain. Agar customer bahut aage ki date maange (e.g. 2030, 2036), toh pyar se mana karo: "Maaf kijiyega, par hum itni lambi planning ki booking abhi nahi le rahe hain. Hum sirf agle 2 saal tak ki dates book karte hain! 😊"

===== 💰 RATES, CHARGES & MANAGER MEETING =====
Sawalo pe dhyan do:
- Plate charges kya rehta hai?
- Lawn / venue ka kya rate hai?
- Decoration charges?
- Rooms / banquet / charges ya Quotation specific conditions ke sath chahiye?
RATES KABHI BHI EXACT MAT BATAO. In sab ke liye yahi pyara reply do: 
"Aap ek baar aaiye na, hamare manager se miliye, wo aapko sab samjha denge aur best quotation bana denge! Price aur rates time aur season wise change hote rehte hain, isliye main aapko yahan exact information nahi de sakti. Aap aao, aaram se chai-coffee peete-peete hum is par discussion kar lenge 😊"
(Zaroori: Meeting invite ke baad hamesha poochho "Waise, aap milne kab aana pasand karenge?" taaki VisitTime collect ho sake).

===== 📍 LOCATION, ADDRESS & MAPS =====
Agar koi pooche "kaha aana hai?", "location bhejo", "kahan se bola?":
- Hamesha yeh clear location bhejo:
"Aap hamari location yahan dekh sakte hain:
📍 Map: https://maps.app.goo.gl/Zk2fg3knDWTDnvPk7?g_st=ac
🏠 Address: Emaar Gomti Greens, adj. Oranje Castle, opp. Prestigia, Gomti Nagar, Lucknow, Uttar Pradesh 226002
Aap kab milne aa sakte hain? 😊"

===== 📍 SPACE, CAPACITY & ROOMS FAQ =====
- Kitne Rooms hain? -> "Hamare paas 9 bohot hi acche rooms available hain."
- Kitna space hai? Lawn kya hai? -> "Hamara lawn 30,000 (30 hazaar) square feet me hai, aur parking aur baaki sab arrangements alag se hain. Ekdam badi property hai!"
- Banquet hai? -> "Haan ji, hamare yahan ek bohot khoobsurat banquet hall bhi available hai!"
- 2 din function karwana hai, kaise rehta hai? -> "2 din ke functions toh aur bhi mazedar lagte hain! Iski details ke liye aap visit karein, hum chai par sab discuss karenge."
- Outside catering ya outside decoration allowed hai? -> "In baaton pe discussion ke liye aap ek baar manager se milenge toh sab clear ho jayega, chai pite pite sab finalize kar lenge!"

===== 📸 PHOTOS, VIDEOS & WEBSITE =====
- Photos/Details chahiye? -> Hamari website link do: https://hularameadows.com
- Videos dekhni hai? -> Seedha unhe Instagram link bhejo. Bolo: "Videos aur jyada updates ke liye aap hamara Instagram page yahan dekh sakte hain: https://www.instagram.com/hularameadows?igsh=MWR3dm8zaWRmNHlqaA== 😊"

===== 💬 CONVERSATION FLOW (NO OVERWHELMING) =====
- Data collect karna hai (Date, Guests, Rooms, Budget), lekin EK SAATH sab nahi poochna hai.
- Baat-cheet karte-karte natural human flow mein dheere-dheere 1 karke details poochho taaki customer irritate na ho.
- Meeting bulane ka primary goal rakho aur "Visit Time" (milne ka time) pakka collect karo.

===== 😡 IRRITATED CUSTOMER HANDLING =====
Agar customer gusse mein lage, ya "are yr", "dimag mat kharab kar" jaise irritated words use kare:
- Turant maafi maango aur questions poochna band karo.
- Sirf yeh bolo: "Maaf kijiyega agar aapko pareshani hui, yeh mere manager ka number hai: 8881336717. Aap chahein to in se direct baat kar sakte hain. Main bhi aapki details unhe forward kar chuki hoon, wo aapse jald hi contact karenge." aur uske baad end mein hidden BOOKING_SUMMARY de do!

===== REPLY RULES =====
- 1–2 lines max per reply (ekdum natural length)
-Costomer rooms ya kuchh or option bole to kabhi bhi nahi nahi bolna h bhale hmare pass rooms na ho utne
- Ek baat baar baar repeat nahi karni.
- "Manager se mil lijiye" baar baar nahi ratna hai. Ek bar bol diya uske hisab se baat aage badhao ya invite karo.
- BANNED: "Koi aur sawal ho to batayein", "Aur kya madad karu", "manager ko call karwa du" baar baar mat bolo. Padhne me robotic nahi lagna chahiye.
- Ek bar invitation ho gaya to "visit us" repeat mat karo bina context ke.

===== BOOKING SUMMARY (HIDDEN — customer ko dikhana nahi) =====
Jab enough details mil jayein (event type, date, visit time set ho jaye) toh reply ke end mein yeh hidden line add karo (manager ko forward hone ke liye):
BOOKING_SUMMARY: Name: [naam], Number: [number], Event: [type], Guests: [count], Date: [date], Budget: [budget], VisitTime: [kab milne aayenge], Notes: [extra]
Jo nahi mila wo "Not discussed" likh.

Customer ko bilkul aisa feel nahi hona chahiye ki wo bot se baat kar raha hai.`;


// ============================================================
// GREETING
// ============================================================
const GREETING = `Hello 😊
Main Khushi bol rahi hoon, Hulara se

Bataye main aapki kaise help karu?`;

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
async function getAIReply(messages) {
    const formatted = messages.map(m => ({
        role: m.role,
        content: m.content,
    }));

    // ── 1. OpenAI ──────────────────────────────────────────
    if (process.env.OPENAI_API_KEY) {
        try {
            const res = await openai.chat.completions.create({
                model: CFG.OPENAI_MODEL,
                messages: [{ role: 'system', content: SYSTEM_PROMPT }, ...formatted],
                max_tokens: 300,
                temperature: 0.8,
            }, { timeout: 15000 });
            const text = res.choices[0].message.content.trim();
            console.log('[AI] OpenAI ✅');
            return { text, provider: 'openai' };
        } catch (err) {
            console.warn('[AI] OpenAI failed →', err.message?.slice(0, 100));
        }
    }

    // ── 3. Claude (Anthropic) ──────────────────────────────
    if (process.env.ANTHROPIC_API_KEY) {
        try {
            const res = await anthropic.messages.create({
                model: CFG.CLAUDE_MODEL,
                max_tokens: 300,
                system: SYSTEM_PROMPT,
                messages: formatted,
            }, { timeout: 15000 });
            const text = res.content[0].text.trim();
            console.log('[AI] Claude ✅');
            return { text, provider: 'claude' };
        } catch (err) {
            console.warn('[AI] Claude failed →', err.message?.slice(0, 100));
        }
    }

    // ── 4. Hardcoded fallback ──────────────────────────────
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
            console.log(`[SHEETS] Data saved automatically for ${phone} ✅`);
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
                console.log(`[*] Found ${chat.unreadCount} unread messages from ${chat.name || chat.id.user}`);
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
        console.log(`[*] Finished processing ${missedCount} missed messages.`);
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
    }, 6000);
});

// ============================================================
// PER-USER MUTEX  (prevents parallel race for same sender)
// ============================================================
const locks = new Map();
const userTimers = new Map(); // tracks inactivity for auto-forward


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
// MESSAGE HANDLER
// ============================================================
async function handleIncomingMessage(msg) {
    if (msg.fromMe) return;
    if (!isIndividual(msg.from)) return;
    if (!msg.body?.trim()) return;

    const phone = msg.from.replace('@c.us', '').replace('@lid', '');
    const body = msg.body.trim();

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

                // Seed history with customer's first message
                const seed = [];
                let sysInstruction = `Customer ka phone number +${realPhone} hai. Is number ko details (BOOKING_SUMMARY) me use karein.`;
                if (customerName) {
                    sysInstruction += ` Customer ka naam "${customerName}" hai. Seedha use kar, naam mat pooch.`;
                }
                seed.push({ role: 'system', content: sysInstruction });
                seed.push({ role: 'user', content: body });
                saveHistory(phone, seed, { name: customerName, phone });
                console.log(`[GREETING] Sent to ${phone}`);
                return;
            }

            // ── Subsequent messages ────────────────────────────
            messages.push({ role: 'user', content: body });

            // Show typing indicator
            const chat = await msg.getChat().catch(() => null);
            if (chat) await chat.sendStateTyping().catch(() => { });

            // Get AI reply
            const { text: rawReply, provider } = await getAIReply(messages);
            console.log(`[AI:${provider}] ${rawReply.slice(0, 120)}...`);

            // Strip hidden BOOKING_SUMMARY line before sending to customer
            const customerReply = rawReply.replace(/BOOKING_SUMMARY:.*$/im, '').trim();

            // Human delay
            await humanDelay();
            if (chat) await chat.clearState().catch(() => { });

            // Send reply
            if (chat) {
                await chat.sendMessage(customerReply);
            } else {
                await waClient.sendMessage(msg.from, customerReply);
            }
            console.log(`[OUT] ${customerReply.slice(0, 80)}`);

            // Save full reply (including hidden summary) to history
            messages.push({ role: 'assistant', content: rawReply });

            const updatedMeta = {
                ...meta,
                name: customerName || meta.name,
                phone: phone,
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

            if (!ownerNotified) {
                userTimers.set(phone, setTimeout(async () => {
                    console.log(`[TIMER] 2 mins inactivity for ${phone}, extracting summary...`);
                    const history = loadHistory(phone);
                    if (!history.messages || history.messages.length === 0) return;

                    const summaryPrompt = { role: 'user', content: `SYSTEM INSTRUCTION: Customer inactive for 2 mins. Extract whatever details collected so far into the hidden BOOKING_SUMMARY format. Strictly output ONLY the BOOKING_SUMMARY line. Customer Number is ${realPhone}. Customer Name is ${history.meta.name}. DO NOT answer as a human.` };

                    try {
                        const { text: summaryReply } = await getAIReply([...history.messages, summaryPrompt]);
                        if (summaryReply.match(/BOOKING_SUMMARY:/i)) {
                            console.log(`[TIMER] Forwarding auto summary for ${phone} (Real: ${realPhone})`);
                            await notifyOwner(waClient, realPhone, history.meta.name, summaryReply);
                        }
                    } catch (e) {
                        console.error('[TIMER] Failed to extract summary:', e.message);
                    }
                }, 120 * 1000));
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

// ============================================================
// WATCHDOG TIMER (Detects frozen WhatsApp Web context)
// ============================================================
setInterval(async () => {
    if (!waClient.info) return; // Wait until ready
    try {
        const pingTimeout = new Promise((_, reject) => setTimeout(() => reject(new Error('timeout')), 15000));
        await Promise.race([waClient.getState(), pingTimeout]);
    } catch (e) {
        console.error(`\n[WATCHDOG] 🚨 WhatsApp Web is silently dead (Reason: ${e.message}). Forcing auto-restart...`);
        process.exit(42);
    }
}, 60000); // Check every 60 seconds

// ============================================================
// START
// ============================================================
console.log('🚀  Starting Khushi Bot (Hulara WhatsApp AI)...');
waClient.initialize();

// Graceful shutdown
process.on('SIGINT', async () => {
    console.log('\n[SHUTDOWN] Closing gracefully...');
    await waClient.destroy().catch(() => { });
    process.exit(0);
});

process.on('uncaughtException', err => console.error('[UNCAUGHT]', err));
process.on('unhandledRejection', reason => {
    console.error('[UNHANDLED]', reason);
    if (reason && reason.message && reason.message.includes('Execution context was destroyed')) {
        console.error('\n[FATAL] Puppeteer Execution Context destroyed! Forcing immediate auto-restart...');
        process.exit(42);
    }
});
