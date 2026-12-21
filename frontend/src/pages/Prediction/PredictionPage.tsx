import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { Activity, AlertTriangle, CheckCircle2, RotateCcw, ShieldCheck, Stethoscope } from 'lucide-react';
import { DemoBanner, PageHeader } from '../../components/common/PageHeader';
import { getApiErrorMessage } from '../../services/api';
import { predictCkd } from '../../services/prediction.service';
import type { PredictionRequest } from '../../types';

const numericFields: { key: keyof PredictionRequest; label: string; unit?: string; min?: number; max?: number; step?: string }[] = [
  { key: 'age', label: 'Age', unit: 'years', min: 0, max: 120 },
  { key: 'bp', label: 'Blood pressure', unit: 'mmHg', min: 0 },
  { key: 'sg', label: 'Specific gravity', min: 1, max: 1.03, step: '0.005' },
  { key: 'al', label: 'Albumin', unit: 'scale 0–5', min: 0, max: 5 },
  { key: 'su', label: 'Sugar', unit: 'scale 0–5', min: 0, max: 5 },
  { key: 'bgr', label: 'Blood glucose', unit: 'mg/dL', min: 0 },
  { key: 'bu', label: 'Blood urea', unit: 'mg/dL', min: 0 },
  { key: 'sc', label: 'Serum creatinine', unit: 'mg/dL', min: 0 },
  { key: 'sod', label: 'Sodium', unit: 'mEq/L', min: 0 },
  { key: 'pot', label: 'Potassium', unit: 'mEq/L', min: 0 },
  { key: 'hemo', label: 'Hemoglobin', unit: 'g/dL', min: 0 },
  { key: 'pcv', label: 'Packed cell volume', unit: '%', min: 0 },
  { key: 'wc', label: 'White blood cell count', unit: 'cells/cmm', min: 0 },
  { key: 'rc', label: 'Red blood cell count', unit: 'millions/cmm', min: 0 },
];
const categoricalFields: { key: keyof PredictionRequest; label: string; options: string[] }[] = [
  { key: 'rbc', label: 'Red blood cells', options: ['normal', 'abnormal'] },
  { key: 'pc', label: 'Pus cell', options: ['normal', 'abnormal'] },
  { key: 'pcc', label: 'Pus cell clumps', options: ['present', 'notpresent'] },
  { key: 'ba', label: 'Bacteria', options: ['present', 'notpresent'] },
  { key: 'htn', label: 'Hypertension', options: ['yes', 'no'] },
  { key: 'dm', label: 'Diabetes mellitus', options: ['yes', 'no'] },
  { key: 'cad', label: 'Coronary artery disease', options: ['yes', 'no'] },
  { key: 'appet', label: 'Appetite', options: ['good', 'poor'] },
  { key: 'pe', label: 'Pedal edema', options: ['yes', 'no'] },
  { key: 'ane', label: 'Anemia', options: ['yes', 'no'] },
];
type NumericKey = 'age' | 'bp' | 'sg' | 'al' | 'su' | 'bgr' | 'bu' | 'sc' | 'sod' | 'pot' | 'hemo' | 'pcv' | 'wc' | 'rc';
type CategoricalKey = 'rbc' | 'pc' | 'pcc' | 'ba' | 'htn' | 'dm' | 'cad' | 'appet' | 'pe' | 'ane';

