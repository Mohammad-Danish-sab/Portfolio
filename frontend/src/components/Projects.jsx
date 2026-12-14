import { useState, useEffect, useCallback, useRef } from "react";
import { motion } from "framer-motion";
import {
  ArrowDown,
  ArrowUp,
  ExternalLink,
  Plus,
  Pencil,
  Trash2,
} from "lucide-react";
import { FaGithub } from "react-icons/fa6";
import { Link } from "react-router-dom";
import {
  deleteProject,
  fetchProjects,
  getOptimizedImageUrl,
  getResponsiveImageUrlSet,
} from "../services/api";
import { AddProjectModal } from "./AddProjectModal";
import { EditProjectModal } from "./EditProjectModal";

const categories = ["All", "Full Stack", "AI / ML", "Automation"];
const retryDelays = [1000, 2000, 4000];

export const Projects = () => {
  const [activeCategory, setActiveCategory] = useState("All");
  const [projects, setProjects] = useState([]);
  const [loadedCategory, setLoadedCategory] = useState("");
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [retrying, setRetrying] = useState(false);
  const [error, setError] = useState("");
  const [showAllProjects, setShowAllProjects] = useState(false);
  const [isAddModalOpen, setIsAddModalOpen] = useState(false);
  const [editingProject, setEditingProject] = useState(null);
  const requestRef = useRef(null);
  const abortTimerRef = useRef(null);
  const displayedProjects =
    loadedCategory === activeCategory ? projects : [];
  const visibleProjects = showAllProjects
    ? displayedProjects
    : displayedProjects.slice(0, 3);

  const loadProjects = useCallback(
    (category = activeCategory, { forceRefresh = false } = {}) => {
      const currentRequest = requestRef.current;
      if (currentRequest && !currentRequest.controller.signal.aborted) {
        if (currentRequest.category === category && !forceRefresh) {
          return currentRequest.promise;
        }
        if (currentRequest.retryTimer !== null) {
          clearTimeout(currentRequest.retryTimer);
          currentRequest.retryTimer = null;
          currentRequest.retryCancel?.();
        }
        currentRequest.controller.abort();
      }

      const controller = new AbortController();
      const request = {
        category,
        controller,
        promise: null,
        retryTimer: null,
        retryCancel: null,
      };
      requestRef.current = request;
      setError("");
      setLoading(!forceRefresh);
      setRefreshing(forceRefresh);
      setRetrying(false);

      const fetchAttempt = (attempt = 0) =>
        fetchProjects(category === "All" ? "" : category, {
          signal: controller.signal,
          forceRefresh: forceRefresh || attempt > 0,
        })
          .then((response) => {
            if (requestRef.current !== request) return;
            const data = Array.isArray(response.data)
              ? response.data
              : response.data?.data || [];
            setProjects(data);
            setLoadedCategory(category);
          })
          .catch((err) => {
            if (
              controller.signal.aborted ||
              err.code === "ERR_CANCELED" ||
              requestRef.current !== request
            ) {
              return;
            }

            const status = err.response?.status;
            const canRetry =
              status === undefined || status === 429 || status >= 500;
            if (canRetry && attempt < retryDelays.length) {
              setRetrying(true);
              return new Promise((resolve) => {
                request.retryCancel = resolve;
                request.retryTimer = setTimeout(() => {
                  request.retryTimer = null;
                  request.retryCancel = null;
                  if (
                    requestRef.current !== request ||
                    controller.signal.aborted
                  ) {
                    resolve();
                    return;
                  }
                  resolve(fetchAttempt(attempt + 1));
                }, retryDelays[attempt]);
              });
            }

            console.error("Failed to load projects:", err);
            setError(
              err.response?.data?.detail ||
                (err.code === "ECONNABORTED"
                  ? "Loading projects timed out. Please try again."
                  : "Projects could not be loaded. Check your connection and try again."),
            );
          });

      request.promise = fetchAttempt()
        .finally(() => {
          if (requestRef.current !== request) return;
          requestRef.current = null;
          setLoading(false);
          setRefreshing(false);
          setRetrying(false);
        });

      return request.promise;
    },
    [activeCategory],
  );

  useEffect(() => {
    if (abortTimerRef.current !== null) {
      clearTimeout(abortTimerRef.current);
      abortTimerRef.current = null;
    }
    loadProjects();
    return () => {
      const currentRequest = requestRef.current;
      if (currentRequest?.category === activeCategory) {
        abortTimerRef.current = setTimeout(() => {
          if (requestRef.current === currentRequest) {
            if (currentRequest.retryTimer !== null) {
              clearTimeout(currentRequest.retryTimer);
              currentRequest.retryTimer = null;
              currentRequest.retryCancel?.();
            }
            currentRequest.controller.abort();
            requestRef.current = null;
          }
          abortTimerRef.current = null;
        }, 0);
      }
    };
  }, [activeCategory, loadProjects]);

  const refreshProjects = () =>
    loadProjects(activeCategory, { forceRefresh: true });

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.ctrlKey && e.shiftKey && (e.key === "A" || e.key === "a")) {
        e.preventDefault();
        setIsAddModalOpen(true);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const handleDelete = async (e, projectId) => {
    e.stopPropagation();
    e.preventDefault();

    const adminKey = prompt("Enter Admin Passcode to Delete Project:");
    if (!adminKey) return;

    try {
      await deleteProject(projectId, adminKey);
      setProjects((prev) =>
        prev.filter((p) => (p.id || p._id) !== projectId),
      );
    } catch (err) {
      console.error("Delete error:", err);
      alert(`Delete failed: ${err.response?.data?.detail || "Please try again."}`);
    }
  };

  const handleEdit = (e, project) => {
    e.stopPropagation();
    e.preventDefault();
    setEditingProject(project);
  };

  return (
    <section id="projects" className="py-16 md:py-24 relative bg-[#faf9f7]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="flex flex-col md:flex-row items-center justify-between mb-10 gap-5">
          <div className="text-center md:text-left">
            <p className="text-sm font-semibold uppercase tracking-[0.2em] text-[#97A26A] mb-3">
              Selected work
            </p>
            <h3 className="text-3xl md:text-5xl font-bold tracking-tight text-[#B95712]">
              Featured Projects
            </h3>
            <p className="mt-3 max-w-xl text-sm md:text-base leading-relaxed text-gray-600">
              A selection of things I've built across web, AI, and automation.
            </p>
          </div>

          <button
            onClick={() => setIsAddModalOpen(true)}
            className="flex items-center gap-2 px-4 py-2.5 bg-[#B95712] text-white rounded-xl text-sm font-semibold hover:bg-[#a04a0e] transition-all shadow-sm"
          >
            <Plus size={16} /> Admin Upload
          </button>
        </div>

        <AddProjectModal
          isOpen={isAddModalOpen}
          onClose={() => setIsAddModalOpen(false)}
          onProjectAdded={refreshProjects}
        />

        {editingProject && (
          <EditProjectModal
            key={editingProject.id || editingProject._id}
            isOpen={!!editingProject}
            project={editingProject}
            onClose={() => setEditingProject(null)}
            onProjectUpdated={refreshProjects}
          />
        )}

        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-8">
          <div className="flex flex-wrap justify-center md:justify-start gap-2">
            {categories.map((cat) => (
              <button
                key={cat}
                onClick={() => {
                  setActiveCategory(cat);
                  setShowAllProjects(false);
                }}
                className={`px-4 py-2 rounded-full text-sm font-medium transition-all duration-200 ${
                  activeCategory === cat
                    ? "bg-[#302016] text-white shadow-sm"
                    : "bg-white text-gray-600 hover:text-[#B95712] border border-gray-200 hover:border-[#B95712]/40"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>
          {!loading && displayedProjects.length > 0 && (
            <p className="text-center sm:text-right text-xs font-medium text-gray-500">
              Showing {visibleProjects.length} of {displayedProjects.length}{" "}
              {displayedProjects.length === 1 ? "project" : "projects"}
            </p>
          )}
        </div>

        {loading || (refreshing && displayedProjects.length === 0) ? (
          <>
            {retrying && (
              <p className="mb-4 text-center text-sm text-gray-500" aria-live="polite">
                Trouble loading projects. Retrying automatically...
              </p>
            )}
            <div
              className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8"
              aria-label="Loading projects"
              aria-busy="true"
            >
              {Array.from({ length: 3 }, (_, index) => (
              <div
                key={index}
                className="overflow-hidden rounded-2xl border border-[#302016]/[0.06] bg-white shadow-sm animate-pulse"
              >
                <div className="h-48 md:h-52 bg-[#e9e5df]" />
                <div className="space-y-4 p-6">
                  <div className="h-5 w-24 rounded bg-gray-200" />
                  <div className="h-6 w-3/4 rounded bg-gray-200" />
                  <div className="h-4 w-full rounded bg-gray-100" />
                  <div className="h-4 w-5/6 rounded bg-gray-100" />
                </div>
              </div>
              ))}
            </div>
          </>
        ) : error && displayedProjects.length === 0 ? (
          <div className="py-12 text-center" role="alert">
            <p className="mb-4 text-red-600">{error}</p>
            <button
              type="button"
              onClick={refreshProjects}
              disabled={refreshing}
              className="rounded-full bg-[#B95712] px-5 py-2 text-sm font-semibold text-white hover:bg-[#a04a0e] disabled:opacity-60"
            >
              {refreshing ? "Retrying..." : "Retry"}
            </button>
          </div>
        ) : displayedProjects.length === 0 ? (
          <div className="py-12 text-center text-gray-600">
            No projects found in this category.
          </div>
        ) : (
          <>
            {(retrying || refreshing) && (
              <p className="mb-4 text-center text-sm text-gray-500" aria-live="polite">
                {retrying
                  ? "Trouble loading projects. Retrying automatically..."
                  : "Updating projects..."}
              </p>
            )}
            {error && (
              <div
                className="mb-6 flex flex-wrap items-center justify-center gap-3 text-center text-sm text-red-600"
                role="alert"
              >
                <span>{error}</span>
                <button
                  type="button"
                  onClick={refreshProjects}
                  disabled={refreshing}
                  className="font-semibold underline disabled:opacity-60"
                >
                  Retry
                </button>
              </div>
            )}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 lg:gap-8">
              {visibleProjects.map((project, idx) => {
                const tags = project.technologies || project.tags || [];
                const projectId = project.id || project._id;

                return (
                  <motion.div
                    key={projectId || idx}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4 }}
                    className="bg-white rounded-2xl border border-[#302016]/[0.06] shadow-sm overflow-hidden hover:-translate-y-1 hover:shadow-xl hover:shadow-[#302016]/10 transition-all duration-300 flex flex-col group cursor-pointer relative"
                  >
                    <Link
                      to={`/projects/${projectId}`}
                      className="flex flex-col h-full"
                    >
                      <div className="h-48 md:h-52 overflow-hidden relative bg-[#e9e5df]">
                        <img
                          src={
                            project.image_url
                              ? getOptimizedImageUrl(project.image_url, {
                                  width: 768,
                                  aspectRatio: "16:9",
                                })
                              : "/project-fallback.svg"
                          }
                          srcSet={
                            project.image_url
                              ? getResponsiveImageUrlSet(project.image_url, [480, 768, 1024], {
                                  aspectRatio: "16:9",
                                })
                              : undefined
                          }
                          sizes="(max-width: 767px) 100vw, (max-width: 1023px) 50vw, 33vw"
                          onError={(event) => {
                            event.currentTarget.onerror = null;
                            event.currentTarget.src = "/project-fallback.svg";
                          }}
                          alt={project.image_alt_text || project.title}
                          loading="lazy"
                          decoding="async"
                          fetchPriority="low"
                          className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
                        />
                          <div className="absolute inset-x-0 bottom-0 h-16 bg-linear-to-t from-black/30 to-transparent pointer-events-none" />
                      </div>

                      <div className="p-6 flex-1 flex flex-col justify-between">
                        <div>
                          <div className="flex items-center justify-between mb-3">
                            <span className="text-xs font-mono text-[#B95712] px-2.5 py-1 rounded-md bg-[#B95712]/10 border border-[#B95712]/20">
                              {project.category}
                            </span>

                            <div className="flex items-center gap-3 text-gray-600">
                              <button
                                onClick={(e) => handleEdit(e, project)}
                                title="Edit Project"
                                className="p-1 hover:text-[#B95712] transition-colors"
                              >
                                <Pencil size={16} />
                              </button>

                              <button
                                onClick={(e) => handleDelete(e, projectId)}
                                title="Delete Project"
                                className="p-1 hover:text-red-600 transition-colors"
                              >
                                <Trash2 size={16} />
                              </button>

                              {project.github_url && (
                                <a
                                  href={project.github_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  onClick={(e) => e.stopPropagation()}
                                  className="hover:text-[#B95712] transition-colors"
                                >
                                  <FaGithub size={18} />
                                </a>
                              )}
                              {project.live_url && (
                                <a
                                  href={project.live_url}
                                  target="_blank"
                                  rel="noreferrer"
                                  onClick={(e) => e.stopPropagation()}
                                  className="hover:text-[#B95712] transition-colors"
                                >
                                  <ExternalLink size={18} />
                                </a>
                              )}
                            </div>
                          </div>

                          <h4 className="text-xl font-bold text-[#302016] mb-2 group-hover:text-[#B95712] transition-colors">
                            {project.title}
                          </h4>
                          <p className="text-gray-800 text-sm leading-relaxed mb-4 line-clamp-3">
                            {project.description}
                          </p>
                        </div>

                        {tags.length > 0 && (
                          <div className="flex flex-wrap gap-2 pt-4 border-t border-gray-100">
                            {tags.map((tag) => (
                              <span
                                key={tag}
                                className="text-xs font-mono text-gray-600 bg-gray-100 px-2.5 py-1 rounded border border-gray-200"
                              >
                                {tag}
                              </span>
                            ))}
                          </div>
                        )}
                      </div>
                    </Link>
                  </motion.div>
                );
              })}
            </div>
            {displayedProjects.length > 3 && (
              <div className="mt-10 flex justify-center">
                <button
                  type="button"
                  onClick={() => setShowAllProjects((showAll) => !showAll)}
                  aria-expanded={showAllProjects}
                  className="inline-flex items-center gap-2 rounded-full border border-[#B95712]/30 bg-white px-6 py-3 text-sm font-semibold text-[#B95712] shadow-sm transition-all hover:bg-[#B95712] hover:text-white hover:shadow-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#B95712] focus-visible:ring-offset-2"
                >
                  {showAllProjects
                    ? "Show fewer projects"
                    : "View more projects"}
                  {showAllProjects ? (
                    <ArrowUp size={16} />
                  ) : (
                    <ArrowDown size={16} />
                  )}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </section>
  );
};
