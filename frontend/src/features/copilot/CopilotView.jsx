import React, { useState, useRef, useEffect } from 'react';
import { api } from '../../mocks/api';
import { Card } from '../../components/ui/Card';
import { Bot, User, Camera, Mic, Send, Paperclip, CheckCircle2, AlertTriangle, FileText, X } from 'lucide-react';
import { Button } from '../../components/ui/Button';
import { cn } from '../../utils/classnames';
import { Badge } from '../../components/ui/Badge';

export function CopilotView() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [attachment, setAttachment] = useState(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSend = async () => {
    if ((!input.trim() && !attachment) || isLoading) return;

    const userMsg = {
      id: Date.now(),
      role: 'user',
      content: input,
      attachment: attachment
    };

    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setAttachment(null);
    setIsLoading(true);

    try {
      const response = await api.askCopilot(userMsg.content);
      const aiMsg = {
        id: Date.now() + 1,
        role: 'assistant',
        content: response.answer,
        confidence: response.confidence,
        citations: response.citations
      };
      setMessages(prev => [...prev, aiMsg]);
    } catch (e) {
      console.error(e);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] max-w-4xl mx-auto border border-slate-200 rounded-xl overflow-hidden bg-white shadow-industrial-lg">
      <div className="flex items-center gap-3 bg-slate-50 border-b border-slate-200 p-4 shrink-0">
        <div className="h-10 w-10 rounded-full bg-blue-600/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
          <Bot className="h-6 w-6" />
        </div>
        <div>
          <h2 className="text-lg font-semibold text-slate-900 m-0 leading-tight">Expert Knowledge Copilot</h2>
          <p className="text-xs text-emerald-600 m-0">Online - Ready to assist</p>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-6">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center space-y-4 text-slate-500">
            <Bot className="h-16 w-16 text-slate-400" />
            <div>
              <p className="text-lg font-medium text-slate-700">How can I help you today?</p>
              <p className="text-sm">Try asking about equipment health, compliance, or past RCA findings.</p>
            </div>
            <div className="flex flex-wrap justify-center gap-2 mt-4 max-w-lg">
              <Badge variant="outline" className="cursor-pointer hover:bg-slate-100 p-2" onClick={() => setInput("What's the last inspection finding on Compressor C-204?")}>What's the last inspection finding on Compressor C-204?</Badge>
              <Badge variant="outline" className="cursor-pointer hover:bg-slate-100 p-2" onClick={() => setInput("Show me open compliance gaps")}>Show me open compliance gaps</Badge>
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} />
        ))}
        
        {isLoading && (
          <div className="flex justify-start">
            <div className="bg-slate-100 rounded-2xl rounded-tl-sm px-4 py-3 flex gap-1">
              <div className="h-2 w-2 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
              <div className="h-2 w-2 bg-blue-500 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
              <div className="h-2 w-2 bg-blue-500 rounded-full animate-bounce"></div>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="p-4 bg-slate-50 border-t border-slate-200 shrink-0">
        {attachment && (
          <div className="mb-2 inline-flex items-center gap-2 bg-white border border-slate-300 rounded px-2 py-1 text-xs text-slate-700">
            <Camera className="h-3 w-3 text-slate-500" />
            Mock_Photo_Attachment.jpg
            <button onClick={() => setAttachment(null)} className="ml-2 text-slate-500 hover:text-slate-700"><X className="h-3 w-3" /></button>
          </div>
        )}
        <div className="flex items-end gap-2 bg-white border border-slate-300 rounded-xl p-2 focus-within:border-blue-500 focus-within:ring-1 focus-within:ring-blue-500 transition-all">
          <Button variant="ghost" size="icon" className="h-9 w-9 text-slate-500 shrink-0" onClick={() => setAttachment(true)}>
            <Camera className="h-5 w-5" />
          </Button>
          <textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Ask anything about your plant... (Shift+Enter for new line)"
            className="flex-1 max-h-32 min-h-[40px] bg-transparent border-0 text-slate-900 text-sm focus:ring-0 resize-none py-2 px-1 custom-scrollbar"
            rows={1}
          />
          <Button variant="ghost" size="icon" className="h-9 w-9 text-slate-500 shrink-0">
            <Mic className="h-5 w-5" />
          </Button>
          <Button 
            size="icon" 
            className="h-9 w-9 shrink-0 bg-blue-600 hover:bg-blue-500 text-white rounded-lg"
            onClick={handleSend}
            disabled={(!input.trim() && !attachment) || isLoading}
          >
            <Send className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}

function ChatMessage({ message }) {
  const isAi = message.role === 'assistant';

  return (
    <div className={cn("flex w-full gap-4", isAi ? "justify-start" : "justify-end")}>
      {isAi && (
        <div className="h-8 w-8 rounded-full bg-blue-600/20 border border-blue-500/30 flex items-center justify-center shrink-0 mt-1">
          <Bot className="h-4 w-4 text-blue-400" />
        </div>
      )}
      
      <div className={cn(
        "max-w-[85%] md:max-w-[75%] rounded-2xl px-4 py-3 shadow-sm",
        isAi ? "bg-slate-100 rounded-tl-sm border border-slate-200 text-slate-900" : "bg-blue-600 text-white rounded-tr-sm"
      )}>
        {message.attachment && (
          <div className="mb-3 h-32 w-48 bg-white rounded border border-slate-200 flex items-center justify-center">
            <Camera className="h-8 w-8 text-slate-400" />
          </div>
        )}
        <div className="text-sm whitespace-pre-wrap leading-relaxed">{message.content}</div>
        
        {isAi && message.citations && message.citations.length > 0 && (
          <div className="mt-4 pt-3 border-t border-slate-200">
            <div className="text-xs text-slate-500 mb-2 flex items-center gap-2">
              <FileText className="h-3 w-3" />
              Sources
            </div>
            <div className="flex flex-wrap gap-2">
              {message.citations.map((cite, idx) => (
                <div key={idx} className="flex items-center gap-1.5 bg-white border border-slate-200 rounded px-2 py-1 text-xs text-blue-600 cursor-pointer hover:bg-slate-50 transition-colors group">
                  <span className="font-mono opacity-60">[{idx+1}]</span>
                  <span className="truncate max-w-[150px] group-hover:underline">{cite.title}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {isAi && message.confidence && (
          <div className="mt-3 flex items-center gap-1.5 text-[10px] uppercase font-bold tracking-wider">
            {message.confidence > 0.9 ? (
              <><CheckCircle2 className="h-3 w-3 text-emerald-600" /><span className="text-emerald-600">High Confidence ({(message.confidence*100).toFixed(0)}%)</span></>
            ) : (
              <><AlertTriangle className="h-3 w-3 text-amber-600" /><span className="text-amber-600">Medium Confidence ({(message.confidence*100).toFixed(0)}%)</span></>
            )}
          </div>
        )}
      </div>

      {!isAi && (
        <div className="h-8 w-8 rounded-full bg-slate-200 flex items-center justify-center shrink-0 mt-1">
          <User className="h-4 w-4 text-slate-600" />
        </div>
      )}
    </div>
  );
}
