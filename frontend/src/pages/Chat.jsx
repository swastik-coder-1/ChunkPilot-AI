import PdfPreview from "../components/PdfPreview";
import { useState } from "react";
import { Send } from "lucide-react";
import API from "../services/api";
import "../styles/chat.css";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
function Chat() {
    const [question, setQuestion] = useState("");
    const [selectedSource, setSelectedSource] = useState(null);
    const [loading, setLoading] = useState(false);

    const [messages, setMessages] = useState([
        {
            role: "ai",
            text: "Hello! I'm your Enterprise AI Assistant. Ask me anything about your uploaded documents."
        }
    ]);

    async function handleSend() {
        const currentQuestion = question.trim();

        if (!currentQuestion || loading) return;

        setMessages(previous => [
            ...previous,
            {
                role: "user",
                text: currentQuestion
            }
        ]);

        setQuestion("");
        setLoading(true);

        try {
            const response = await API.post(
                "/ask",
                {
                    question: currentQuestion
                }
            );


            setMessages(previous => [
                ...previous,
                {
                    role: "ai",
                    text: response.data.answer,
                    sources: response.data.sources || []
                }
            ]);


        } catch (error) {
            console.error("Chat API error:", error);

            setMessages(previous => [
                ...previous,
                {
                    role: "ai",
                    text: "Sorry, something went wrong. Please check whether the backend is running and try again."
                }
            ]);

        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="chat-page">
            {selectedSource && (
                <PdfPreview
                    source={selectedSource}
                    onClose={() => setSelectedSource(null)}
                />
            )}
            <div className="page-header">
                <div>
                    <h1>AI Assistant</h1>
                    <p>Ask questions about your company documents.</p>
                </div>
            </div>

            <div className="chat-container">

                <div className="chat-messages">

                    {messages.map((message, index) => (
                        <div
                            key={index}
                            className={`message ${message.role}`}
                        >
                            <span>
                                {message.role === "ai" ? "AI" : "You"}
                            </span>

                            <div className="chat-answer">
                                <ReactMarkdown
                                    remarkPlugins={[remarkGfm, remarkMath]}
                                    rehypePlugins={[rehypeKatex]}
                                >
                                    {message.text}
                                </ReactMarkdown>
                            </div>

                            {message.sources && message.sources.length > 0 && (
                                <div className="message-sources">
                                    <strong>Retrieved Sources:</strong>

                                    {message.sources.map((source, sourceIndex) => (
                                        <button
                                            key={sourceIndex}
                                            type="button"
                                            className="source-item source-link"
                                            disabled={!source.document_id}
                                            onClick={() => setSelectedSource(source)}
                                        >
                                            <span>📄 {source.filename}</span>

                                            <small>
                                                {source.page_number != null
                                                    ? `Page ${source.page_number} · Chunk ${source.chunk_index}`
                                                    : `Chunk ${source.chunk_index} · Page unavailable`}
                                                {" · View PDF"}
                                            </small>
                                        </button>
                                    ))}
                                </div>
                            )}
                        </div>
                    ))}

                    {loading && (
                        <div className="message ai">
                            <span>AI</span>
                            <p>Thinking...</p>
                        </div>
                    )}

                </div>

                <form
                    className="chat-input-area"
                    onSubmit={(event) => {
                        event.preventDefault();
                        handleSend();
                    }}
                >

                    <input
                        type="text"
                        placeholder="Ask something about your documents..."
                        value={question}
                        onChange={(event) =>
                            setQuestion(event.target.value)
                        }
                        disabled={loading}
                    />

                    <button
                        type="submit"
                        className="primary-btn"
                        disabled={loading || !question.trim()}
                    >
                        <Send size={18} />
                    </button>

                </form>

            </div>

        </div>
    );
}

export default Chat;
