import { useEffect, useRef, useState } from "react";
import { askQuestion } from "./api.js";
import Answer from "./Answer.jsx";
import Upload from "./Upload.jsx";

const EXAMPLES = [
  "Which VPN client is approved?",
  "What should I do if MFA fails?",
  "When does a VPN session disconnect?",
];

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const end = useRef(null);

  useEffect(() => {
    end.current?.scrollIntoView({ block: "end" });
  }, [messages, loading]);

  async function send(text) {
    const question = text.trim();
    if (question.length < 2 || loading) return;
    setMessages((m) => [...m, { role: "user", text: question }]);
    setInput("");
    setLoading(true);
    try {
      const data = await askQuestion(question);
      setMessages((m) => [...m, { role: "bot", data }]);
    } catch (err) {
      setMessages((m) => [...m, { role: "error", text: err.message }]);
    } finally {
      setLoading(false);
    }
  }

  function submit(e) {
    e.preventDefault();
    send(input);
  }

  return (
    <div className="layout">
      <aside>
        <h1>RAGent</h1>
        <p>IT support answers from company policy, with web search as a fallback.</p>
        <Upload />
      </aside>

      <main>
        <div className="thread" aria-live="polite">
          {messages.length === 0 && (
            <div className="empty">
              <p>Ask an IT question, or start with one of these.</p>
              {EXAMPLES.map((q) => (
                <button key={q} onClick={() => send(q)}>{q}</button>
              ))}
            </div>
          )}
          {messages.map((m, i) =>
            m.role === "bot" ? (
              <Answer key={i} data={m.data} />
            ) : (
              <p key={i} className={m.role}>{m.text}</p>
            )
          )}
          {loading && <p className="pending">Checking the knowledge base…</p>}
          <div ref={end} />
        </div>

        <form className="composer" onSubmit={submit}>
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Describe your IT problem"
            aria-label="Your question"
            maxLength={3000}
          />
          <button disabled={loading || input.trim().length < 2}>Ask</button>
        </form>
      </main>
    </div>
  );
}
