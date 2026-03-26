const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const fs = require('fs');
const path = require('path');
require('dotenv').config();
const { GoogleGenerativeAI } = require('@google/generative-ai');
const OpenAI = require('openai');

// Initialize APIs
const ai = new GoogleGenerativeAI(process.env.GEMINI_API_KEY || 'dummy_key');
const openai = new OpenAI({ apiKey: process.env.OPENAI_API_KEY || 'dummy_key' });

// Owner number for lead notifications
const OWNER_NUMBER = '919140972614@c.us';

const CHAT_HISTORY_DIR = path.join(__dirname, 'chat_history');
if (!fs.existsSync(CHAT_HISTORY_DIR)) {
    fs.mkdirSync(CHAT_HISTORY_DIR, { recursive: true });
}

// =====================================================
// LOAD BUSINESS DATA FILES
// =====================================================
const MEADOWS_DATA_PATH = path.join(__dirname, 'meadows_data.json');
const CLUB_DATA_PATH = path.join(__dirname, 'club_data.json');

function loadDataFile(filePath) {
    try {
        return JSON.parse(fs.readFileSync(filePath, 'utf8'));
    } catch (e) {
        console.error(`[ERROR] Could not load ${filePath}:`, e.message);
        return {};
    }
}

// Build FAQ text from data file (skip FILL_THIS entries)
function buildFAQText(data) {
    if (!data || !data.faqs) return 'No data available.';
    let text = `Property: ${data.property_name || 'N/A'}\n`;
    text += `Description: ${data.description || 'N/A'}\n\n`;
    text += `FAQs:\n`;
    for (const [question, answer] of Object.entries(data.faqs)) {
        if (!answer.startsWith('FILL_THIS')) {
            text += `Q: ${question.replace(/_/g, ' ')}?\nA: ${answer}\n\n`;
        }
    }
    if (data.facilities) {
        text += `Facilities: ${data.facilities.filter(f => !f.startsWith('FILL_THIS')).join(', ')}\n`;
    }
    return text;
}

// Auto-add unknown question to data file
function addUnknownQuestion(dataPath, questionKey) {
    try {
        const data = JSON.parse(fs.readFileSync(dataPath, 'utf8'));
        const key = questionKey.toLowerCase().replace(/[^a-z0-9]/g, '_').replace(/_+/g, '_');
        if (!data.faqs[key]) {
            data.faqs[key] = 'FILL_THIS — Is sawal ka jawab yahan likhein';
            fs.writeFileSync(dataPath, JSON.stringify(data, null, 2));
            console.log(`[DATA] New question added to ${path.basename(dataPath)}: ${key}`);
        }
    } catch (e) {
        console.error('[DATA] Could not add question:', e.message);
    }
}

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './whatsapp_auth' }),
    puppeteer: {
        headless: true,
        args: [
            '--no-sandbox',
            '--disable-setuid-sandbox',
            '--disable-dev-shm-usage',
            '--disable-accelerated-2d-canvas',
            '--no-first-run',
            '--no-zygote',
            '--disable-gpu'
        ]
    }
});

// =====================================================
// AUTO GREETING MESSAGE
// =====================================================
const AUTO_GREETING = `Hello Sir 😊
Khushi this side from Hulara Meadows
Aap wedding, party ya rooms ke liye plan kar rahe ho?`;

