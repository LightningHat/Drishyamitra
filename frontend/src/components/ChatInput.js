import React, { useState } from 'react';
import { Send, Mic, MicOff } from 'lucide-react';
import { useVoiceInput } from '../hooks/useVoiceInput';

const ChatInput = ({ onSend, disabled, compact = false }) => {
    const [input, setInput] = useState('');
    const { isListening, isSupported, startListening, stopListening } = useVoiceInput((text) => {
        setInput('');
        onSend(text);
    });

    const submit = () => {
        if (!input.trim() || disabled) return;
        onSend(input);
        setInput('');
    };

    return (
        <div className={`border-t flex items-center gap-2 bg-white ${compact ? 'p-2' : 'p-3'}`}>
            <input
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && submit()}
                className={`flex-1 px-2 outline-none ${compact ? 'text-sm' : 'text-base'}`}
                placeholder={isListening ? 'Listening...' : 'Ask about your photos...'}
            />
            {isSupported && (
                <button
                    onClick={isListening ? stopListening : startListening}
                    className={`p-2 rounded-xl ${isListening ? 'bg-red-100 text-red-600 animate-pulse' : 'text-slate-400 hover:text-indigo-600'}`}
                    title="Voice input"
                >
                    {isListening ? <MicOff size={16} /> : <Mic size={16} />}
                </button>
            )}
            <button onClick={submit} disabled={disabled || !input.trim()} className="bg-indigo-600 disabled:opacity-50 text-white p-2 rounded-xl" aria-label="Send">
                <Send size={16} />
            </button>
        </div>
    );
};

export default ChatInput;
