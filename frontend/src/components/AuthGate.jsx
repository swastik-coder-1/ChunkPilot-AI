import { useState, useEffect, cloneElement } from "react";

import {
    loginUser,
    registerUser,
    getProfile,
    setAccessToken
} from "../services/api";

import "./AuthGate.css";


export default function AuthGate({ children }) {

    const [user, setUser] = useState(null);
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [registerMode, setRegisterMode] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    useEffect(() => {

        const expireSession = () => {
            setUser(null);
            setError("Session expired. Please log in again.");
        };

        window.addEventListener(
            "chunkpilot:unauthorized",
            expireSession
        );

        return () => {
            window.removeEventListener(
                "chunkpilot:unauthorized",
                expireSession
            );
        };

    }, []);

    const handleSubmit = async (event) => {

        event.preventDefault();

        setError("");
        setLoading(true);

        try {

            if (registerMode) {
                await registerUser(email, password);
            }

            const result = await loginUser(
                email,
                password
            );

            setAccessToken(result.access_token);

            const profile = await getProfile();

            setUser(profile);
            setPassword("");

        } catch (err) {

            setAccessToken(null);

            const detail = err.response?.data?.detail;

            setError(
                typeof detail === "string"
                    ? detail
                    : "Authentication failed. Please check your details."
            );

        } finally {
            setLoading(false);
        }
    };

    const logout = () => {

        setAccessToken(null);
        setUser(null);
        setPassword("");
        setError("");

    };

    if (user) {

    return (
        <>
            <div className="session-bar">
                <span>{user.email}</span>

                <button onClick={logout}>
                    Logout
                </button>
            </div>

            {cloneElement(children, { user })}
        </>
    );
}

    return (

        <div className="auth-page">

            <form
                className="auth-card"
                onSubmit={handleSubmit}
            >

                <h1>ChunkPilot AI</h1>

                <p>Enterprise Knowledge Assistant</p>

                <h2>
                    {registerMode
                        ? "Create account"
                        : "Welcome back"}
                </h2>

                <label>Email</label>

                <input
                    type="email"
                    value={email}
                    onChange={(e) =>
                        setEmail(e.target.value)
                    }
                    required
                    autoComplete="email"
                />

                <label>Password</label>

                <input
                    type="password"
                    value={password}
                    onChange={(e) =>
                        setPassword(e.target.value)
                    }
                    minLength={registerMode ? 12 : 1}
                    maxLength={128}
                    autoComplete={
                        registerMode
                            ? "new-password"
                            : "current-password"
                    }
                    required
                />

                {error && (
                    <p className="auth-error">
                        {error}
                    </p>
                )}

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading
                        ? "Please wait..."
                        : registerMode
                            ? "Register"
                            : "Sign in"}
                </button>

                <button
                    type="button"
                    className="auth-switch"
                    onClick={() => {
                        setRegisterMode(!registerMode);
                        setError("");
                        setPassword("");
                    }}
                >
                    {registerMode
                        ? "Already registered? Sign in"
                        : "New user? Create an account"}
                </button>

            </form>

        </div>
    );
}