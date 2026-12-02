(() => {
  'use strict';

  const labelOverrides = {
    organization_slug: 'Institution code',
    organization_name: 'Organization',
    requested_role: 'Role',
    work_email: 'Work email',
    temporary_password: 'Temporary password',
    current_password: 'Current password',
    new_password: 'New password',
    confirm_password: 'Confirm password',
    graduation_year: 'Graduation year',
    target_organization_slug: 'Target institution code',
    scheduled_at: 'Scheduled date and time',
    registration_deadline: 'Registration deadline',
    event_date: 'Event date',
  };

  const PASSWORD_POLICY_HELP = 'Use 12–128 characters with uppercase, lowercase, a number and a symbol. Or use a varied passphrase of 20–128 characters.';
  const PASSWORD_PATTERN = '(?:.{20,128}|(?=.*[a-z])(?=.*[A-Z])(?=.*[0-9])(?=.*[^A-Za-z0-9]).{12,128})';

  const FORM_CONTRACTS = Object.freeze({
    'admin-form': {
      username: {minLength: 3, maxLength: 80},
      full_name: {maxLength: 200},
      temporary_password: {minLength: 12, maxLength: 128},
    },
    'institution-student-form': {
      full_name: {minLength: 2, maxLength: 200},
      username: {minLength: 3, maxLength: 80},
      temporary_password: {minLength: 12, maxLength: 128},
      graduation_year: {min: 2020, max: 2040},
      cgpa: {min: 0, max: 10, step: 0.01},
    },
    'institution-recruiter-form': {
      full_name: {maxLength: 200},
      company_name: {maxLength: 250},
      username: {minLength: 3, maxLength: 80},
      temporary_password: {minLength: 12, maxLength: 128},
    },
    'org-form': {
      name: {minLength: 2, maxLength: 200},
      slug: {
        minLength: 2,
        maxLength: 120,
        pattern: '[A-Za-z0-9-]+',
        title: 'Use only letters, numbers and hyphens.',
      },
    },
    'job-form': {
      title: {minLength: 3, maxLength: 200},
      description: {minLength: 20, maxLength: 12000},
      location: {maxLength: 200},
      salary_range: {maxLength: 120},
      experience_required: {maxLength: 120},
    },
    'drive-form': {
      title: {minLength: 3, maxLength: 250},
      min_cgpa: {min: 0, max: 10, step: 0.01},
      min_tenth_percentage: {min: 0, max: 100, step: 0.01},
      min_twelfth_percentage: {min: 0, max: 100, step: 0.01},
      min_diploma_percentage: {min: 0, max: 100, step: 0.01},
      max_active_backlogs: {min: 0},
      max_historical_backlogs: {min: 0},
      max_academic_gap_months: {min: 0},
      notes: {maxLength: 5000},
    },
    'apply-form': {
      cover_note: {maxLength: 5000},
    },
  });

  const cleanMessage = value => String(value || '')
    .replace(/^Value error,\s*/i, '')
    .replace(/^Assertion failed,\s*/i, '')
    .trim();

  function fieldLabel(field) {
    const key = String(field || '').trim();
    if (!key) return '';
    if (labelOverrides[key]) return labelOverrides[key];
    const text = key.replace(/[_-]+/g, ' ').trim();
    return text ? text.charAt(0).toUpperCase() + text.slice(1) : '';
  }

  function fallbackMessage(status) {
    if (status === 400) return 'Please review the submitted information and try again.';
    if (status === 401) return 'Your session is no longer valid. Sign in and try again.';
    if (status === 403) return 'You do not have permission to perform this action.';
    if (status === 404) return 'The requested record could not be found.';
    if (status === 409) return 'This change conflicts with an existing record. Refresh and try again.';
    if (status === 413) return 'The selected file is larger than the allowed upload limit.';
    if (status === 422) return 'Please correct the highlighted fields and try again.';
    if (status === 429) return 'Too many requests were submitted. Wait briefly and try again.';
    if (status >= 500) return 'PlaceAI could not complete this request right now. Please try again.';
    return 'PlaceAI could not complete this request. Please review the form and try again.';
  }

  function strongPasswordMessage(value) {
    const password = String(value || '');
    if (!password) return '';
    if (password.length < 12) return 'Password must be at least 12 characters long.';
    if (password.length > 128) return 'Password must be 128 characters or fewer.';
    if (password.length >= 20 && password.length <= 128 && new Set(password.toLowerCase()).size >= 8) return '';
    if (!/[a-z]/.test(password)) return 'Password must contain a lowercase letter.';
    if (!/[A-Z]/.test(password)) return 'Password must contain an uppercase letter.';
    if (!/[0-9]/.test(password)) return 'Password must contain a number.';
    if (!/[^A-Za-z0-9]/.test(password)) return 'Password must contain a symbol.';
    return '';
  }

  function isStrongPasswordField(input) {
    if (!(input instanceof HTMLInputElement) || input.type !== 'password') return false;
    const name = input.name;
    if (name === 'temporary_password' || name === 'new_password') return true;
    if (name !== 'password') return false;
    const formId = input.closest('form')?.id || '';
    return formId === 'role-student-signup-form' || formId === 'signup-form';
  }

  function syncPasswordValidity(input) {
    if (!isStrongPasswordField(input)) return;
    input.setCustomValidity(strongPasswordMessage(input.value));
  }

  function decoratePasswordField(input) {
    if (!isStrongPasswordField(input) || input.dataset.placeaiPasswordPolicy === 'true') return;
    input.dataset.placeaiPasswordPolicy = 'true';
    input.minLength = 12;
    input.maxLength = 128;
    input.pattern = PASSWORD_PATTERN;
    input.title = PASSWORD_POLICY_HELP;
    if (input.name !== 'password') input.autocomplete = 'new-password';

    const existingHelpId = input.getAttribute('aria-describedby');
    const formId = input.closest('form')?.id || '';
    const suppressVisiblePolicyHelp = formId === 'role-student-signup-form';
    if (!existingHelpId && !suppressVisiblePolicyHelp) {
      const help = document.createElement('small');
      const id = `placeai-password-policy-${Math.random().toString(36).slice(2, 10)}`;
      help.id = id;
      help.className = 'placeai-password-policy';
      help.textContent = PASSWORD_POLICY_HELP;
      input.setAttribute('aria-describedby', id);
      const label = input.closest('label');
      if (label) label.appendChild(help);
      else input.insertAdjacentElement('afterend', help);
    }

    input.addEventListener('input', () => syncPasswordValidity(input));
    input.addEventListener('change', () => syncPasswordValidity(input));
    input.addEventListener('invalid', () => syncPasswordValidity(input));
    syncPasswordValidity(input);
  }

  function enhancePasswordPolicies(root = document) {
    const inputs = [];
    if (root instanceof HTMLInputElement) inputs.push(root);
    root.querySelectorAll?.('input[type="password"]')?.forEach(input => inputs.push(input));
    inputs.forEach(decoratePasswordField);
  }

  function applyContractToControl(control, contract) {
    if (!control || !contract) return;
    if (Number.isInteger(contract.minLength)) control.minLength = contract.minLength;
    if (Number.isInteger(contract.maxLength)) control.maxLength = contract.maxLength;
    if (contract.min !== undefined) control.min = String(contract.min);
    if (contract.max !== undefined) control.max = String(contract.max);
    if (contract.step !== undefined) control.step = String(contract.step);
    if (contract.pattern) control.pattern = contract.pattern;
    if (contract.title) control.title = contract.title;
  }

  function syncCampusTargetRequirement(form) {
    if (!(form instanceof HTMLFormElement) || form.id !== 'job-form') return;
    const visibility = form.querySelector('[name="visibility"]');
    const target = form.querySelector('[name="target_organization_slug"]');
    if (!visibility || !target) return;
    target.required = visibility.value === 'campus';
    target.setAttribute('aria-required', target.required ? 'true' : 'false');
  }

  function enhanceFormContracts(root = document) {
    const forms = [];
    if (root instanceof HTMLFormElement) forms.push(root);
    root.querySelectorAll?.('form[id]')?.forEach(form => forms.push(form));

    for (const form of forms) {
      const contract = FORM_CONTRACTS[form.id];
      if (!contract) continue;
      for (const [name, rules] of Object.entries(contract)) {
        applyContractToControl(form.querySelector(`[name="${name}"]`), rules);
      }
      if (form.id === 'job-form' && form.dataset.placeaiCampusContract !== 'true') {
        form.dataset.placeaiCampusContract = 'true';
        form.querySelector('[name="visibility"]')?.addEventListener('change', () => syncCampusTargetRequirement(form));
      }
      syncCampusTargetRequirement(form);
    }
  }

  function installClientContracts() {
    enhancePasswordPolicies();
    enhanceFormContracts();
    const observer = new MutationObserver(records => {
      for (const record of records) {
        record.addedNodes.forEach(node => {
          if (!(node instanceof Element)) return;
          enhancePasswordPolicies(node);
          enhanceFormContracts(node);
        });
      }
    });
    if (document.body) observer.observe(document.body, {childList: true, subtree: true});
  }

  function normalize(payload = {}, status = 0) {
    const numericStatus = Number(status) || 0;
    const detail = payload && typeof payload === 'object' ? payload.detail : null;
    const fieldErrors = {};
    const summaries = [];

    // Never render backend-provided 5xx detail into a user workspace. Operational
    // diagnosis belongs in protected admin observability and server logs.
    if (numericStatus >= 500) {
      return {message: fallbackMessage(numericStatus), fieldErrors};
    }

    if (detail && typeof detail === 'object' && !Array.isArray(detail)) {
      const nestedMessage = cleanMessage(detail.message || detail.detail || '');
      if (nestedMessage) return {message: nestedMessage, fieldErrors};
    }

    if (typeof detail === 'string' && cleanMessage(detail)) {
      return {message: cleanMessage(detail), fieldErrors};
    }

    if (Array.isArray(detail)) {
      for (const item of detail) {
        if (typeof item === 'string') {
          const message = cleanMessage(item);
          if (message) summaries.push(message);
          continue;
        }
        if (!item || typeof item !== 'object') continue;
        const message = cleanMessage(item.msg);
        if (!message) continue;
        const location = Array.isArray(item.loc)
          ? item.loc.filter(part => !['body', 'query', 'path', 'header'].includes(String(part)))
          : [];
        const last = [...location].reverse().find(part => typeof part === 'string' && part.trim());
        const field = last ? String(last) : '';
        if (field) {
          fieldErrors[field] ||= [];
          if (!fieldErrors[field].includes(message)) fieldErrors[field].push(message);
          summaries.push(`${fieldLabel(field)}: ${message}`);
        } else {
          summaries.push(message);
        }
      }
    }

    const unique = [...new Set(summaries)];
    return {
      message: unique.length ? unique.join(' ') : fallbackMessage(numericStatus),
      fieldErrors,
    };
  }

  class PlaceAIApiError extends Error {
    constructor(payload, status) {
      const normalized = normalize(payload, status);
      super(normalized.message);
      this.name = 'PlaceAIApiError';
      this.status = Number(status) || 0;
      this.fieldErrors = normalized.fieldErrors;
      const nestedDetail = payload && typeof payload === 'object' && payload.detail && typeof payload.detail === 'object' && !Array.isArray(payload.detail)
        ? payload.detail
        : null;
      this.code = payload && typeof payload === 'object' ? (payload.code || nestedDetail?.code || null) : null;
    }
  }

  function createError(payload, status) {
    return new PlaceAIApiError(payload, status);
  }

  async function fromResponse(response) {
    const contentType = response?.headers?.get?.('content-type') || '';
    let payload = {};
    if (contentType.includes('application/json')) {
      payload = await response.json().catch(() => ({}));
    }
    return createError(payload, response?.status || 0);
  }

  function selectorForName(name) {
    const escaped = globalThis.CSS?.escape ? globalThis.CSS.escape(name) : String(name).replace(/["\\]/g, '\\$&');
    return `[name="${escaped}"]`;
  }

  function clearForm(form) {
    if (!(form instanceof HTMLFormElement)) return;
    form.querySelectorAll('.placeai-field-error').forEach(node => node.remove());
    form.querySelectorAll('[aria-invalid="true"]').forEach(node => node.removeAttribute('aria-invalid'));
  }

  function applyToForm(form, error, summaryNode = null) {
    if (!(form instanceof HTMLFormElement)) return 0;
    clearForm(form);
    const fieldErrors = error?.fieldErrors && typeof error.fieldErrors === 'object' ? error.fieldErrors : {};
    let applied = 0;
    for (const [field, messages] of Object.entries(fieldErrors)) {
      const input = form.querySelector(selectorForName(field));
      if (!input) continue;
      input.setAttribute('aria-invalid', 'true');
      const note = document.createElement('small');
      note.className = 'placeai-field-error';
      note.dataset.field = field;
      note.setAttribute('role', 'alert');
      note.textContent = [...new Set(messages)].join(' ');
      const label = input.closest('label');
      if (label) label.appendChild(note);
      else input.insertAdjacentElement('afterend', note);
      applied += 1;
    }
    if (summaryNode) {
      summaryNode.textContent = error?.message || fallbackMessage(error?.status || 0);
      summaryNode.classList?.add('is-visible');
    }
    const firstInvalid = form.querySelector('[aria-invalid="true"]');
    if (firstInvalid && typeof firstInvalid.focus === 'function') firstInvalid.focus({preventScroll: true});
    return applied;
  }

  window.PlaceAIApiErrors = Object.freeze({
    PlaceAIApiError,
    normalize,
    createError,
    fromResponse,
    clearForm,
    applyToForm,
    fieldLabel,
    strongPasswordMessage,
    enhancePasswordPolicies,
    enhanceFormContracts,
  });

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', installClientContracts, {once: true});
  } else {
    installClientContracts();
  }
})();

if (window.location.pathname === '/mock-interview' && !window.__placeAIAssessmentAudioLoader) {
  window.__placeAIAssessmentAudioLoader = true;
  const script = document.createElement('script');
  script.src = '/static/assessment-audio-enhancements.js?v=20261007-voice1';
  script.async = false;
  document.head.appendChild(script);
}
