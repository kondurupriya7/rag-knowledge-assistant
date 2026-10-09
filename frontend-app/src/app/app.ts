import { Component, signal } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { UploadComponent } from './upload/upload.component';

@Component({
  imports: [RouterOutlet, UploadComponent],
  selector: 'app-root',
  //styleUrl: './app.css',
  standalone: true,
  template: `<app-upload />`,
  //templateUrl: './app.html',
})
export class App {
  protected readonly title = signal('rag-assistant-frontend');
}

