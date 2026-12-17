import React from 'react';
import { Bot, Trash2 } from 'lucide-react';
import { useChat } from '../hooks/useChat';
import ChatMessages from '../components/ChatMessages';
import ChatInput from '../components/ChatInput';

const SUGGESTIONS = ['Who is in my photos?', 'Show me photos from this year', 'Show me photos of ...', "Send ...'s photos to name@example.com"];

const Chatbot = () => {
    const { messages, isTyping, send, clear } = useChat();
    const year = new Date().getFullYear();

    return (
        <div className="flex flex-col h-[calc(100vh-10rem)] md:h-[calc(100vh-8rem)] bg-white rounded-3xl border border-slate-200 overflow-hidden">
            <div className="flex items-center justify-between p-4 border-b">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 bg-indigo-600 rounded-xl flex items-center justify-center text-white">
                        <Bot size={20} />
                    </div>
                    <div>
                        <h2 className="font-bold text-slate-800">Drishyamitra Assistant</h2>
                        <p className="text-xs text-slate-400">Search and share your photos in plain language (or by voice)</p>
                    </div>
                </div>
                <button onClick={clear} className="text-slate-400 hover:text-red-500 p-2" title="Clear conversation">
                    <Trash2 size={18} />
                </button>
            </div>

            <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-4 bg-slate-50">
                <ChatMessages messages={messages} isTyping={isTyping} />
            </div>

            {messages.length <= 1 && (
                <div className="flex flex-wrap gap-2 px-4 pt-3">
                    {SUGGESTIONS.map((s) => s.replace('this year', String(year))).map((s) => (
                        <button
                            key={s}
                            onClick={() => !s.includes('...') && send(s)}
                            className={`text-xs px-3 py-1.5 rounded-full border ${s.includes('...') ? 'border-dashed border-slate-200 text-slate-400 cursor-default' : 'border-indigo-200 text-indigo-600 hover:bg-indigo-50'}`}
                        >
                            {s}
                        </button>
                    ))}
                </div>
            )}

            <ChatInput onSend={send} disabled={isTyping} />
        </div>
    );
};

export default Chatbot;
