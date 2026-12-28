import { useState } from "react";
import { uploadDocument } from "./api.js";

export default function Upload() {
  const [file, setFile] = useState(null);
  const [key, setKey] = useState("");
  const [status, setStatus] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(e) {
    e.preventDefault();
    setBusy(true);
    setStatus("Indexing. The first upload can take a minute.");
    try {
      const data = await uploadDocument(file, key);
      setStatus(`Indexed ${data.file} (${data.chunks} chunks).`);
    } catch (err) {
      setStatus(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="upload" onSubmit={submit}>
      <h2>Add to knowledge base</h2>
      <label>
        Document (PDF, DOCX, TXT, MD)
        <input type="file" accept=".pdf,.docx,.txt,.md" onChange={(e) => setFile(e.target.files[0] ?? null)} />
      </label>
      <label>
        Admin key
        <input type="password" value={key} onChange={(e) => setKey(e.target.value)} />
      </label>
      <button disabled={!file || !key || busy}>{busy ? "Indexing…" : "Index document"}</button>
      <p role="status">{status}</p>
    </form>
  );
}
