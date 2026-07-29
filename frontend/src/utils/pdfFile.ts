const PDF_MIME_TYPES = new Set(['application/pdf', 'application/x-pdf']);

export function isPdfFile(file: File): boolean {
  const type = file.type.trim().toLowerCase();
  if (type && PDF_MIME_TYPES.has(type)) {
    return true;
  }

  return file.name.trim().toLowerCase().endsWith('.pdf');
}

export function readBlobAsDataUrl(blob: Blob): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === 'string') {
        resolve(reader.result);
        return;
      }
      reject(new Error('Unable to read PDF data.'));
    };
    reader.onerror = () => reject(reader.error ?? new Error('Unable to read PDF data.'));
    reader.readAsDataURL(blob);
  });
}
