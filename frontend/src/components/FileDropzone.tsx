import React, { useRef, useState } from 'react';

interface FileDropzoneProps {
  onFilesSelected: (files: File[]) => void;
  accept?: string;
  maxFiles?: number;
  disabled?: boolean;
}

const fileDropzoneStyles = `
  .file-dropzone {
    position: relative;
    border: 2px dashed var(--border-color);
    border-radius: var(--border-radius-lg);
    padding: var(--spacing-2xl);
    text-align: center;
    cursor: pointer;
    transition: all var(--transition-duration) var(--transition-easing);
    background-color: rgba(34, 184, 207, 0.02);
  }

  .file-dropzone:hover:not(.disabled) {
    border-color: var(--accent);
    background-color: rgba(34, 184, 207, 0.05);
  }

  .file-dropzone.dragover {
    border-color: var(--accent);
    background-color: rgba(34, 184, 207, 0.1);
  }

  .file-dropzone.disabled {
    opacity: 0.6;
    cursor: not-allowed;
  }

  .file-dropzone-input {
    display: none;
  }

  .file-dropzone-icon {
    font-size: 2.5rem;
    margin-bottom: var(--spacing-md);
  }

  .file-dropzone-title {
    font-size: var(--font-size-lg);
    font-weight: 600;
    color: var(--text-primary);
    margin: 0 0 var(--spacing-sm) 0;
  }

  .file-dropzone-description {
    color: var(--text-muted);
    font-size: var(--font-size-sm);
    margin: 0;
  }

  .file-dropzone-button {
    display: inline-block;
    margin-top: var(--spacing-md);
    background-color: var(--accent);
    color: var(--bg-primary);
    padding: 0.5rem 1.25rem;
    border-radius: var(--border-radius-md);
    font-weight: 600;
    font-size: var(--font-size-sm);
    border: none;
    cursor: pointer;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .file-dropzone-button:hover {
    opacity: 0.9;
  }

  .file-list {
    margin-top: var(--spacing-lg);
    padding-top: var(--spacing-lg);
    border-top: 1px solid var(--border-color);
  }

  .file-list-title {
    font-size: var(--font-size-sm);
    font-weight: 600;
    color: var(--text-muted);
    margin: 0 0 var(--spacing-md) 0;
    text-transform: uppercase;
  }

  .file-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: var(--spacing-md);
    background-color: var(--bg-primary);
    border: 1px solid var(--border-color);
    border-radius: var(--border-radius-md);
    margin-bottom: var(--spacing-sm);
  }

  .file-item-info {
    flex: 1;
    text-align: left;
  }

  .file-item-name {
    font-weight: 500;
    color: var(--text-primary);
    margin: 0;
    word-break: break-all;
  }

  .file-item-size {
    color: var(--text-muted);
    font-size: var(--font-size-xs);
    margin: 0.25rem 0 0 0;
  }

  .file-item-remove {
    background: none;
    border: none;
    color: #E5484D;
    cursor: pointer;
    padding: 0;
    margin-left: var(--spacing-md);
    font-size: 1.25rem;
    transition: opacity var(--transition-duration) var(--transition-easing);
  }

  .file-item-remove:hover {
    opacity: 0.7;
  }
`;

const formatFileSize = (bytes: number): string => {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
};

export const FileDropzone: React.FC<FileDropzoneProps> = ({
  onFilesSelected,
  accept = 'image/*,video/*',
  maxFiles = 1,
  disabled = false,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);

  const handleDragOver = (e: React.DragEvent) => {
    if (disabled) return;
    e.preventDefault();
    e.stopPropagation();
    setDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(false);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (disabled) return;
    setDragOver(false);

    const files = Array.from(e.dataTransfer.files);
    handleFilesChange(files);
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(e.target.files || []);
    handleFilesChange(files);
  };

  const handleFilesChange = (files: File[]) => {
    const filtered = files.slice(0, maxFiles);
    setSelectedFiles(filtered);
    onFilesSelected(filtered);
  };

  const removeFile = (index: number) => {
    const updated = selectedFiles.filter((_, i) => i !== index);
    setSelectedFiles(updated);
    onFilesSelected(updated);
  };

  return (
    <>
      <style>{fileDropzoneStyles}</style>
      <div>
        <div
          className={`file-dropzone ${dragOver ? 'dragover' : ''} ${disabled ? 'disabled' : ''}`}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
          onClick={() => !disabled && fileInputRef.current?.click()}
          role="button"
          tabIndex={disabled ? -1 : 0}
          onKeyDown={(e) => {
            if ((e.key === 'Enter' || e.key === ' ') && !disabled) {
              fileInputRef.current?.click();
            }
          }}
        >
          <input
            ref={fileInputRef}
            type="file"
            className="file-dropzone-input"
            onChange={handleFileInputChange}
            accept={accept}
            multiple={maxFiles > 1}
            disabled={disabled}
          />
          <div className="file-dropzone-icon">📁</div>
          <h3 className="file-dropzone-title">Drop files here</h3>
          <p className="file-dropzone-description">or click to browse</p>
          <button
            type="button"
            className="file-dropzone-button"
            onClick={(e) => {
              e.stopPropagation();
              fileInputRef.current?.click();
            }}
            disabled={disabled}
          >
            Choose Files
          </button>
        </div>

        {selectedFiles.length > 0 && (
          <div className="file-list">
            <p className="file-list-title">Selected Files ({selectedFiles.length})</p>
            {selectedFiles.map((file, index) => (
              <div key={`${file.name}-${index}`} className="file-item">
                <div className="file-item-info">
                  <p className="file-item-name">{file.name}</p>
                  <p className="file-item-size">{formatFileSize(file.size)}</p>
                </div>
                <button
                  type="button"
                  className="file-item-remove"
                  onClick={() => removeFile(index)}
                  aria-label={`Remove ${file.name}`}
                >
                  ✕
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </>
  );
};
