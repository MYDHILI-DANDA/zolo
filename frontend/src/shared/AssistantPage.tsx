import React from "react";
import { AssistantPanel } from "../chatbot/AssistantWidget";

export const AssistantPage: React.FC = () => (
  <div className="max-w-4xl space-y-4">
    <div>
      <h1 className="text-2xl font-bold">MOVEWISE AI Assistant</h1>
      <p className="text-sm text-[#5C616B]">
        Context-isolated assistant grounded in your module records. Uses configured LLM or
        transparent rule-based fallback.
      </p>
    </div>
    <AssistantPanel embedded />
  </div>
);
