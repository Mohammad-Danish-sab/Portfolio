import axios from "axios";

const rawApiBaseUrl =
  import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const API_BASE_URL = rawApiBaseUrl.replace(/\/$/, "");

// Project images are stored as relative paths by the API, but accepting an
// absolute URL as well makes existing externally-hosted images work too.
export const getAssetUrl = (path) => {
  if (!path) return "";
  return /^https?:\/\//i.test(path) ? path : `${API_BASE_URL}${path}`;
};

const API = axios.create({
  baseURL: `${API_BASE_URL}/api/v1`,
});

const PROJECTS_CACHE_TTL_MS = 30_000;
const projectsCache = new Map();

export const invalidateProjectsCache = () => projectsCache.clear();

export const fetchProjects = (
  category = "",
  { signal, forceRefresh = false } = {},
) => {
  const cached = projectsCache.get(category);
  if (!forceRefresh && cached && cached.expiresAt > Date.now()) {
    return Promise.resolve({ data: cached.data });
  }

  return API.get("/projects", {
    params: category ? { category } : undefined,
    signal,
    timeout: 20_000,
  }).then((response) => {
    projectsCache.set(category, {
      data: response.data,
      expiresAt: Date.now() + PROJECTS_CACHE_TTL_MS,
    });
    return response;
  });
};

// Fetch a single project by ID
export const fetchProjectById = (id) => API.get(`/projects/${id}`);

// Send contact form message
export const sendContactMessage = (contactData) =>
  API.post("/contact/", contactData);

// ---------------- ADMIN PROTECTED APIS ---------------- //

export const createProject = async (
  projectData,
  adminKey,
  onUploadProgress,
) => {
  const response = await API.post("/projects/", projectData, {
    headers: {
      "x-admin-key": adminKey,
      "Content-Type": "multipart/form-data",
    },
    onUploadProgress,
  });
  invalidateProjectsCache();
  return response;
};

export const updateProject = async (id, projectData, adminKey) => {
  const response = await API.put(`/projects/${id}`, projectData, {
    headers: {
      "x-admin-key": adminKey,
      "Content-Type": "multipart/form-data",
    },
  });
  invalidateProjectsCache();
  return response;
};

export const deleteProject = async (id, adminKey) => {
  const response = await API.delete(`/projects/${id}`, {
    headers: { "x-admin-key": adminKey },
  });
  invalidateProjectsCache();
  return response;
};

export const uploadProjectImage = async (
  id,
  file,
  adminKey,
  altText = "",
  onUploadProgress,
) => {
  const formData = new FormData();
  formData.append("image", file);
  if (altText) formData.append("image_alt_text", altText);
  const response = await API.post(`/projects/${id}/image`, formData, {
    headers: { "x-admin-key": adminKey },
    onUploadProgress,
  });
  invalidateProjectsCache();
  return response;
};

export const updateProjectImage = async (
  id,
  file,
  adminKey,
  altText = "",
  onUploadProgress,
) => {
  const formData = new FormData();
  formData.append("image", file);
  if (altText) formData.append("image_alt_text", altText);
  const response = await API.put(`/projects/${id}/image`, formData, {
    headers: { "x-admin-key": adminKey },
    onUploadProgress,
  });
  invalidateProjectsCache();
  return response;
};

export const deleteProjectImage = async (id, adminKey) => {
  const response = await API.delete(`/projects/${id}/image`, {
    headers: { "x-admin-key": adminKey },
  });
  invalidateProjectsCache();
  return response;
};

export const getProjectImage = (id) => API.get(`/projects/${id}/image`);

export const fetchSkills = () => API.get("/skills/");

export const createSkill = (skillData, adminKey) =>
  API.post("/skills/", skillData, {
    headers: {
      "x-admin-key": adminKey,
    },
  });

export const deleteSkill = (id, adminKey) => {
  if (!id) {
    console.error("deleteSkill error: No valid skill ID provided.");
    return Promise.reject(new Error("Missing skill ID"));
  }
  return API.delete(`/skills/${id}`, {
    headers: {
      "x-admin-key": adminKey,
    },
  });
};