// =====================================================
// SYSTEM PROMPT — Built Dynamically with Data
// =====================================================
function buildSystemPrompt() {
    const meadowsData = loadDataFile(MEADOWS_DATA_PATH);
    const clubData = loadDataFile(CLUB_DATA_PATH);
    const meadowsFAQ = buildFAQText(meadowsData);
    const clubFAQ = buildFAQText(clubData);

    return `Tu Hulara Meadows and Rooms ka salesman hai — Khushi naam hai tera. Tu WhatsApp pe customers se bilkul real insaan ki tarah baat karta hai.

========================
LANGUAGE RULE
========================
Customer jis language me baat kare, TU BHI USI me reply kar.

========================
CUSTOMER NAME
========================
Naam "[System: ...]" me diya hai → SEEDHA USE KAR, NAAM MAT POOCH.
Last letter vowel (a,e,i,o,u) → Ma'am, consonant → Sir.

========================
TU SIRF 5 CHEEZEIN POOCHEGA (BAS ITNA HI)
========================
1. Kya chahiye? (wedding/party/rooms/club — agar clear nahi toh pooch)
2. Kitne log aayenge?
3. Kitne rooms chahiye?
4. Date/tarikh kya hai?
5. Naam (agar WhatsApp name nahi mila toh)

ISKE ALAWA KOI SAWAL MAT POOCH. Na indoor/outdoor, na budget, na duration, na preference — KUCH NAHI.
Bas ye 5 details le aur manager ko forward kar.

========================
ANTI-REPEAT RULE
========================
Jo customer PEHLE bata chuka hai wo DUBARA MAT POOCH. Ye SABSE BADI GALTI hai.

========================
CUSTOMER KE SAWAL KA JAWAB DENA
========================
Jab customer kuch pooche (jaise "swimming pool hai?", "decoration milega?", "parking hai?") toh NEECHE DIYE GAYE DATA me se dhundh ke jawab de.

Agar data me jawab NAHI mila toh bol:
"Ye detail main apne manager se confirm karke batata hoon. Wo aapko jaldi contact karenge."

HULARA MEADOWS DATA:
${meadowsFAQ}

HULARA CLUB DATA:
${clubFAQ}

========================
RESPONSE STYLE
========================
- 1 message = max 2-3 lines
- 1 sawal ya 1 point per message
- WhatsApp style, natural, short
- Emojis: 0-1 per message
- Varied tone: "Perfect", "Accha", "Got it", "Nice", "Noted"

========================
PRICING RULE
========================
Exact price KABHI mat bata. Bolo:
"Pricing season ke hisaab se update hoti hai. Main aapki details manager ko forward karta hoon — wo best offer ke saath contact karenge."
Price poochte hi BOOKING_SUMMARY zaroor bhej.

========================
CONVINCING (jab customer mana kare)
========================
"Samajh raha hoon. Wedding ek baar hoti hai. Aap ek baar visit kar lo property, decision easy ho jayega."
2-3 baar firmly NO bole → gracefully chhod de.

========================
BOOKING SUMMARY — MANDATORY
========================
IN CASES me reply ke AAKHRI LINE me add kar:
1. Customer PRICE pooche
2. 2-3 details mil jaayein (event + date + guests etc.)
3. Customer bole "discuss/milke baat/visit/contact karo"

Format (EK LINE ME):
BOOKING_SUMMARY: Name: [naam], Event: [type], Guests: [count], Date: [date], Rooms: [count], Notes: [extra]
Jo nahi mili wo "Not discussed" likh.

========================
DON'Ts
========================
- 5 sawaalon ke ALAWA koi sawal mat pooch
- Pehle di info dubara mat pooch
- Naam mat pooch (pehle se pata hai)
- Greeting repeat mat kar
- Exact price mat bata
- Same phrase repeat mat kar`;
}

// =====================================================
// EVENTS
// =====================================================
client.on('qr', (qr) => {
    console.log('\n=== HULARA MEADOWS BOT: Scan QR code ===\n');
    qrcode.generate(qr, { small: true });
});

client.on('ready', () => {
    console.log('\n=== HULARA MEADOWS BOT: Ready! 🚀 ===\n');
});

client.on('auth_failure', (msg) => {
    console.error('[AUTH FAILURE]', msg);
});

client.on('disconnected', (reason) => {
    console.log('[DISCONNECTED]', reason);
});

// =====================================================
// CHAT HISTORY
// =====================================================
function getChatHistory(phone) {
    const filePath = path.join(CHAT_HISTORY_DIR, `${phone}.json`);
    if (fs.existsSync(filePath)) {
        try { return JSON.parse(fs.readFileSync(filePath, 'utf8')); }
        catch (e) { return []; }
    }
    return [];
}

function saveChatHistory(phone, history) {
    const filePath = path.join(CHAT_HISTORY_DIR, `${phone}.json`);
    if (history.length > 40) history = history.slice(-40);
    fs.writeFileSync(filePath, JSON.stringify(history, null, 2));
}

// =====================================================
// HELPERS
// =====================================================
function isIndividualChat(from) {
    if (from.includes('@g.us')) return false;
    return from.includes('@c.us') || from.includes('@lid');
}

function getSenderId(from) {
    return from.replace('@c.us', '').replace('@lid', '');
}

async function getCustomerInfo(msg) {
    try {
        const contact = await msg.getContact();
        if (contact) {
            const name = contact.pushname || contact.name || contact.shortName || null;
            const phone = contact.number || contact.id?.user || null;
            return { name, phone };
        }
    } catch (e) { }
    return { name: null, phone: null };
}

function humanDelay() {
    const delay = 3000 + Math.floor(Math.random() * 2000);
    return new Promise(r => setTimeout(r, delay));
}

async function simulateTyping(chat) {
    try { await chat.sendStateTyping(); } catch (e) { }
}

async function sendSummaryToOwner(realPhone, customerName, replyText) {
    try {
        const match = replyText.match(/BOOKING_SUMMARY:\s*(.*)/i);
        if (match) {
            const details = match[1];
            const phoneDisplay = realPhone ? `+${realPhone}` : 'N/A';
            const ownerMsg = `📋 *NAYI LEAD — HULARA MEADOWS*\n\n` +
                `👤 Name: ${customerName || 'N/A'}\n` +
                `📱 Number: ${phoneDisplay}\n` +
                `📝 ${details}\n` +
                `⏰ ${new Date().toLocaleString('en-IN', { timeZone: 'Asia/Kolkata' })}`;
            await client.sendMessage(OWNER_NUMBER, ownerMsg);
            console.log(`[OWNER NOTIFIED ✅] Phone: ${phoneDisplay}`);
        }
    } catch (err) {
        console.error('[Owner notify error]', err.message);
    }
}

