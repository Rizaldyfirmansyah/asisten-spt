import { Navigate, Route, Routes } from "react-router-dom";
import { DisclaimerBanner } from "./components/DisclaimerBanner";
import { Header } from "./components/Header";
import { copy } from "./copy";
import { AdminPage } from "./pages/AdminPage";
import { ChatPage } from "./pages/ChatPage";
import { GuideListPage } from "./pages/GuideListPage";
import { GuideStepperPage } from "./pages/GuideStepperPage";
import { useChat } from "./useChat";

export default function App() {
  const chat = useChat(); // lives here so the conversation survives switching tabs
  return (
    <div className="min-h-dvh">
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-20 focus:bg-surface focus:p-2">{copy.ui.skip}</a>
      <Header />
      <DisclaimerBanner />
      <main id="main" className="mx-auto max-w-3xl px-4 py-6">
        <Routes>
          <Route path="/" element={<ChatPage chat={chat} />} />
          <Route path="/panduan" element={<GuideListPage />} />
          <Route path="/panduan/:id" element={<GuideStepperPage />} />
          <Route path="/admin" element={<AdminPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
