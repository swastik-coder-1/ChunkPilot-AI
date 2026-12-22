
import axios from "axios";

const API = axios.create({
    baseURL: "http://127.0.0.1:8000"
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