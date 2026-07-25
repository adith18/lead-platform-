import { useState } from 'react';
import { api } from '../api';

export default function PublicForm() {
  const [form, setForm] = useState({ name: '', email: '', phone: '', company: '', message: '' });
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [generalError, setGeneralError] = useState('');

  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const onSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    setGeneralError('');
    setSubmitting(true);
    try {
      await api.submitPublicLead(form);
      setSubmitted(true);
    } catch (err) {
      if (err.data && typeof err.data === 'object') {
        setErrors(err.data);
      } else {
        setGeneralError('Something went wrong. Please try again.');
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (submitted) {
    return (
      <div className="public-page">
        <div className="public-card public-success">
          <div className="dot">✓</div>
          <h1>Thanks, {form.name.split(' ')[0] || 'there'}.</h1>
          <p className="sub">Your message is in. Someone from our team will follow up shortly.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="public-page">
      <div className="public-card">
        <p className="public-eyebrow">Digital Heroes Co · Sales</p>
        <h1>Tell us about your project</h1>
        <p className="sub">Share a few details and a rep will reach out within one business day.</p>

        {generalError && <div className="form-error-banner">{generalError}</div>}

        <form onSubmit={onSubmit}>
          <div className="field">
            <label htmlFor="name">Name</label>
            <input id="name" required value={form.name} onChange={update('name')} placeholder="Jane Doe" />
            {errors.name && <span className="field-error">{String(errors.name)}</span>}
          </div>
          <div className="field">
            <label htmlFor="email">Email</label>
            <input id="email" type="email" required value={form.email} onChange={update('email')} placeholder="jane@company.com" />
            {errors.email && <span className="field-error">{String(errors.email)}</span>}
          </div>
          <div className="field">
            <label htmlFor="company">Company</label>
            <input id="company" value={form.company} onChange={update('company')} placeholder="Company Inc." />
          </div>
          <div className="field">
            <label htmlFor="phone">Phone (optional)</label>
            <input id="phone" value={form.phone} onChange={update('phone')} placeholder="555-0100" />
          </div>
          <div className="field">
            <label htmlFor="message">What are you looking for?</label>
            <textarea id="message" rows={4} value={form.message} onChange={update('message')} placeholder="Tell us a bit about your needs..." />
          </div>
          <button className="btn btn-block" type="submit" disabled={submitting}>
            {submitting ? 'Sending…' : 'Send'}
          </button>
        </form>
      </div>
    </div>
  );
}
