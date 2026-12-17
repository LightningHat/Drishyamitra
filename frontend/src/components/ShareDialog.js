import { createPortal } from 'react-dom';
import React, { useEffect, useState } from 'react';
import { Mail, MessageCircle, X, Send, Loader2 } from 'lucide-react';
import toast from 'react-hot-toast';
import api, { errorMessage } from '../utils/api';

/** Send photos by email or WhatsApp. Used from the gallery, photo details, people and the assistant. */
const ShareDialog = ({ photoIds, initialMethod, initialRecipient, onClose, onSent }) => {
    const [method, setMethod] = useState(initialMethod === 'whatsapp' ? 'whatsapp' : 'email');
    const [recipient, setRecipient] = useState(initialRecipient || '');
    const [message, setMessage] = useState('');
    const [sending, setSending] = useState(false);
    const [contacts, setContacts] = useState([]);
    const [status, setStatus] = useState(null);

    useEffect(() => {
        api.get('/people').then(({ data }) => setContacts(data)).catch(() => {});
        api.get('/delivery/status').then(({ data }) => setStatus(data)).catch(() => {});
    }, []);

    const options = contacts
        .map((p) => ({ name: p.name, value: method === 'email' ? p.email : p.phone }))
        .filter((c) => c.value);

    const submit = async (e) => {
        e.preventDefault();
        if (!recipient.trim()) return toast.error(method === 'email' ? 'Enter an email address' : 'Enter a WhatsApp number');
        setSending(true);
        try {
            const body = { photo_ids: photoIds, message: message || undefined };
            const { data } =
                method === 'email'
                    ? await api.post('/delivery/email', { ...body, email: recipient.trim() })
                    : await api.post('/delivery/whatsapp', { ...body, phone: recipient.trim() });
            if (data.failed) {
                // 207: some photos went through, some did not
                toast.error(data.error || `${data.failed} photo(s) could not be sent`, { duration: 6000 });
            } else {
                toast.success(data.message || 'Sent!');
            }
            onSent?.();
            onClose();
        } catch (err) {
            toast.error(errorMessage(err, 'Delivery failed'));
        } finally {
            setSending(false);
        }
    };

    const warning =
        status &&
        (method === 'email'
            ? !status.email?.configured && 'Email is not configured on the server (GMAIL_EMAIL / GMAIL_PASSWORD).'
            : !status.whatsapp?.ready &&
              (status.whatsapp?.error || `WhatsApp service is not ready (${status.whatsapp?.state || 'offline'}). Scan the QR code in its logs.`));

    return createPortal(
        <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/60 p-4" onClick={onClose}>
            <form onSubmit={submit} onClick={(e) => e.stopPropagation()} className="bg-white rounded-3xl w-full max-w-md p-6 space-y-4 shadow-2xl">
                <div className="flex justify-between items-center">
                    <h3 className="text-lg font-bold text-slate-800">
                        Share {photoIds.length} photo{photoIds.length !== 1 ? 's' : ''}
                    </h3>
                    <button type="button" onClick={onClose} className="p-2 hover:bg-slate-100 rounded-full" aria-label="Close">
                        <X size={18} />
                    </button>
                </div>

                <div className="grid grid-cols-2 gap-2">
                    {[
                        ['email', Mail, 'Email'],
                        ['whatsapp', MessageCircle, 'WhatsApp'],
                    ].map(([key, Icon, label]) => (
                        <button
                            type="button"
                            key={key}
                            onClick={() => setMethod(key)}
                            className={`flex items-center justify-center gap-2 p-3 rounded-xl border text-sm font-semibold ${method === key ? 'border-indigo-500 bg-indigo-50 text-indigo-700' : 'border-slate-200 text-slate-500'}`}
                        >
                            <Icon size={16} /> {label}
                        </button>
                    ))}
                </div>

                <div>
                    <label className="text-xs font-bold text-slate-400 uppercase">{method === 'email' ? 'Recipient email' : 'WhatsApp number (with country code)'}</label>
                    <input
                        list="share-contacts"
                        value={recipient}
                        onChange={(e) => setRecipient(e.target.value)}
                        placeholder={method === 'email' ? 'friend@example.com' : '919876543210'}
                        className="mt-1 w-full p-3 bg-slate-50 rounded-xl border border-slate-200 text-sm outline-none focus:border-indigo-500"
                        autoFocus
                    />
                    <datalist id="share-contacts">
                        {options.map((c) => (
                            <option key={c.name + c.value} value={c.value}>
                                {c.name}
                            </option>
                        ))}
                    </datalist>
                </div>

                <div>
                    <label className="text-xs font-bold text-slate-400 uppercase">Message (optional)</label>
                    <textarea
                        value={message}
                        onChange={(e) => setMessage(e.target.value)}
                        rows={2}
                        placeholder="Sharing these memories with you!"
                        className="mt-1 w-full p-3 bg-slate-50 rounded-xl border border-slate-200 text-sm outline-none focus:border-indigo-500"
                    />
                </div>

                {warning && <p className="text-xs text-amber-700 bg-amber-50 border border-amber-200 rounded-xl p-3">{warning}</p>}

                <button disabled={sending} className="w-full bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white p-3 rounded-xl font-bold flex items-center justify-center gap-2">
                    {sending ? <Loader2 size={16} className="animate-spin" /> : <Send size={16} />}
                    {sending ? 'Sending...' : 'Send'}
                </button>
            </form>
        </div>,
        document.body
    );
};

export default ShareDialog;
