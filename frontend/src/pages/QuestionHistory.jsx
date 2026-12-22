import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";
import { useEffect, useState } from "react";
import { getQuestionHistory } from "../services/api";
import "../styles/history.css";
function QuestionHistory() {
    const [questions, setQuestions] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [searchTerm, setSearchTerm] = useState("");
    const filteredQuestions = questions.filter(item =>
    item.question.toLowerCase().includes(searchTerm.toLowerCase())
);
    useEffect(() => {
        getQuestionHistory()
            .then(data => setQuestions(data))
            .catch(error => {
                console.error("Could not load question history:", error);
                setError("Could not load question history.");
            })
            .finally(() => setLoading(false));
    }, []);

    return (
        <div className="page-container">
            <h1>Question History</h1>
            <p>View your previously asked questions and AI responses.</p>
            <div className="history-search">
                <input
                    type="text"
                    placeholder="Search previous questions..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                 />
        </div>
            {loading && <p>Loading question history...</p>}

            {error && <p>{error}</p>}

            {!loading && !error && filteredQuestions.length === 0 && (
                <p>
                    {searchTerm
                        ? "No matching questions found."
                        : "No questions have been asked yet."}
                </p>
            )}

            {!loading && !error && filteredQuestions.map(item => (
                <div className="history-card" key={item.id}>
                    <h3>{item.question}</h3>

                    <div className="history-answer">
    <ReactMarkdown
        remarkPlugins={[remarkGfm, remarkMath]}
        rehypePlugins={[rehypeKatex]}
    >
        {item.answer}
    </ReactMarkdown>
</div>

                    <small>
                        Sources: {item.sources_count}
                        {" • "}
                        {new Date(item.created_at).toLocaleString("en-IN")}
                    </small>
                </div>
            ))}
        </div>
    );
}

export default QuestionHistory;