import React, { useState, useEffect, useRef, useCallback } from 'react';
import { useCaptainByte } from '../captain_byte/CaptainByteContext';
import './coaching.css';

/**
 * Captain Byte — Contextual Teaching Companion
 * 
 * A context-aware AI teaching assistant that provides:
 * - Context-aware guidance based on current learning activity
 * - Progressive hints (never answers during assessments)
 * - Misconception detection and repair guidance
 * - Company preparation guidance
 * - Progress explanations
 * 
 * All AI interactions go through the server — Captain Byte never makes
 * direct AI calls from the frontend.
 */
export function CaptainBytePanel({
  lessonId,
  skillId,
  activityType = 'learn',
  currentStep,
  code,
  answer,
  language = 'en',
  onHint,
  onExplanation,
  onError,
}: {
  lessonId?: string;
  skillId: string;
  activityType?: 'learn' | 'practice' | 'assessment' | 'interview' | 'review';
  currentStep?: number;
  code?: string;
  answer?: string;
  language?: string;
  onHint?: (hint: string) => void;
  onExplanation?: (explanation: string) => void;
  onError?: (error: string) => void;
}) {
  const { captainByte, isAvailable } = useCaptainByte();
  const [isOpen, setIsOpen] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [userMessage, setUserMessage] = useState('');
  const [messages, setMessages] = useState<Array<{ role: 'user' | 'captain'; text: string; timestamp: number }>>([]);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Initialize with welcome message
  useEffect(() => {
    if (isOpen && messages.length === 0) {
      const welcomeMsg = `Captain Byte: Hello! I'm your learning companion. I can help explain concepts, give hints, and guide your practice. What would you like to explore?`;
      setMessages([{ role: 'captain', text: welcomeMsg, timestamp: Date.now() }]);
    }
  }, [isOpen, isAvailable]);

  const scrollToBottom = useCallback(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, []);

  const addMessage = useCallback((role: 'user' | 'captain', text: string) => {
    setMessages(prev => {
      const newMessages = [...prev, { role, text, timestamp: Date.now() }];
      return newMessages.slice(-50); // Keep last 50 messages
    });
    scrollRef.current?.scrollTop = scrollRef.current.scrollHeight;
  }, []);

  const sendMessage = useCallback(async (e: React.FormEvent) => {
    e.preventDefault();
    if (!userMessage.trim() || isTyping) return;

    setIsTyping(true);
    setError(null);
    addMessage('user', userMessage);
    const userMsg = userMessage;
    setUserMessage('');

    try {
      const response = await captainByte.chat({
        userId: 'current-user', // In production, this comes from auth context
        skillId,
        activityType,
        currentStep,
        code,
        answer,
        language,
        studentMessage: userMsg,
      });

      if (response.error) {
        setError(response.error);
        addMessage('captain', "Captain Byte: I'm having trouble connecting right now. Please try again later.");
      } else {
        addMessage('captain', response.message);
        if (response.suggestedNextStep) {
          setTimeout(() => {
            addMessage('captain', `💡 Next step: ${response.suggestedNextStep}`);
          }, 1000);
        }
        if (onHint && response.hintLevel > 0) {
          onHint(response.message);
        }
        if (onExplanation && response.explanation) {
          onExplanation(response.explanation);
        }
      }
    } catch (err) {
      setError('Captain Byte is temporarily unavailable.');
      addMessage('captain', "Captain Byte: I'm temporarily unavailable. Please try again later.");
    } finally {
      setIsTyping(false);
    }
  }, [skillId, activityType, currentStep, code, answer, language, captainByte, isTyping, addMessage, onHint, onExplanation]);

  const toggle = useCallback(() => setIsOpen(prev => !prev), []);

  if (!isAvailable) {
    return (
      <button
        className="captain-byte-btn captain-byte-btn--disabled"
        onClick={() => setIsOpen(false)}
        disabled
        title="Captain Byte is currently unavailable"
      >
        <span className="captain-byte-icon">🤖</span>
        <span className="captain-byte-label">Captain Byte</span>
        <span className="captain-byte-badge">Offline</span>
      </button>
    );
  }

  return (
    <div className="captain-byte">
      {/* Toggle button */}
      <button
        className={`captain-byte-toggle ${isOpen ? 'captain-byte-toggle--open' : ''}`}
        onClick={toggle}
        aria-label={isOpen ? 'Close Captain Byte' : 'Open Captain Byte'}
        aria-expanded={isOpen}
      >
        <span className="captain-byte-icon">🤖</span>
        <span className="captain-byte-label">Captain Byte</span>
        {isOpen && (
          <span className="captain-byte-badge">
            {messages.filter(m => m.role === 'user').length}
          </span>
        )}
      </button>

      {/* Captain Byte panel */}
      {isOpen && (
        <div className="captain-byte-panel">
          <div className="captain-byte-header">
            <span className="captain-byte-header-title">Captain Byte</span>
            <span className="captain-byte-header-subtitle">Learning Companion</span>
            <button
              className="captain-byte-close"
              onClick={() => setIsOpen(false)}
              aria-label="Close"
            >
              ✕
            </button>
          </div>

          <div className="captain-byte-messages" ref={scrollRef}>
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`captain-byte-message captain-byte-message--${msg.role}`}
              >
                <span className="captain-byte-message-sender">
                  {msg.role === 'captain' ? 'Captain Byte' : 'You'}
                </span>
                <span className="captain-byte-message-text">{msg.text}</span>
              </div>
            ))}
            {isTyping && (
              <div className="captain-byte-message captain-byte-message--captain captain-byte-message--typing">
                <span className="captain-byte-message-sender">Captain Byte</span>
                <span className="captain-byte-message-typing">
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                  <span className="typing-dot"></span>
                </span>
              </div>
            )}
            {error && (
              <div className="captain-byte-message captain-byte-message--error">
                {error}
              </div>
            )}
          </div>

          <form className="captain-byte-input-form" onSubmit={sendMessage}>
            <input
              ref={inputRef}
              type="text"
              placeholder="Ask Captain Byte anything..."
              value={userMessage}
              onChange={e => setUserMessage(e.target.value)}
              onSubmit={sendMessage}
              disabled={isTyping}
              placeholder={isTyping ? "Captain Byte is thinking..." : "Ask Captain Byte anything..."}
            />
            <button
              type="submit"
              className="captain-byte-send-btn"
              disabled={!userMessage.trim() || isTyping}
              aria-label="Send message"
            >
              Send
            </button>
          </form>

          <div className="captain-byte-footer">
            <button
              className="captain-byte-btn captain-byte-btn--hint"
              onClick={() => {
                if (onHint) {
                  addMessage('user', 'Can you give me a hint?');
                  setIsTyping(true);
                  captainByte.getHint({
                    userId: 'current-user',
                    skillId,
                    activityType,
                    currentStep,
                    hintsUsed: messages.filter(m => m.role === 'user' && m.text.includes('hint')).length,
                  }).then(response => {
                    if (response.hint) {
                      addMessage('captain', response.hint);
                      onHint(response.hint);
                    }
                    setIsTyping(false);
                  }).catch(() => setIsTyping(false));
                }
              }
              disabled={isTyping}
              title="Get a hint"
            >
              💡 Hint
            </button>
            <button
              className="captain-byte-btn captain-byte-btn--explain"
              onClick={() => {
                if (onExplanation) {
                  addMessage('user', 'Can you explain this concept?');
                  setIsTyping(true);
                  captainByte.explainConcept({
                    userId: 'current-user',
                    skillId,
                    topic: skillId,
                    language,
                  }).then(response => {
                    if (response.explanation) {
                      addMessage('captain', response.explanation);
                      onExplanation(response.explanation);
                    }
                    setIsTyping(false);
                  }).catch(() => setIsTyping(false));
                }
              }
              disabled={isTyping}
              title="Explain concept"
            >
              📖 Explain
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default CaptainByte;
