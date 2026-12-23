import { CommonModule } from '@angular/common';
import { Component, ElementRef, ViewChild, signal } from '@angular/core';

import { DocumentSummary, UploadResponse, UploadService } from './upload.service';

@Component({
  selector: 'app-upload',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './upload.component.html',
  styleUrl: './upload.component.css',
})
export class UploadComponent {
  @ViewChild('fileInput') fileInput?: ElementRef<HTMLInputElement>;

  selectedFile = signal<File | null>(null);
  isUploading = signal(false);
  errorMessage = signal<string | null>(null);
  lastResult = signal<UploadResponse | null>(null);
  documents = signal<DocumentSummary[]>([]);

  constructor(private uploadService: UploadService) {
    this.refreshDocuments();
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    this.selectedFile.set(input.files?.[0] ?? null);
    this.errorMessage.set(null);
  }

  upload(): void {
    const file = this.selectedFile();
    if (!file) {
      return;
    }

    this.isUploading.set(true);
    this.errorMessage.set(null);

    this.uploadService.uploadDocument(file).subscribe({
      next: (result) => {
        this.lastResult.set(result);
        this.isUploading.set(false);
        this.selectedFile.set(null);
        if (this.fileInput) {
          this.fileInput.nativeElement.value = ''; // clear the visible file name
        }
        this.refreshDocuments();
      },
      error: (err) => {
        this.errorMessage.set(err?.error?.detail ?? 'Upload failed. Is the backend running?');
        this.isUploading.set(false);
      },
    });
  }

  deleteDocument(doc: DocumentSummary): void {
    if (!confirm(`Delete "${doc.filename}" and its ${doc.num_chunks} chunks?`)) {
      return;
    }
    this.errorMessage.set(null);
    this.uploadService.deleteDocument(doc.id).subscribe({
      next: () => this.refreshDocuments(),
      error: (err) => {
        this.errorMessage.set(err?.error?.detail ?? 'Delete failed. Is the backend running?');
      },
    });
  }

  private refreshDocuments(): void {
    this.uploadService.listDocuments().subscribe({
      next: (docs) => this.documents.set(docs),
      error: () => {
        // Backend may not be running yet on first load — not worth surfacing as an error.
      },
    });
  }
}
