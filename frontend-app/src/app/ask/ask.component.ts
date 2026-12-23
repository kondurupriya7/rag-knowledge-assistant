import { Component, signal } from '@angular/core';

import { AskResponse, AskService } from './ask.service';

@Component({
  selector: 'app-ask',
  standalone: true,
  templateUrl: './ask.component.html',
  styleUrl: './ask.component.css',
})
export class AskComponent {
  question = signal('');
  isLoading = signal(false);
  errorMessage = signal<string | null>(null);
  result = signal<AskResponse | null>(null);

  constructor(private askService: AskService) {}

  onQuestionInput(event: Event): void {
    this.question.set((event.target as HTMLTextAreaElement).value);
  }

  /** Split the answer so "[1]"-style citations can be shown as badges. */
  answerParts(answer: string): { text: string; cite: boolean }[] {
    return answer
      .replace(/\*\*/g, '') // drop stray markdown bold markers
      .split(/(\[\d+\])/g)
      .filter((part) => part !== '')
      .map((part) => ({ text: part, cite: /^\[\d+\]$/.test(part) }));
  }

  onEnter(event: Event): void {
    // Enter asks; Shift+Enter inserts a new line.
    if ((event as KeyboardEvent).shiftKey) {
      return;
    }
    event.preventDefault();
    this.ask();
  }

  ask(): void {
    const q = this.question().trim();
    if (!q || this.isLoading()) {
      return;
    }

    this.isLoading.set(true);
    this.errorMessage.set(null);
    this.result.set(null);

    this.askService.ask(q).subscribe({
      next: (res) => {
        this.result.set(res);
        this.isLoading.set(false);
      },
      error: (err) => {
        // The backend sends friendly messages (e.g. credit exhausted) in `detail`.
        this.errorMessage.set(
          err?.error?.detail ?? 'Request failed. Is the backend running with USE_POSTGRES=true?'
        );
        this.isLoading.set(false);
      },
    });
  }
}
