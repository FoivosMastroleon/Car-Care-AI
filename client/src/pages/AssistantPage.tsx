import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { useNavigate, useParams, useSearchParams } from "react-router-dom";
import {
  getConversations,
  getConversation,
  startConversation,
  sendMessage,
  deleteConversation,
} from "@/api/assistant";
import { getMyVehicles } from "@/api/vehicles";
import type { ChatMessage, Conversation, ConversationDetail, Vehicle } from "@/types";
import Markdown from "@/components/Markdown";

const MAX_LENGTH = 2000;

const VEHICLE_SUGGESTIONS = [
  "What maintenance is due soon?",
  "When was my last service?",
  "How much have I spent on this car this year?",
];

const GENERAL_SUGGESTIONS = [
  "What does the check engine light mean?",
  "How often should I change my tyres?",
  "Why does my car pull to one side when braking?",
];

const AssistantPage = () => {
  const { conversationId } = useParams<{ conversationId: string }>();
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [loadingConversation, setLoadingConversation] = useState(false);
  const [selectedVehicleId, setSelectedVehicleId] = useState(searchParams.get("vehicleId") ?? "");
  const [input, setInput] = useState("");
  const [pendingMessage, setPendingMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const justCreatedId = useRef<string | null>(null);

  const loadConversations = () => getConversations().then(setConversations);

  useEffect(() => {
    loadConversations();
    getMyVehicles().then(setVehicles);
  }, []);

  useEffect(() => {
    setError(null);
    if (!conversationId) {
      setConversation(null);
      return;
    }
    if (justCreatedId.current === conversationId) {
      justCreatedId.current = null;
      return;
    }

    setLoadingConversation(true);
    getConversation(conversationId)
      .then(setConversation)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load conversation"))
      .finally(() => setLoadingConversation(false));
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [conversation?.messages.length, pendingMessage]);

  const vehicleName = (id: string | null) => {
    if (!id) return "General question";
    const vehicle = vehicles.find((v) => v.id === id);
    return vehicle ? `${vehicle.make} ${vehicle.model} (${vehicle.licensePlate})` : "Vehicle";
  };

  const handleSend = async (text: string) => {
    const message = text.trim();
    if (!message || pendingMessage) return;

    setError(null);
    setPendingMessage(message);
    setInput("");
    try {
      if (conversation) {
        const exchange = await sendMessage(conversation.id, message);
        setConversation((current) =>
          current
            ? { ...current, messages: [...current.messages, exchange.userMessage, exchange.assistantMessage] }
            : current
        );
      } else {
        const created = await startConversation(message, selectedVehicleId || null);
        justCreatedId.current = created.id;
        setConversation(created);
        navigate(`/assistant/${created.id}`, { replace: true });
      }
      loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Something went wrong");
      setInput(message);
    } finally {
      setPendingMessage(null);
    }
  };

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend(input);
    }
  };

  const handleNewChat = () => {
    setInput("");
    setError(null);
    navigate("/assistant");
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm("Delete this conversation?")) return;
    try {
      await deleteConversation(id);
      if (id === conversationId) navigate("/assistant");
      loadConversations();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete conversation");
    }
  };

  const messages: ChatMessage[] = conversation?.messages ?? [];
  const suggestions = selectedVehicleId ? VEHICLE_SUGGESTIONS : GENERAL_SUGGESTIONS;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-[16rem_1fr] gap-5 lg:h-[calc(100vh-14rem)] lg:min-h-[32rem]">
      <aside className="bg-white rounded-2xl border border-slate-200 shadow-sm p-3 flex flex-col max-h-64 lg:max-h-none">
        <button
          onClick={handleNewChat}
          className="w-full px-3 py-2 mb-3 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors"
        >
          + New chat
        </button>
        <div className="flex-1 overflow-y-auto space-y-1">
          {conversations.length === 0 && <p className="text-xs text-slate-400 px-2">No conversations yet.</p>}
          {conversations.map((item) => (
            <div
              key={item.id}
              onClick={() => navigate(`/assistant/${item.id}`)}
              className={`group flex items-start justify-between gap-2 px-2 py-2 rounded-lg cursor-pointer text-sm ${
                item.id === conversationId ? "bg-brand-50 text-brand-700" : "text-slate-700 hover:bg-slate-100"
              }`}
            >
              <div className="min-w-0">
                <p className="truncate">{item.title}</p>
                <p className="text-xs text-slate-400 truncate">{vehicleName(item.vehicleId)}</p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(item.id);
                }}
                className="text-slate-300 hover:text-red-600 opacity-0 group-hover:opacity-100 transition-opacity"
                aria-label="Delete conversation"
              >
                ✕
              </button>
            </div>
          ))}
        </div>
      </aside>

      <section className="bg-white rounded-2xl border border-slate-200 shadow-sm flex flex-col min-h-[28rem]">
        <header className="px-5 py-3 border-b border-slate-200 flex items-center gap-3">
          <h1 className="font-semibold text-slate-900">AI Assistant</h1>
          {conversation ? (
            <span className="text-sm text-slate-500 truncate">· {vehicleName(conversation.vehicleId)}</span>
          ) : (
            <select
              value={selectedVehicleId}
              onChange={(e) => setSelectedVehicleId(e.target.value)}
              className="ml-auto border border-slate-300 rounded-lg px-2 py-1 text-sm focus:outline-none focus:border-brand-500"
            >
              <option value="">General question</option>
              {vehicles.map((vehicle) => (
                <option key={vehicle.id} value={vehicle.id}>
                  {vehicle.make} {vehicle.model} ({vehicle.licensePlate})
                </option>
              ))}
            </select>
          )}
        </header>

        <div className="flex-1 overflow-y-auto px-5 py-4 space-y-4">
          {loadingConversation ? (
            <p className="text-sm text-slate-500">Loading...</p>
          ) : messages.length === 0 && !pendingMessage ? (
            <div className="h-full flex flex-col items-center justify-center text-center gap-4 py-8">
              <p className="text-slate-500 text-sm max-w-md">
                {selectedVehicleId
                  ? "Ask about this vehicle. The assistant can see its maintenance status, service history and this year's expenses."
                  : "Ask any car question, or pick a vehicle above for answers based on your own data."}
              </p>
              <div className="flex flex-wrap justify-center gap-2">
                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => handleSend(suggestion)}
                    className="px-3 py-1.5 text-sm rounded-full border border-slate-300 text-slate-600 hover:border-brand-500 hover:text-brand-700 transition-colors"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((message) => (
                <MessageBubble key={message.id} role={message.role} content={message.content} />
              ))}
              {pendingMessage && (
                <>
                  <MessageBubble role="user" content={pendingMessage} />
                  <div className="text-sm text-slate-400 animate-pulse">Thinking...</div>
                </>
              )}
            </>
          )}
          <div ref={bottomRef} />
        </div>

        <footer className="border-t border-slate-200 p-3">
          {error && <p className="text-red-600 text-sm mb-2">{error}</p>}
          <div className="flex items-end gap-2">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              maxLength={MAX_LENGTH}
              rows={2}
              placeholder="Ask something... (Enter to send, Shift+Enter for a new line)"
              className="flex-1 resize-none border border-slate-300 rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-brand-500"
            />
            <button
              onClick={() => handleSend(input)}
              disabled={!input.trim() || !!pendingMessage}
              className="px-4 py-2 bg-brand-600 text-white rounded-lg text-sm font-medium hover:bg-brand-700 transition-colors disabled:opacity-50"
            >
              Send
            </button>
          </div>
          {input.length > MAX_LENGTH - 200 && (
            <p className="text-xs text-slate-400 mt-1 text-right">
              {input.length}/{MAX_LENGTH}
            </p>
          )}
        </footer>
      </section>
    </div>
  );
};

const MessageBubble = ({ role, content }: { role: ChatMessage["role"]; content: string }) =>
  role === "user" ? (
    <div className="flex justify-end">
      <div className="max-w-[80%] bg-brand-600 text-white rounded-2xl rounded-br-sm px-4 py-2 text-sm whitespace-pre-wrap">
        {content}
      </div>
    </div>
  ) : (
    <div className="flex justify-start">
      <div className="max-w-[80%] bg-slate-50 border border-slate-200 text-slate-800 rounded-2xl rounded-bl-sm px-4 py-2 text-sm">
        <Markdown>{content}</Markdown>
      </div>
    </div>
  );

export default AssistantPage;
