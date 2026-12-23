import { HttpClient } from '@angular/common/http';
import { Injectable } from '@angular/core';
import { Observable } from 'rxjs';

export interface Source {
  citation: number;
  document_id: number;
  filename: string;
  chunk_index: number;
  similarity: number | null;
  relevance: number | null;
  text: string;
}

export interface AskResponse {
  answer: string;
  model: string;
  usage: {
    input_tokens: number;
    output_tokens: number;
    estimated_cost_usd: number;
  };
  sources: Source[];
}

@Injectable({ providedIn: 'root' })
export class AskService {
  // Swap this for an environment value once you deploy.
  private readonly apiBase = 'http://localhost:8000';

  constructor(private http: HttpClient) {}

  ask(question: string, topK = 4): Observable<AskResponse> {
    return this.http.post<AskResponse>(`${this.apiBase}/ask`, {
      question,
      top_k: topK,
    });
  }
}
