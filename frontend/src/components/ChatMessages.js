import React, { useEffect, useRef, useState } from 'react';
import { Send } from 'lucide-react';
import { photoUrl } from '../utils/api';
import PhotoModal from './PhotoModal';
import ShareDialog from './ShareDialog';

/** Renders a conversation, including photo results and "confirm send" actions. */
const ChatMessages = ({ messages, isTyping, compact = false }) => {
    const endRef = useRef(null);
    const [openPhoto, setOpenPhoto] = useState(null);
    const [share, setShare] = useState(null);

    useEffect(() => {
        endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'end' });
    }, [messages, isTyping]);

    const maxThumbs = compact ? 6 : 12;

    return (
        <>
            {messages.map((m, i) => (
                <div key={i} className={`flex ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div
                        className={`max-w-[85%] p-3 rounded-2xl ${compact ? 'text-xs' : 'text-sm'} ${
                            m.role === 'user' ? 'bg-indigo-600 text-white' : m.error ? 'bg-red-50 border border-red-200 text-red-700' : 'bg-white border text-slate-800'
                        }`}
                    >
                        <p className="whitespace-pre-wrap">{m.text}</p>
                        {m.photos?.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 mt-2">
                                {m.photos.slice(0, maxThumbs).map((p) => (
                                    <img
                                        key={p.id}
                                        src={photoUrl(p.id)}
                                        alt={p.original_name}
                                        onClick={() => setOpenPhoto(p)}
                                        className={`${compact ? 'w-16 h-16' : 'w-24 h-24'} object-cover rounded-lg cursor-pointer hover:opacity-80`}
                                    />
                                ))}
                            </div>
                        )}
                        {m.photos?.length > maxThumbs && <p className="text-[11px] text-slate-400 mt-1">+{m.photos.length - maxThumbs} more</p>}
                        {m.pendingAction && (
                            <button
                                onClick={() => setShare(m.pendingAction)}
                                className="mt-2 w-full bg-indigo-600 text-white rounded-xl py-2 text-xs font-bold flex items-center justify-center gap-1.5"
                            >
                                <Send size={13} /> {m.pendingAction.recipient ? 'Review & send' : 'Choose recipient'}
                            </button>
                        )}
                    </div>
                </div>
            ))}
            {isTyping && <div className="text-slate-400 text-xs italic">Drishyamitra is thinking...</div>}
            <div ref={endRef} />
            {openPhoto && <PhotoModal photo={openPhoto} onClose={() => setOpenPhoto(null)} />}
            {share && (
                <ShareDialog
                    photoIds={share.photo_ids}
                    initialMethod={share.method}
                    initialRecipient={share.recipient}
                    onClose={() => setShare(null)}
                />
            )}
        </>
    );
};

export default ChatMessages;