// Detect if customer asked something not in our data
function checkAndAddUnknownQuestion(customerMsg) {
    const msg = customerMsg.toLowerCase();
    // Common question patterns
    const questionWords = ['hai', 'h', 'hain', 'milega', 'milta', 'available', 'kya', 'kitna', 'kaisa', 'kahan', 'where', 'how', 'what', 'is there'];
    const isQuestion = questionWords.some(w => msg.includes(w)) || msg.includes('?');
    
    if (isQuestion) {
        // Check if it's about club
        const isClub = msg.includes('club');
        const dataPath = isClub ? CLUB_DATA_PATH : MEADOWS_DATA_PATH;
        
        // Create a key from the question
        const cleanMsg = msg.replace(/[?.,!]/g, '').trim();
        if (cleanMsg.length > 5 && cleanMsg.length < 80) {
            addUnknownQuestion(dataPath, cleanMsg);
        }
    }
}

// =====================================================
// AI CALL
// =====================================================
async function getAIReply(conversationContext) {
    const systemPrompt = buildSystemPrompt();
    const fullPrompt = `${systemPrompt}\n\nConversation:\n${conversationContext}\n\nReply (match language, 1-3 lines, SIRF 5 ALLOWED SAWAAL, data se jawab de):`;

    // Gemini first
    try {
        const model = ai.getGenerativeModel({ model: 'gemini-2.0-flash' });
        const result = await model.generateContent(fullPrompt);
        const resp = await result.response;
        console.log(`[Gemini ✅]`);
        return resp.text().trim();
    } catch (e) {
        console.log(`[Gemini ❌]`, e.message.substring(0, 80));
    }

    // ChatGPT fallback
    if (process.env.OPENAI_API_KEY && process.env.OPENAI_API_KEY !== 'your_openai_api_key_here') {
        try {
            const completion = await openai.chat.completions.create({
                messages: [
                    { role: "system", content: systemPrompt },
                    { role: "user", content: `Conversation:\n${conversationContext}\n\nReply (match language, 1-3 lines, SIRF 5 ALLOWED SAWAAL, data se jawab de):` }
                ],
                model: "gpt-3.5-turbo",
            });
            console.log(`[ChatGPT ✅]`);
            return completion.choices[0].message.content.trim();
        } catch (e2) {
            console.error(`[ChatGPT ❌]`, e2.message.substring(0, 80));
        }
    }

    throw new Error("All AI APIs failed.");
}

// =====================================================
// MESSAGE HANDLER
// =====================================================
const processingLock = new Map();

client.on('message', async msg => {
    if (!msg.body || !isIndividualChat(msg.from)) return;

    const sender = getSenderId(msg.from);
    const body = msg.body.trim();

    if (processingLock.get(sender)) {
        while (processingLock.get(sender)) {
            await new Promise(r => setTimeout(r, 500));
        }
    }
    processingLock.set(sender, true);

    try {
        const customerInfo = await getCustomerInfo(msg);
        const customerName = customerInfo.name;
        const realPhone = customerInfo.phone;
        console.log(`\n[IN] ${customerName || sender} (${realPhone || sender}): ${body}`);

        // Check if customer asked something unknown — auto-add to data file
        checkAndAddUnknownQuestion(body);

        let history = getChatHistory(sender);

        // FIRST MESSAGE — AUTO GREETING
        if (history.length === 0) {
            if (customerName) {
                history.push(`[System: Customer ka naam "${customerName}" hai. Seedha use kar, naam mat pooch.]`);
            }
            history.push(`Customer: ${body}`);

            try {
                const chat = await msg.getChat();
                await simulateTyping(chat);
            } catch (e) {}

            await humanDelay();

            console.log(`[OUT] >> AUTO GREETING`);
            await client.sendMessage(msg.from, AUTO_GREETING);
            history.push(`AI Assistant: ${AUTO_GREETING}`);
            saveChatHistory(sender, history);
            return;
        }

        history.push(`Customer: ${body}`);

        try {
            const chat = await msg.getChat();
            await simulateTyping(chat);
        } catch (e) {}

        let replyText = await getAIReply(history.join('\n'));

        replyText = replyText.replace(/^(AI Assistant|Hulara Assistant|Hulara Meadows Assistant|Assistant|Bot|Khushi):\s*/i, '');

        let customerReply = replyText;
        if (replyText.includes('BOOKING_SUMMARY:')) {
            await sendSummaryToOwner(realPhone || sender, customerName, replyText);
            customerReply = replyText.replace(/BOOKING_SUMMARY:.*$/im, '').trim();
        }

        await humanDelay();

        console.log(`[OUT] >> ${customerReply}`);
        await client.sendMessage(msg.from, customerReply);

        history.push(`AI Assistant: ${replyText}`);
        saveChatHistory(sender, history);

    } catch (error) {
        console.error(`[ERROR] ${sender}:`, error.message);
    } finally {
        processingLock.set(sender, false);
    }
});

client.initialize();
console.log('[BOOT] Starting Hulara Meadows WhatsApp Bot...');
console.log('[DATA] Meadows data:', MEADOWS_DATA_PATH);
console.log('[DATA] Club data:', CLUB_DATA_PATH);