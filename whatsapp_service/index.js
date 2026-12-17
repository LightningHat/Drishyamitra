/**
 * Drishyamitra WhatsApp microservice (whatsapp-web.js).
 *
 * First run: scan the QR code printed in the terminal with WhatsApp
 * (Settings > Linked devices). The session is kept in .wwebjs_auth/.
 *
 * POST /send-photo  { phone, caption, data (base64), mimetype, filename }  (or imagePath for a local file)
 * GET  /status      { ready, state }
 */
const { Client, LocalAuth, MessageMedia } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');

const PORT = process.env.PORT || 3001;
const app = express();
app.use(express.json({ limit: '50mb' }));

let ready = false;
let state = 'starting';
let lastQr = null;

const puppeteer = {
    headless: true,
    args: ['--no-sandbox', '--disable-setuid-sandbox', '--disable-dev-shm-usage'],
};
if (process.env.PUPPETEER_EXECUTABLE_PATH) {
    puppeteer.executablePath = process.env.PUPPETEER_EXECUTABLE_PATH;
}

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: process.env.WWEBJS_AUTH_PATH || '.wwebjs_auth' }),
    puppeteer,
});

client.on('qr', (qr) => {
    state = 'waiting_for_qr_scan';
    lastQr = qr;
    console.log('Scan this QR code with WhatsApp (Settings > Linked devices):');
    qrcode.generate(qr, { small: true });
});
client.on('authenticated', () => { state = 'authenticated'; });
client.on('ready', () => {
    ready = true;
    state = 'ready';
    lastQr = null;
    console.log('WhatsApp Web ready');
});
client.on('auth_failure', (msg) => {
    ready = false;
    state = 'auth_failure';
    console.error('WhatsApp auth failure:', msg);
});
client.on('disconnected', (reason) => {
    ready = false;
    state = 'disconnected';
    console.warn('WhatsApp disconnected:', reason, '- reinitialising');
    setTimeout(() => client.initialize().catch((e) => console.error(e)), 5000);
});

app.get('/status', (_req, res) => {
    res.json({ ready, state, qr: lastQr });
});

app.post('/send-photo', async (req, res) => {
    const { phone, caption, imagePath, data, mimetype, filename } = req.body || {};

    if (!ready) {
        return res.status(503).json({ success: false, error: `WhatsApp not ready (${state}). Scan the QR code in the service logs.` });
    }
    const digits = String(phone || '').replace(/\D/g, '');
    if (digits.length < 8) {
        return res.status(400).json({ success: false, error: 'Invalid phone number' });
    }

    try {
        const numberId = await client.getNumberId(digits);
        if (!numberId) {
            return res.status(404).json({ success: false, error: `${digits} is not on WhatsApp` });
        }

        let media;
        if (data) {
            media = new MessageMedia(mimetype || 'image/jpeg', data, filename || 'photo.jpg');
        } else if (imagePath) {
            media = MessageMedia.fromFilePath(imagePath);
        } else {
            return res.status(400).json({ success: false, error: 'No image supplied' });
        }

        const message = await client.sendMessage(numberId._serialized, media, { caption: caption || '' });
        return res.status(200).json({ success: true, messageId: message.id.id });
    } catch (err) {
        console.error('Send failed:', err);
        return res.status(500).json({ success: false, error: err.message });
    }
});

app.listen(PORT, () => console.log(`WhatsApp microservice on http://localhost:${PORT}`));
client.initialize().catch((err) => {
    state = 'error';
    console.error('Failed to start WhatsApp client:', err);
});
