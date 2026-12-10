import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { UploadComponent } from './upload/upload.component';
import { AskComponent } from './ask/ask.component';

@Component({
  imports: [RouterOutlet, UploadComponent, AskComponent],
  selector: 'app-root',
  //styleUrl: './app.css',
  standalone: true,
  template: `<app-upload /><app-ask />`,
  //templateUrl: './app.html',
})
export class App {
  protected readonly title = signal('rag-assistant-frontend');
}

