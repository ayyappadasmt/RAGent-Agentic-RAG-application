import Markdown from "react-markdown";

const SOURCES = {
  private_kb: "Company knowledge base",
  web_search: "Web search",
  direct: "Direct reply",
  insufficient_evidence: "Not enough evidence",
};

// Handles both / and \ so Windows paths show as file names
const fileName = (path) => path.split(/[\\/]/).pop();

export default function Answer({ data }) {
  return (
    <article className={`answer ${data.source_used}`}>
      <p className="source">{SOURCES[data.source_used] ?? data.source_used}</p>
      <Markdown>{data.answer}</Markdown>

      {data.citations.length > 0 && (
        <ul className="citations">
          {data.citations.map((c, i) => (
            <li key={i}>
              {c.url ? (
                <a href={c.url} target="_blank" rel="noreferrer">{c.title}</a>
              ) : (
                fileName(c.title)
              )}
            </li>
          ))}
        </ul>
      )}

      <details>
        <summary>How this was answered</summary>
        <ol>
          {data.trace.map((step, i) => (
            <li key={i}>{step}</li>
          ))}
        </ol>
      </details>
    </article>
  );
}
