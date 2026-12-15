import React, { useEffect, useState } from "react";
import { Bot, Send, Sparkles, Trash2, X } from "lucide-react";
import { api } from "../api/client";
import { useAuth } from "../context/AuthContext";
import { useModule } from "../context/ModuleContext";
import { Badge } from "../components/Badge";

interface ChatMsg {
  id: number;
  module_context: string;
  role: string;
  content: string;
  provider_mode: string;
  created_at: string;
}

export const AssistantPanel: React.FC<{
  embedded?: boolean;
}> = ({ embedded = false }) => {
  const { user } = useAuth();
  const { activeModule, setActiveModule, assistantOpen, setAssistantOpen, contextRefId } =
    useModule();

  const canSports =
    user?.role === "sports_user" || user?.role === "sports_physio" || user?.role === "admin";
  const canInfant =
    user?.role === "parent" || user?.role === "infant_clinician" || user?.role === "admin";

  const effectiveModule =
    activeModule === "infant" && canInfant
      ? "infant"
      : activeModule === "sports" && canSports
      ? "sports"
      : canInfant
      ? "infant"
      : "sports";

  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [suggestions, setSuggestions] = useState<string[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!user) return;
    if (!embedded && !assistantOpen) return;

    let cancelled = false;
    const load = async () => {
      setLoading(true);
      setError(null);
      try {
        const [hist, sugg] = await Promise.all([
          api.get<ChatMsg[]>(`/assistant/history?module_context=${effectiveModule}`),
          api.get<{ suggested_questions: string[] }>(
            `/assistant/suggestions?module_context=${effectiveModule}`
          ),
        ]);
        if (!cancelled) {
          setMessages(hist);
          setSuggestions(sugg.suggested_questions);
        }
      } catch (err: any) {
        if (!cancelled) setError(err?.message || "Failed to load assistant history.");
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => {
      cancelled = true;
    };
  }, [user, embedded, assistantOpen, effectiveModule]);

  const sendMessage = async (textToSend?: string) => {
    const content = (textToSend ?? input).trim();
    if (!content || sending) return;
    setSending(true);
    setError(null);
    try {
      const res = await api.post<{
        user_message: ChatMsg;
        assistant_message: ChatMsg;
        suggested_questions: string[];
      }>("/assistant/chat", {
        module_context: effectiveModule,
        message: content,
        context_ref_id: contextRefId,
      });
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      setSuggestions(res.suggested_questions);
      if (!textToSend) setInput("");
    } catch (err: any) {
      setError(err?.message || "Assistant request failed.");
    } finally {
      setSending(false);
    }
  };

  const clearHistory = async () => {
    try {
      await api.delete(`/assistant/history?module_context=${effectiveModule}`);
      setMessages([]);
    } catch (err: any) {
      setError(err?.message || "Could not clear conversation.");
    }
  };

  const panelBody = (
    <div className="flex flex-col h-full bg-white">
      <div className="flex items-center justify-between border-b border-[#E5E2DC] px-4 py-3 bg-[#181A1F] text-white">
        <div className="flex items-center gap-2">
          <Bot className="w-5 h-5 text-[#F97316]" />
          <div>
            <div className="text-sm font-semibold">MOVEWISE AI ASSISTANT</div>
            <div className="text-[11px] text-gray-300">
              {effectiveModule === "sports" ? "Sports Movement Context" : "Infant Development Context"}
            </div>
          </div>
        </div>
        <div className="flex items-center gap-2">
          {user?.role === "admin" && (
            <select
              value={effectiveModule}
              onChange={(e) => setActiveModule(e.target.value as "sports" | "infant")}
              className="rounded bg-[#242830] px-2 py-1 text-xs text-white border border-[#343942]"
            >
              <option value="sports">Sports</option>
              <option value="infant">Infant</option>
            </select>
          )}
          <button
            onClick={clearHistory}
            title="Clear module chat history"
            className="p-1.5 rounded hover:bg-[#242830] text-gray-300"
          >
            <Trash2 className="w-4 h-4" />
          </button>
          {!embedded && (
            <button
              onClick={() => setAssistantOpen(false)}
              className="p-1.5 rounded hover:bg-[#242830] text-gray-300"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>
      </div>

      <div className="px-4 py-2 bg-[#FFF5F0] border-b border-[#FED7AA] text-[11px] text-[#9A3412]">
        Non-diagnostic educational support only. Does not diagnose injuries or cerebral palsy, and is
        distinct from clinician-entered guidance.
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-[#F7F6F3]">
        {loading && <div className="text-xs text-[#6A6F78]">Loading conversation...</div>}
        {error && <div className="text-xs text-red-600 bg-red-50 p-2 rounded">{error}</div>}
        {!loading && messages.length === 0 && (
          <div className="text-sm text-[#5C616B] bg-white border border-[#E5E2DC] rounded-xl p-4">
            <div className="font-medium text-[#181A1F] mb-2 flex items-center gap-1.5">
              <Sparkles className="w-4 h-4 text-[#EA580C]" />
              Ask MOVEWISE AI Assistant ({effectiveModule} module)
            </div>
            <p className="text-xs mb-3">
              Contexts are strictly isolated between Sports and Infant modules. Try a suggested question:
            </p>
            <div className="space-y-1.5">
              {suggestions.map((q) => (
                <button
                  key={q}
                  onClick={() => sendMessage(q)}
                  className="block w-full text-left text-xs px-3 py-2 rounded-lg border border-[#E5E2DC] hover:border-[#EA580C] hover:bg-[#FFF5F0] transition"
                >
                  {q}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m) => (
          <div
            key={m.id}
            className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
          >
            <div
              className={`max-w-[88%] rounded-xl px-3.5 py-2.5 text-sm whitespace-pre-wrap ${
                m.role === "user"
                  ? "bg-[#181A1F] text-white"
                  : "bg-white border border-[#E5E2DC] text-[#181A1F]"
              }`}
            >
              {m.content}
            </div>
            {m.role === "assistant" && (
              <div className="mt-1">
                <Badge tone={m.provider_mode === "llm" ? "coral" : "neutral"}>
                  {m.provider_mode === "llm" ? "LLM Mode" : "Rule-Based Fallback"}
                </Badge>
              </div>
            )}
          </div>
        ))}
        {sending && (
          <div className="text-xs text-[#6A6F78] italic">MOVEWISE AI Assistant is thinking...</div>
        )}
      </div>

      {messages.length > 0 && suggestions.length > 0 && (
        <div className="px-3 py-2 border-t border-[#E5E2DC] bg-white flex gap-1.5 overflow-x-auto">
          {suggestions.slice(0, 2).map((q) => (
            <button
              key={q}
              onClick={() => sendMessage(q)}
              className="shrink-0 text-[11px] px-2.5 py-1 rounded-full border border-[#E5E2DC] hover:border-[#EA580C] text-[#343942]"
            >
              {q}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          sendMessage();
        }}
        className="border-t border-[#E5E2DC] p-3 bg-white flex gap-2"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder={`Ask about ${effectiveModule === "sports" ? "exercises or measurements" : "infant records or screening"}...`}
          className="mw-input flex-1"
        />
        <button type="submit" disabled={sending || !input.trim()} className="mw-btn-primary px-3">
          <Send className="w-4 h-4" />
        </button>
      </form>
    </div>
  );

  if (embedded) {
    return <div className="mw-card overflow-hidden h-[620px]">{panelBody}</div>;
  }

  if (!assistantOpen) return null;

  return (
    <div className="fixed bottom-4 right-4 z-50 w-[92vw] max-w-md h-[560px] rounded-2xl shadow-2xl border border-[#D4D0C8] overflow-hidden">
      {panelBody}
    </div>
  );
};
