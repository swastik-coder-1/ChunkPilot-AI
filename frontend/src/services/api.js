
import axios from "axios";

const API = axios.create({
    baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000",
});

export const getDocuments = async () => {
    const response = await API.get("/documents");
    return response.data;
};

export const uploadDocument = async (file) => {
    const formData = new FormData();

    formData.append("file", file);

    const response = await API.post(
        "/documents/upload",
        formData
    );

    return response.data;
};


export const deleteDocument = async (documentId) => {
  const response = await API.delete(`/documents/${documentId}`);
  return response.data;
};

export const getQuestionCount = async () => {
    const response = await API.get("/questions/count");
    return response.data;
};

export const getQuestionHistory = async () => {
    const response = await API.get("/questions");
    return response.data;
};

let accessToken = null;

export const setAccessToken = (token) => {
    accessToken = token;
};

API.interceptors.request.use((config) => {
    if (accessToken) {
        config.headers.Authorization =
            `Bearer ${accessToken}`;
    }

    return config;
});

API.interceptors.response.use(
    (response) => response,

    (error) => {
        if (
            error.response?.status === 401 &&
            accessToken
        ) {
            accessToken = null;

            window.dispatchEvent(
                new Event("chunkpilot:unauthorized")
            );
        }

        return Promise.reject(error);
    }
);

export const registerUser = async (email, password) => {
    const response = await API.post("/auth/register", {
        email,
        password
    });

    return response.data;
};

export const loginUser = async (email, password) => {
    const form = new URLSearchParams();

    form.append("grant_type", "password");
    form.append("username", email);
    form.append("password", password);

    const response = await API.post(
        "/auth/login",
        form,
        {
            headers: {
                "Content-Type":
                    "application/x-www-form-urlencoded"
            }
        }
    );

    return response.data;
};

export const getProfile = async () => {
    const response = await API.get("/auth/me");

    return response.data;
};

export default API;