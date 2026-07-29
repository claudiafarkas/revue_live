type PdfDocumentPreviewProps = {
  src: string;
  title?: string;
  className?: string;
  emptyMessage?: string;
};

export function PdfDocumentPreview({
  src,
  title = 'PDF preview',
  className = 'document-preview__frame',
  emptyMessage = 'Your PDF preview will appear here after upload.',
}: PdfDocumentPreviewProps) {
  if (!src) {
    return (
      <div className="document-preview__empty">
        <p>{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className="document-preview__viewer">
      <iframe title={title} src={src} className={className} />
      <p className="document-preview__fallback">
        <a href={src} target="_blank" rel="noopener noreferrer">
          Open PDF in a new tab
        </a>
      </p>
    </div>
  );
}
