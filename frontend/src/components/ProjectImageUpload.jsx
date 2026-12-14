import { useEffect, useRef, useState } from "react";
import { ImagePlus, Trash2, UploadCloud } from "lucide-react";

const MAX_IMAGE_SIZE = 5 * 1024 * 1024;
const SUPPORTED_TYPES = new Set([
  "image/jpeg",
  "image/png",
  "image/webp",
]);

const formatSize = (bytes) =>
  bytes < 1024 * 1024
    ? `${Math.max(1, Math.round(bytes / 1024))} KB`
    : `${(bytes / (1024 * 1024)).toFixed(1)} MB`;

export const ProjectImageUpload = ({
  file,
  onFileChange,
  existingUrl = "",
  existingAlt = "",
  onRemove,
  progress = 0,
  uploading = false,
}) => {
  const inputRef = useRef(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [error, setError] = useState("");
  const [dragging, setDragging] = useState(false);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const selectFile = (selectedFile) => {
    setError("");
    if (!selectedFile) return;
    if (!SUPPORTED_TYPES.has(selectedFile.type)) {
      setError("Only JPG, JPEG, PNG and WEBP images are supported.");
      setPreviewUrl("");
      onFileChange(null);
      return;
    }
    if (selectedFile.size > MAX_IMAGE_SIZE) {
      setError("The image must be 5 MB or smaller.");
      setPreviewUrl("");
      onFileChange(null);
      return;
    }
    setPreviewUrl(URL.createObjectURL(selectedFile));
    onFileChange(selectedFile);
  };

  const displayedUrl = previewUrl || existingUrl;

  return (
    <div className="space-y-2">
      <div
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          selectFile(event.dataTransfer.files?.[0]);
        }}
        className={`relative min-h-44 rounded-xl border-2 border-dashed p-3 transition-colors ${
          dragging
            ? "border-[#B95712] bg-[#B95712]/5"
            : "border-gray-300 bg-gray-50"
        }`}
      >
        {displayedUrl ? (
          <div className="relative">
            <img
              src={displayedUrl}
              alt={existingAlt || "Selected project cover"}
              className="h-44 w-full rounded-lg object-cover"
            />
            <div className="absolute right-2 top-2 flex gap-2">
              <button
                type="button"
                onClick={() => inputRef.current?.click()}
                className="rounded-lg bg-white/95 p-2 text-[#B95712] shadow"
                title="Replace image"
              >
                <UploadCloud size={16} />
              </button>
              {onRemove && (
                <button
                  type="button"
                  onClick={() => {
                    setPreviewUrl("");
                    onRemove();
                  }}
                  className="rounded-lg bg-white/95 p-2 text-red-600 shadow"
                  title="Remove image"
                >
                  <Trash2 size={16} />
                </button>
              )}
            </div>
          </div>
        ) : (
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="flex min-h-44 w-full flex-col items-center justify-center text-gray-500"
          >
            <ImagePlus size={28} className="mb-2 text-[#B95712]" />
            <span className="text-sm font-semibold">Drop an image here</span>
            <span className="mt-1 text-xs">or click to browse</span>
            <span className="mt-2 text-xs text-gray-400">
              JPG, JPEG, PNG or WEBP up to 5 MB
            </span>
          </button>
        )}

        <input
          ref={inputRef}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
          className="hidden"
          onChange={(event) => selectFile(event.target.files?.[0])}
        />
      </div>

      {file && (
        <div className="flex items-center justify-between text-xs text-gray-600">
          <span className="truncate pr-3">
            {file.name} ({formatSize(file.size)})
          </span>
          {uploading && <span>{progress}%</span>}
        </div>
      )}
      {uploading && (
        <div className="h-1.5 overflow-hidden rounded-full bg-gray-200">
          <div
            className="h-full bg-[#B95712] transition-all"
            style={{ width: `${progress}%` }}
          />
        </div>
      )}
      {error && <p className="text-xs font-medium text-red-600">{error}</p>}
    </div>
  );
};
