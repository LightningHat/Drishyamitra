import React, { useState } from 'react';
import { MessageSquare, X, Bot } from 'lucide-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useChat } from '../hooks/useChat';
import ChatMessages from './ChatMessages';
import ChatInput from './ChatInput';

/** Floating assistant available on every page. */
const ChatAssistant = () => {
    const [isOpen, setIsOpen] = useState(false);
    const { messages, isTyping, send } = useChat();

    return (
        <div className="fixed bottom-6 right-6 z-40 flex flex-col items-end">
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0, scale: 0.9, y: 10 }}
                        animate={{ opacity: 1, scale: 1, y: 0 }}
                        exit={{ opacity: 0, scale: 0.9, y: 10 }}
                        className="bg-white w-[22rem] max-w-[calc(100vw-3rem)] h-[30rem] rounded-3xl shadow-2xl border border-slate-200 flex flex-col overflow-hidden mb-4"
                    >
                        <div className="bg-indigo-600 p-4 flex justify-between items-center text-white">
                            <span className="font-bold flex items-center">
                                <Bot size={18} className="mr-2" /> AI Assistant
                            </span>
                            <button onClick={() => setIsOpen(false)} aria-label="Close assistant">
                                <X size={18} />
                            </button>
                        </div>
                        <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-slate-50">
                            <ChatMessages messages={messages} isTyping={isTyping} compact />
                        </div>
                        <ChatInput onSend={send} disabled={isTyping} compact />
                    </motion.div>
                )}
            </AnimatePresence>
            <button onClick={() => setIsOpen(!isOpen)} className="bg-indigo-600 hover:bg-indigo-700 text-white p-4 rounded-full shadow-xl" aria-label="Open AI assistant">
                {isOpen ? <X /> : <MessageSquare />}
            </button>
        </div>
    );
};

export default ChatAssistant;