function PredictionPage() {
  const [values, setValues] = useState<Record<string, string>>({});
  const [validationError, setValidationError] = useState('');
  const mutation = useMutation({ mutationFn: predictCkd });
  const result = mutation.data;

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const age = Number(values.age);
    if (values.age === undefined || values.age === '' || !Number.isFinite(age) || age < 0 || age > 120) {
      setValidationError('Enter an age between 0 and 120 years.');
      return;
    }
    const numericValues: Partial<Record<NumericKey, number>> = {};
    for (const field of numericFields) {
      const value = values[field.key];
      if (value !== undefined && value !== '') {
        const numeric = Number(value);
        if (!Number.isFinite(numeric)) { setValidationError(`${field.label} must be a valid number.`); return; }
        numericValues[field.key as NumericKey] = numeric;
      }
    }
    const categoricalValues: Partial<Record<CategoricalKey, string>> = {};
    for (const field of categoricalFields) {
      if (values[field.key]) categoricalValues[field.key as CategoricalKey] = values[field.key];
    }
    const emptyFeatures: PredictionRequest = {
      age: null,
      bp: null,
      sg: null,
      al: null,
      su: null,
      bgr: null,
      bu: null,
      sc: null,
      sod: null,
      pot: null,
      hemo: null,
      pcv: null,
      wc: null,
      rc: null,
      rbc: null,
      pc: null,
      pcc: null,
      ba: null,
      htn: null,
      dm: null,
      cad: null,
      appet: null,
      pe: null,
      ane: null,
    };
    const payload: PredictionRequest = { ...emptyFeatures, ...numericValues, ...categoricalValues };
    setValidationError('');
    mutation.reset();
    try { await mutation.mutateAsync(payload); } catch { /* The mutation state displays the API error below. */ }
  }

  function clearForm() {
    setValues({});
    setValidationError('');
    mutation.reset();
  }

  return (
    <div className="page-stack">
      <PageHeader title="CKD prediction" description="Enter available screening parameters to request a model-generated prediction." action={<DemoBanner>Research screening · Not a diagnosis</DemoBanner>} />
      <div className="notice prediction-notice"><AlertTriangle size={16} strokeWidth={1.5} /><div><strong>For research and screening support only.</strong> Predictions are not confirmed diagnoses and must not guide care without qualified clinical evaluation. Avoid entering identifiable patient information.</div></div>
      <div className="prediction-layout">
        <form className="card prediction-form" onSubmit={(event) => void submit(event)} noValidate>
          <div className="form-section-title"><div><h3 className="section-title"><span className="section-icon"><Activity size={16} strokeWidth={1.5} /></span>Screening parameters</h3><p className="section-subtitle">Provide available values. All fields except age are optional.</p></div><button type="button" className="btn btn-ghost" onClick={clearForm}><RotateCcw size={14} strokeWidth={1.5} /> Reset form</button></div>
          <div className="form-section"><h4>Patient parameters</h4><div className="form-grid prediction-fields">
            {numericFields.map((field) => <label className="form-field" key={field.key}><span>{field.label}{field.key === 'age' && <b className="required-mark"> *</b>}</span><div className="input-unit"><input type="number" inputMode="decimal" min={field.min} max={field.max} step={field.step ?? 'any'} required={field.key === 'age'} value={values[field.key] ?? ''} onChange={(event) => { setValues((current) => ({ ...current, [field.key]: event.target.value })); setValidationError(''); }} aria-label={field.label} />{field.unit && <small>{field.unit}</small>}</div></label>)}
          </div></div>
          <div className="form-section"><h4>Clinical history and observations</h4><div className="form-grid categorical-fields">
            {categoricalFields.map((field) => <label className="form-field" key={field.key}><span>{field.label}</span><select className="select" value={values[field.key] ?? ''} onChange={(event) => setValues((current) => ({ ...current, [field.key]: event.target.value }))}><option value="">Not provided</option>{field.options.map((option) => <option key={option} value={option}>{option === 'notpresent' ? 'Not present' : option.charAt(0).toUpperCase() + option.slice(1)}</option>)}</select></label>)}
          </div></div>
          {validationError && <p className="form-error" role="alert">{validationError}</p>}
          {mutation.isError && <p className="form-error" role="alert">{getApiErrorMessage(mutation.error)}</p>}
          <div className="form-actions"><span className="required-hint"><b className="required-mark">*</b> Required field</span><button type="submit" className="btn btn-primary predict-button" disabled={mutation.isPending}><Stethoscope size={16} strokeWidth={1.5} />{mutation.isPending ? 'Running prediction…' : 'Run CKD prediction'}</button></div>
        </form>

        <aside className="prediction-aside">
          <section className={`card result-card ${result ? 'has-result' : ''}`}>
            <div className="result-card-head"><span className="result-icon">{result ? <CheckCircle2 size={16} strokeWidth={1.5} /> : <Activity size={16} strokeWidth={1.5} />}</span><span className="chart-caption">{result ? 'Model result' : 'Result panel'}</span></div>
            {!result ? <div className="result-placeholder"><span className="result-placeholder-icon"><Stethoscope size={20} strokeWidth={1.5} /></span><h3>{mutation.isPending ? 'Evaluating provided values' : 'Result panel'}</h3><p>{mutation.isPending ? 'The configured CKD model is processing this request.' : 'Complete the required field and submit to view the model response.'}</p>{mutation.isPending && <div className="loading-bar"><i /></div>}</div> :
              <div className="result-content"><span className={`result-class ${result.prediction.toLowerCase() === 'ckd' ? 'result-alert' : 'result-normal'}`}>{result.prediction.toUpperCase()}</span><p className="result-title">Model prediction</p>
                <div className="probability-row"><div><span>CKD probability</span><strong>{(result.ckd_probability * 100).toFixed(1)}%</strong></div><div className="probability-track"><i style={{ width: `${Math.min(100, Math.max(0, result.ckd_probability * 100))}%` }} /></div></div>
                <div className="probability-row"><div><span>Not-CKD probability</span><strong>{(result.notckd_probability * 100).toFixed(1)}%</strong></div><div className="probability-track neutral"><i style={{ width: `${Math.min(100, Math.max(0, result.notckd_probability * 100))}%` }} /></div></div>
                <div className="result-disclaimer"><ShieldCheck size={15} strokeWidth={1.5} />{result.disclaimer}</div>
              </div>}
          </section>
          <section className="card model-info"><h3 className="section-title">About this screening tool</h3><p>This form submits only to the configured backend prediction route. The model output is probabilistic and may be affected by missing or incomplete parameters.</p><div className="model-info-row"><span>Endpoint</span><code>POST /api/v1/prediction/predict</code></div><div className="model-info-row"><span>Mode</span><strong>Research support</strong></div></section>
          <div className="notice small-notice"><ShieldCheck size={15} strokeWidth={1.5} /><span>Use only de-identified values. A qualified clinician must interpret all results.</span></div>
        </aside>
      </div>
    </div>
  );
}

export default PredictionPage;
