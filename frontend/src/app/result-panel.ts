import { DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';
import { FAMILIES, Family, PredictionResponse } from './prediction.service';

/** Binary result, family probabilities and advisory guidance for one prediction. */
@Component({
  imports: [DecimalPipe],
  selector: 'app-result-panel',
  templateUrl: './result-panel.html',
  host: { class: 'result-panel' },
})
export class ResultPanel {
  readonly prediction = input.required<PredictionResponse>();
  /** The dataset's true label, when the input is an unmodified catalogue record. */
  readonly truth = input<{ attack_type: string; family: Family } | null>(null);
  readonly families = FAMILIES;
}
