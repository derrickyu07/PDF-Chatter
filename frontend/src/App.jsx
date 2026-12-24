import { useState, useRef } from "react";

const API_BASE = "http://localhost:8000";

export default function App() {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState("");
    const [loading, setLoading] = useState(false);
    const [uploading, setUploading] = useState(false);
    const [uploadStatus, setUploadStatus] = useState(null);
    const fileRef = useRef();

    // ── Upload a PDF ──────────────────────────────────────────────────────────
    async function handleUpload(e) {
        const file = e.target.files[0];
        if (!file) return;

        setUploading(true);
        setUploadStatus(null);

        const formData = new FormData();
        formData.append("file", file);

        try {
            const res = await fetch(`${API_BASE}/ingest`, {
                method: "POST",
                body: formData,
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Upload failed");
            setUploadStatus({ type: "success", message: data.message });
        } catch (err) {
            setUploadStatus({ type: "error", message: err.message });
        } finally {
            setUploading(false);
        }
    }

    // ── Send a question ───────────────────────────────────────────────────────
    async function handleSubmit() {
        const question = input.trim();
        if (!question || loading) return;

        setMessages((prev) => [...prev, { role: "user", content: question }]);
        setInput("");
        setLoading(true);

        try {
            const res = await fetch(`${API_BASE}/query`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question }),
            });
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || "Query failed");

            setMessages((prev) => [
                ...prev,
                {
                    role: "assistant",
                    content: data.answer,
                    sources: data.sources,
                },
            ]);
        } catch (err) {
            setMessages((prev) => [
                ...prev,
                { role: "assistant", content: `Error: ${err.message}`, sources: [] },
            ]);
        } finally {
            setLoading(false);
        }
    }

    function handleKeyDown(e) {
        if (e.key === "Enter" && !e.shiftKey) {
            e.preventDefault();
            handleSubmit();
        }
    }

    // ── Render ────────────────────────────────────────────────────────────────
    return (
        <div style={styles.container}>
            <div style={styles.header}>
                <h1 style={styles.title}>RAG Doc Q&A</h1>
                <p style={styles.subtitle}>Upload a PDF, then ask questions about it.</p>
            </div>

            {/* Upload section */}
            <div style={styles.uploadRow}>
                <button style={styles.uploadBtn} onClick={() => fileRef.current.click()} disabled={uploading}>
                    {uploading ? "Uploading..." : "Upload PDF"}
                </button>
                <input ref={fileRef} type="file" accept=".pdf" style={{ display: "none" }} onChange={handleUpload} />
                {uploadStatus && (
                    <span style={{ ...styles.uploadStatus, color: uploadStatus.type === "success" ? "#22c55e" : "#ef4444" }}>
                        {uploadStatus.message}
                    </span>
                )}
            </div>

            {/* Chat window */}
            <div style={styles.chatWindow}>
                {messages.length === 0 && (
                    <p style={styles.placeholder}>Upload a PDF and ask your first question.</p>
                )}
                {messages.map((msg, i) => (
                    <div key={i} style={{ ...styles.bubble, ...(msg.role === "user" ? styles.userBubble : styles.aiBubble) }}>
                        <p style={styles.bubbleText}>{msg.content}</p>
                        {msg.sources && msg.sources.length > 0 && (
                            <p style={styles.sources}>Sources: {msg.sources.join(", ")}</p>
                        )}
                    </div>
                ))}
                {loading && (
                    <div style={{ ...styles.bubble, ...styles.aiBubble }}>
                        <p style={styles.bubbleText}>Thinking...</p>
                    </div>
                )}
            </div>

            {/* Input bar */}
            <div style={styles.inputRow}>
                <textarea
                    style={styles.textarea}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Ask a question about your document..."
                    rows={2}
                />
                <button style={styles.sendBtn} onClick={handleSubmit} disabled={loading || !input.trim()}>
                    Send
                </button>
            </div>
        </div>
    );
}

const styles = {
    container: { maxWidth: 760, margin: "0 auto", padding: "24px 16px", fontFamily: "sans-serif" },
    header: { marginBottom: 20 },
    title: { fontSize: 24, fontWeight: 700, margin: 0, color: "#16213e" },
    subtitle: { fontSize: 14, color: "#666", marginTop: 4 },
    uploadRow: { display: "flex", alignItems: "center", gap: 12, marginBottom: 16 },
    uploadBtn: {
        padding: "8px 18px", backgroundColor: "#16213e", color: "#fff",
        border: "none", borderRadius: 6, cursor: "pointer", fontSize: 14,
    },
    uploadStatus: { fontSize: 13 },
    chatWindow: {
        border: "1px solid #e5e7eb", borderRadius: 8, padding: 16,
        minHeight: 360, maxHeight: 480, overflowY: "auto",
        backgroundColor: "#fafafa", marginBottom: 12,
        display: "flex", flexDirection: "column", gap: 10,
    },
    placeholder: { color: "#aaa", fontSize: 14, textAlign: "center", marginTop: 120 },
    bubble: { padding: "10px 14px", borderRadius: 8, maxWidth: "85%" },
    userBubble: { backgroundColor: "#16213e", color: "#fff", alignSelf: "flex-end" },
    aiBubble: { backgroundColor: "#e8eaf0", color: "#222", alignSelf: "flex-start" },
    bubbleText: { margin: 0, fontSize: 14, lineHeight: 1.5 },
    sources: { margin: "6px 0 0", fontSize: 11, color: "#888" },
    inputRow: { display: "flex", gap: 8 },
    textarea: {
        flex: 1, padding: "10px 12px", borderRadius: 6, border: "1px solid #d1d5db",
        fontSize: 14, resize: "none", fontFamily: "sans-serif",
    },
    sendBtn: {
        padding: "0 20px", backgroundColor: "#0f3460", color: "#fff",
        border: "none", borderRadius: 6, cursor: "pointer", fontSize: 14,
    },
};