import { Link } from "react-router-dom";
import {
  getOptimizedImageUrl,
  getResponsiveImageUrlSet,
} from "../services/api";

export const ProjectCard = ({ project }) => {
  return (
    <div className="bg-white rounded-2xl p-5 border border-gray-100 shadow-sm hover:shadow-md transition-shadow">
      <Link to={`/projects/${project.id}`}>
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
          className="w-full h-48 object-cover rounded-xl mb-4 cursor-pointer hover:opacity-95 transition-opacity"
        />
      </Link>

      <span className="text-xs font-bold text-[#B95712] uppercase tracking-wider">
        {project.category}
      </span>

      <Link to={`/projects/${project.id}`}>
        <h3 className="text-xl font-bold text-gray-900 mt-1 mb-2 hover:text-[#B95712] transition-colors cursor-pointer">
          {project.title}
        </h3>
      </Link>

      <p className="text-gray-600 text-sm line-clamp-2 mb-4">
        {project.description}
      </p>

      <div className="flex items-center justify-between pt-2 border-t border-gray-100">
        <Link
          to={`/projects/${project.id}`}
          className="text-xs font-semibold text-[#B95712] hover:underline"
        >
          View Full Details →
        </Link>
      </div>
    </div>
  );
};
