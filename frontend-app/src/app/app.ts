import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { UploadComponent } from './upload/upload.component';
import { AskComponent } from './ask/ask.component';

@Component({
  imports: [RouterOutlet, UploadComponent, AskComponent],
  selector: 'app-root',
  //styleUrl: './app.css',
  standalone: true,
  template: `
    <header class="topbar">
      <span class="brand">Personal RAG Knowledge Assistant</span>
      <span class="stack">Angular · FastAPI · pgvector · Claude</span>
    </header>
    <main class="layout">
      <app-upload />
      <app-ask />
    </main>
  `,
  styles: [
    `
      .topbar {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 1rem;
        padding: 0.9rem 1.5rem;
        background: var(--accent);
        color: #fff;
      }
      .brand {
        font-weight: 600;
        font-size: 1.05rem;
      }
      .stack {
        font-size: 0.85rem;
        opacity: 0.85;
      }
      @media (max-width: 700px) {
        .stack {
          display: none;
        }
      }
      .layout {
        display: grid;
        grid-template-columns: minmax(0, 1.15fr) minmax(0, 1.3fr);
        gap: 1.5rem;
        align-items: start;
        max-width: 1200px;
        margin: 2rem auto;
        padding: 0 1.5rem;
      }
      @media (max-width: 900px) {
        .layout {
          grid-template-columns: minmax(0, 1fr);
        }
      }
    `,
  ],
  //templateUrl: './app.html',
})
export class App {
  protected readonly title = signal('rag-assistant-frontend');
}

