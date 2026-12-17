import { useCallback, useState } from 'react';
import api, { errorMessage } from '../utils/api';

const WELCOME = {
    role: 'bot',
    text: 'Hi! I am Drishyamitra. Try "Who is in my photos?", "Show me photos of Priya" or "Send Rohan\'s photos to rohan@example.com".',
};

/** Shared conversation state for the floating assistant and the full chat page. */
export const useChat = () => {
    const [messages, setMessages] = useState([WELCOME]);
    const [isTyping, setIsTyping] = useState(false);

    const send = useCallback(async (text) => {
        const query = text.trim();
        if (!query) return;
        setMessages((m) => [...m, { role: 'user', text: query }]);
        setIsTyping(true);
        try {
            const { data } = await api.post('/chat/ask', { query });
            setMessages((m) => [
                ...m,
                { role: 'bot', text: data.answer, photos: data.photos || [], pendingAction: data.pending_action },
            ]);
        } catch (err) {
            setMessages((m) => [...m, { role: 'bot', text: errorMessage(err, 'The assistant is offline right now.'), error: true }]);
        } finally {
            setIsTyping(false);
        }
    }, []);

    const clear = useCallback(() => setMessages([WELCOME]), []);

    return { messages, isTyping, send, clear };
};

export default useChat;
