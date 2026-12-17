import { useCallback, useEffect, useRef, useState } from 'react';
import toast from 'react-hot-toast';

/** Browser speech-to-text (Chrome/Edge). Calls onResult(transcript) when the user stops speaking. */
export const useVoiceInput = (onResult) => {
    const [isListening, setIsListening] = useState(false);
    const recognitionRef = useRef(null);
    const callbackRef = useRef(onResult);
    callbackRef.current = onResult;

    const SpeechRecognition = typeof window !== 'undefined' && (window.SpeechRecognition || window.webkitSpeechRecognition);
    const isSupported = !!SpeechRecognition;

    const startListening = useCallback(() => {
        if (!SpeechRecognition) {
            toast.error('Voice input is not supported in this browser.');
            return;
        }
        const recognition = new SpeechRecognition();
        recognition.lang = 'en-IN';
        recognition.interimResults = false;
        recognition.onstart = () => setIsListening(true);
        recognition.onend = () => setIsListening(false);
        recognition.onerror = (e) => {
            setIsListening(false);
            if (e.error !== 'no-speech' && e.error !== 'aborted') toast.error(`Voice input error: ${e.error}`);
        };
        recognition.onresult = (event) => callbackRef.current?.(event.results[0][0].transcript);
        recognitionRef.current = recognition;
        recognition.start();
    }, [SpeechRecognition]);

    const stopListening = useCallback(() => recognitionRef.current?.stop(), []);

    useEffect(() => () => recognitionRef.current?.abort(), []);

    return { isListening, isSupported, startListening, stopListening };
};

export default useVoiceInput;
