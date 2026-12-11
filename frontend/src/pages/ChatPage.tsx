import { ChatInput } from "../components/ChatInput";
import { ChatView } from "../components/ChatView";
import { ErrorToast } from "../components/ErrorToast";
import { ExampleQuestions } from "../components/ExampleQuestions";
import { copy } from "../copy";
import type { Chat } from "../useChat";

export function ChatPage({ chat }: { chat: Chat }) {
  return (
    <div className="flex min-h-[calc(100dvh-9rem)] flex-col">
      <h1 className="mb-4 text-2xl font-bold">{copy.ui.tabChat}</h1>
      <div className="flex-1 pb-4">
        {chat.messages.length === 0 && !chat.loading
          ? <ExampleQuestions onPick={(q) => chat.send(q)} disabled={chat.loading} />
          : <ChatView messages={chat.messages} loading={chat.loading} onRate={chat.rate} />}
      </div>
      <div className="sticky bottom-0 -mx-4 border-t border-line bg-paper px-4 py-3">
        <ChatInput onSend={(q) => chat.send(q)} loading={chat.loading} />
      </div>
      <ErrorToast message={chat.error} onClose={chat.clearError} />
    </div>
  );
}
