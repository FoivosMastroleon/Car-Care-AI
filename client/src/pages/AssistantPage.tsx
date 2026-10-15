import { useEffect, useRef, useState } from "react";
import type { KeyboardEvent } from "react";
import { Link, useNavigate, useParams, useSearchParams } from "react-router-dom";
import { Bot, Car, MessageSquare, Plus, SendHorizontal, Sparkles, Trash2 } from "lucide-react";
import {
  getConversations,
  getConversation,
  startConversation,
  sendMessage,
  deleteConversation,
} from "@/api/assistant";
import { getMyVehicles } from "@/api/vehicles";
import { useAuth } from "@/context/AuthProvider";
import type { ChatMessage, ConversationDetail, Vehicle } from "@/types";
import Markdown from "@/components/Markdown";
import Spinner from "@/components/Spinner";
import { usePagedList } from "@/lib/usePagedList";
import { initial } from "@/lib/user";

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
  const { user } = useAuth();

  const {
    items: conversations,
    hasMore: hasMoreConversations,
    loadingMore: loadingMoreConversations,
    loadMore: loadMoreConversations,
    reload: loadConversations,
  } = usePagedList((page, pageSize) => getConversations({ page, pageSize }), "conversations");
  const [vehicles, setVehicles] = useState<Vehicle[]>([]);
  const [conversation, setConversation] = useState<ConversationDetail | null>(null);
  const [loadingConversation, setLoadingConversation] = useState(false);
  const [selectedVehicleId, setSelectedVehicleId] = useState(searchParams.get("vehicleId") ?? "");
  const [input, setInput] = useState("");
  const [pendingMessage, setPendingMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const justCreatedId = useRef<string | null>(null);

  useEffect(() => {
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
    return vehicle ? `${vehicle.make} ${vehicle.model}` : "Vehicle";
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
  const userInitial = user ? initial(user) : "?";

  return (
    <div className="grid grid-cols-1 gap-5 lg:h-[calc(100dvh-4rem)] lg:grid-cols-[17rem_1fr]">
      <aside className="card flex max-h-64 flex-col p-3 lg:max-h-none">
        <button onClick={handleNewChat} className="btn btn-primary mb-3 w-full">
          <Plus size={16} /> New chat
        </button>
        <p className="px-2 pb-2 text-[11px] font-semibold uppercase tracking-wide text-faint">Recent</p>
        <div className="-mx-1 flex-1 space-y-0.5 overflow-y-auto px-1">
          {conversations.length === 0 && <p className="px-2 text-xs text-muted">No conversations yet.</p>}
          {conversations.map((item) => (
            <div
              key={item.id}
              onClick={() => navigate(`/assistant/${item.id}`)}
              className={`group flex cursor-pointer items-center gap-2.5 rounded-xl px-2.5 py-2 text-sm transition-colors ${
                item.id === conversationId
                  ? "bg-brand-500/10 text-brand-300 ring-1 ring-inset ring-brand-500/20"
                  : "text-fg-soft hover:bg-surface-2"
              }`}
            >
              {item.vehicleId ? (
                <Car size={15} className="shrink-0 opacity-70" />
              ) : (
                <MessageSquare size={15} className="shrink-0 opacity-70" />
              )}
              <div className="min-w-0 flex-1">
                <p className="truncate">{item.title}</p>
                <p className="truncate text-xs text-muted">{vehicleName(item.vehicleId)}</p>
              </div>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  handleDelete(item.id);
                }}
                className="icon-btn opacity-0 transition-opacity hover:text-rose-400 group-hover:opacity-100"
                aria-label="Delete conversation"
              >
                <Trash2 size={14} />
              </button>
            </div>
          ))}
          {hasMoreConversations && (
            <button
              onClick={loadMoreConversations}
              disabled={loadingMoreConversations}
              className="btn btn-ghost btn-sm mt-1 w-full"
            >
              {loadingMoreConversations ? "Loading..." : "Load older chats"}
            </button>
          )}
        </div>
      </aside>

      <section className="card flex min-h-[32rem] flex-col overflow-hidden p-0">
        <header className="flex items-center gap-3 border-b border-line px-5 py-3.5">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-linear-to-br from-brand-500 to-cyan-400 text-slate-950">
            <Sparkles size={18} />
          </span>
          <div className="min-w-0">
            <h1 className="font-semibold text-fg">AI Mechanic</h1>
            <p className="truncate text-xs text-muted">
              {conversation ? vehicleName(conversation.vehicleId) : "Powered by Gemini"}
            </p>
          </div>
          {!conversation && (
            <select
              value={selectedVehicleId}
              onChange={(e) => setSelectedVehicleId(e.target.value)}
              className="input ml-auto w-auto py-1.5"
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

        <div className="flex-1 space-y-5 overflow-y-auto px-4 py-6 sm:px-6">
          {loadingConversation ? (
            <Spinner />
          ) : messages.length === 0 && !pendingMessage ? (
            <div className="flex h-full flex-col items-center justify-center gap-5 py-8 text-center">
              <span className="flex h-14 w-14 items-center justify-center rounded-2xl bg-linear-to-br from-brand-500 to-cyan-400 text-slate-950 shadow-xl shadow-cyan-500/20">
                <Bot size={28} />
              </span>
              <div>
                <p className="text-lg font-semibold text-fg">How can I help with your car?</p>
                <p className="mx-auto mt-1 max-w-md text-sm text-muted">
                  {selectedVehicleId
                    ? "I can see this vehicle's maintenance status, service history and this year's expenses."
                    : "Ask any car question, or pick a vehicle above for answers based on your own data."}
                </p>
              </div>
              <div className="grid w-full max-w-xl grid-cols-1 gap-2 sm:grid-cols-3">
                {suggestions.map((suggestion) => (
                  <button
                    key={suggestion}
                    onClick={() => handleSend(suggestion)}
                    className="rounded-xl border border-line bg-surface-2 px-3 py-3 text-left text-sm text-fg-soft transition-colors hover:border-brand-500/40 hover:text-fg"
                  >
                    {suggestion}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {messages.map((message) => (
                <MessageBubble key={message.id} role={message.role} content={message.content} userInitial={userInitial} />
              ))}
              {pendingMessage && (
                <>
                  <MessageBubble role="user" content={pendingMessage} userInitial={userInitial} />
                  <TypingIndicator />
                </>
              )}
            </>
          )}
          <div ref={bottomRef} />
        </div>

        <footer className="border-t border-line bg-surface p-3 sm:p-4">
          {error && <p className="alert-error mb-3">{error}</p>}
          <div className="flex items-end gap-2 rounded-2xl border border-line-strong bg-surface-2 p-2 transition-colors focus-within:border-brand-400">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              maxLength={MAX_LENGTH}
              rows={1}
              placeholder="Ask about maintenance, warning lights, costs..."
              className="max-h-40 min-h-[2.5rem] flex-1 resize-none bg-transparent px-2 py-2 text-sm text-fg placeholder:text-faint focus:outline-none [field-sizing:content]"
            />
            <button
              onClick={() => handleSend(input)}
              disabled={!input.trim() || !!pendingMessage}
              className="btn btn-primary h-10 w-10 shrink-0 rounded-xl p-0"
              aria-label="Send"
            >
              <SendHorizontal size={18} />
            </button>
          </div>
          <div className="mt-1.5 flex justify-between gap-3 px-1 text-[11px] text-faint">
            <span>Enter to send · Shift+Enter for a new line</span>
            {input.length > MAX_LENGTH - 200 && (
              <span>
                {input.length}/{MAX_LENGTH}
              </span>
            )}
          </div>
          {/* Under the input, where people look while they type. */}
          <p className="mt-1 px-1 text-[11px] text-faint">
            Your question and your car's details are sent to Google Gemini to answer it, so don't include personal
            information. Chats are deleted after 6 months.{" "}
            <Link to="/settings" className="link">
              Manage
            </Link>
          </p>
        </footer>
      </section>
    </div>
  );
};

const MessageBubble = ({
  role,
  content,
  userInitial,
}: {
  role: ChatMessage["role"];
  content: string;
  userInitial: string;
}) =>
  role === "user" ? (
    <div className="flex justify-end gap-3">
      <div className="max-w-[80%] whitespace-pre-wrap rounded-2xl rounded-tr-sm bg-linear-to-br from-brand-600 to-brand-500 px-4 py-2.5 text-sm text-white shadow-lg shadow-brand-600/10">
        {content}
      </div>
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-surface-3 text-xs font-semibold text-fg-soft">
        {userInitial}
      </span>
    </div>
  ) : (
    <div className="flex gap-3">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-linear-to-br from-brand-500 to-cyan-400 text-slate-950">
        <Bot size={16} />
      </span>
      <div className="max-w-[80%] rounded-2xl rounded-tl-sm border border-line bg-surface-2 px-4 py-2.5 text-sm text-fg-soft">
        <Markdown>{content}</Markdown>
      </div>
    </div>
  );

const TypingIndicator = () => (
  <div className="flex gap-3">
    <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-linear-to-br from-brand-500 to-cyan-400 text-slate-950">
      <Bot size={16} />
    </span>
    <div className="flex items-center gap-1 rounded-2xl rounded-tl-sm border border-line bg-surface-2 px-4 py-3">
      {[0, 150, 300].map((delay) => (
        <span
          key={delay}
          className="h-1.5 w-1.5 animate-bounce rounded-full bg-brand-400"
          style={{ animationDelay: `${delay}ms` }}
        />
      ))}
    </div>
  </div>
);

export default AssistantPage;
