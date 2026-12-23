import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

export interface UploadResponse {
  document_id: number;
  filename: string;
  char_count: number;
  num_chunks: number;
  preview: string[];
}

export interface DocumentSummary {
  id: number;
  filename: string;
  uploaded_at: string;
  char_count: number;
  num_chunks: number;
}

@Injectable({ providedIn: 'root' })
export class UploadService {
  // Swap this for an environment.ts value once you deploy.
  private readonly apiBase = 'http://localhost:8000';

  constructor(private http: HttpClient) {}

  uploadDocument(file: File): Observable<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    return this.http.post<UploadResponse>(`${this.apiBase}/documents/upload`, formData);
  }

  listDocuments(): Observable<DocumentSummary[]> {
    return this.http.get<DocumentSummary[]>(`${this.apiBase}/documents`);
  }

  deleteDocument(id: number): Observable<{ deleted: number }> {
    return this.http.delete<{ deleted: number }>(`${this.apiBase}/documents/${id}`);
  }
}
