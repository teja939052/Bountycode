import React, { useState, useEffect, useRef, useCallback } from 'react';
import './coaching.css';

export interface CaptainBytePanelProps {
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
}

interface ChatMessage {
  role: 'user' | 'captain';
  text: string;
  timestamp: number;
}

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
}: CaptainBytePanelProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [isTyping, setIsTyping] = useState(false);
  const [userMessage, setUserMessage] = useState('');
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [error, setError] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Initialize with welcome message
  useEffect(() => {
    if (isOpen && messages.length === 0) {
      const welcomeMsg = "Captain Byte: Hello! I'm your learning companion. I can help explain concepts, give hints, and guide your practice. What would you like to explore?";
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
      const response = await fetch('/api/v1/captain-byte/respond', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          activity_type: activityType,
          skill_id: skillId,
          language,
          code,
          output: answer,
          student_message: userMsg,
          hints_used: messages.filter(m => m.role === 'user' && m.text.includes('hint')).length,
          attempt_number: 1,
          lesson_id: lessonId,
        }),
      });

      if (response.ok) {
        const data = await response.json();
        if (data.error) {
          setError(data.error);
          addMessage('captain', "Captain Byte: I'm having trouble connecting right now. Please try again later.");
        } else {
          addMessage('captain', data.message || response.message);
          if (response.suggested_next_step) {
            setTimeout(() => {
              addMessage('captain', `💡 Next step: ${response.suggested_next_step}`);
            }, 1000);
          }
          if (onHint && response.hint_level > 0) {
            onHint(response.message);
          }
          if (onExplanation && response.explanation) {
            onExplanation(response.explanation);
          }
        }
      } else {
        setError(`Captain Byte error: ${response.status}`);
        addMessage('captain', "Captain Byte: I'm temporarily unavailable. Please try again later.");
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
                  fetch('/api/v1/captain-byte/hint', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                      skill_id: skillId,
                      activity_type: activityType,
                      current_step: currentStep,
                      hints_used: messages.filter(m => m.role === 'user' && m.text.includes('hint')).length,
                    }),
                  })
                    .then(r => r.json())
                    .then(data => {
                      if (data.hint) {
                        addMessage('captain', data.hint);
                        onHint(data.hint);
                      }
                      setIsTyping(false);
                    }).catch(() => setIsTyping(false));
                  }
                }}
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
                    fetch('/api/v1/captain-byte/explain', {
                      method: 'POST',
                      headers: { 'Content-Type': 'application/json' },
                      body: JSON.stringify({
                        skill_id: skillId,
                        lesson_id: lessonId,
                        question_id: skillId,
                        student_message: 'Can you explain this concept?',
                      }),
                    })
                      .then(r => r.json())
                      .then(data => {
                        if (data.explanation) {
                          addMessage('captain', data.explanation);
                          onExplanation(data.explanation);
                        }
                        setIsTyping(false);
                      }).catch(() => setIsTyping(false));
                    }
                  }}
                  disabled={isTyping}
                  title="Explain concept"
                >
                  📖 Explain
                </button>
              </div>
          </form>
        </div>
      )}
    </div>
  );
}

export default CaptainBytePanel;
