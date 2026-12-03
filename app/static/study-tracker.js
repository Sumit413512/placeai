/* Date-based private study tracker. Activity is server-derived; tasks are student-authored. */
(() => {
  'use strict';
  let ctx, epoch = 0, calendar, detail;
  let selectedDate = '';
  const view = { year: 0, month: 0 };
  const months = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const statusText = {
    active: 'PlaceAI activity recorded', inactive: 'No PlaceAI activity recorded',
    untracked: 'Activity was not tracked', future: 'Future date', 'today-empty': 'Today · no activity yet'
  };
  const e = value => ctx.esc(String(value ?? ''));
  const active = token => token === epoch && ctx?.state.view === 'study-tracker' && document.querySelector('#study-tracker');
  const dateLabel = value => new Intl.DateTimeFormat(undefined, {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'
  }).format(new Date(value + 'T12:00:00Z'));
  const duration = seconds => {
    const total = Math.max(0, Number(seconds) || 0);
    if (!total) return '';
    const minutes = Math.floor(total / 60), remainder = total % 60;
    return minutes ? `${minutes} min${remainder ? ` ${remainder} sec` : ''} active` : `${remainder} sec active`;
  };

  function yearOptions() {
    const values = [];
    for (let year = calendar.min_year; year <= calendar.max_year; year++) values.push(year);
    return values.map(year => `<option value="${year}" ${year === view.year ? 'selected' : ''}>${year}</option>`).join('');
  }

  function calendarMarkup() {
    const firstWeekday = new Date(Date.UTC(view.year, view.month - 1, 1)).getUTCDay();
    const blanks = Array.from({length:firstWeekday}, () => '<li class="study-calendar-blank" aria-hidden="true"></li>').join('');
    const days = calendar.days.map(item => {
      const number = Number(item.date.slice(-2));
      const selected = item.date === selectedDate;
      const label = `${dateLabel(item.date)} · ${statusText[item.status]}`;
      return `<li><button type="button" class="study-calendar-day is-${e(item.status)} ${selected ? 'is-selected' : ''}"
        data-study-day="${e(item.date)}" aria-pressed="${selected}" aria-label="${e(label)}">
        <span class="study-calendar-number">${number}</span><span class="study-calendar-dot" aria-hidden="true"></span>
        <span class="sr-only">${e(statusText[item.status])}</span></button></li>`;
    }).join('');
    return `<section class="panel study-calendar-panel" aria-labelledby="study-calendar-title">
      <header class="study-calendar-header"><div><span class="study-date-kicker">STUDY TRACKER</span>
        <h2 id="study-calendar-title">Your learning calendar</h2>
        <p>Choose a date to plan tasks and review recorded PlaceAI activity.</p></div>
        <div class="study-calendar-controls">
          <label><span>Month</span><select id="study-month">${months.map((name,index) => `<option value="${index+1}" ${index+1 === view.month ? 'selected' : ''}>${name}</option>`).join('')}</select></label>
          <label><span>Year</span><select id="study-year">${yearOptions()}</select></label>
        </div></header>
      <div class="study-calendar-key" aria-label="Calendar status key">
        <span><i class="is-active" aria-hidden="true"></i>Activity</span><span><i class="is-inactive" aria-hidden="true"></i>No activity</span>
        <span><i class="is-untracked" aria-hidden="true"></i>Untracked</span><span><i class="is-future" aria-hidden="true"></i>Future</span>
      </div>
      <ol class="study-weekdays" aria-hidden="true"><li>Sun</li><li>Mon</li><li>Tue</li><li>Wed</li><li>Thu</li><li>Fri</li><li>Sat</li></ol>
      <ol class="study-calendar" aria-label="${e(months[view.month-1])} ${view.year}">${blanks}${days}</ol>
      <p class="study-calendar-basis">Times and dates use ${e(calendar.timezone)}. ${e(calendar.status_basis)}</p>
    </section>`;
  }

  function todoMarkup() {
    const items = detail.tasks.length ? `<ul class="study-task-list">${detail.tasks.map(task => `<li data-task="${e(task.id)}">
      <label><input type="checkbox" data-study-task-toggle="${e(task.id)}" ${task.completed ? 'checked' : ''}>
        <span class="${task.completed ? 'is-complete' : ''}">${e(task.title)}</span></label>
      <button type="button" class="study-task-delete" data-study-task-delete="${e(task.id)}" aria-label="Delete task: ${e(task.title)}">Delete</button>
    </li>`).join('')}</ul>` : '<p class="study-empty">No tasks saved for this date.</p>';
    return `<section class="panel study-date-section study-todo" aria-labelledby="study-todo-title">
      <div class="study-section-heading"><div><span class="study-date-kicker">${e(dateLabel(selectedDate))}</span><h2 id="study-todo-title" tabindex="-1">To-do</h2></div></div>
      ${items}
      <form id="study-task-form"><label for="study-task-title">Add a task for this date</label>
        <div><input id="study-task-title" name="title" maxlength="240" required autocomplete="off" placeholder="What do you want to get done?">
        <button class="button button-primary" type="submit">Save task</button></div><p role="status"></p></form>
    </section>`;
  }

  function activityMarkup() {
    const total = detail.activities.reduce((sum,item) => sum + (Number(item.active_seconds) || 0), 0);
    let content;
    if (detail.activities.length) {
      content = `<ul class="study-activity-list">${detail.activities.map(item => `<li><span class="study-activity-icon" data-kind="${e(item.kind)}" aria-hidden="true"></span>
        <div><strong>${e(item.title)}</strong>${item.detail ? `<span>${e(item.detail)}</span>` : ''}
        ${item.captured_at ? `<time datetime="${e(item.captured_at)}">${e(new Intl.DateTimeFormat(undefined,{hour:'numeric',minute:'2-digit',timeZone:detail.timezone}).format(new Date(item.captured_at)))}</time>` : '<small>Daily aggregate</small>'}</div>
        ${item.active_seconds ? `<b>${e(duration(item.active_seconds))}</b>` : ''}</li>`).join('')}</ul>`;
    } else if (!detail.activity_available) {
      content = `<p class="study-empty">${selectedDate > detail.today ? 'This is a future date. PlaceAI activity will appear after it happens.' : 'Activity tracking was not available for this date.'}</p>`;
    } else {
      content = '<p class="study-empty">No PlaceAI learning activity was recorded for this date.</p>';
    }
    return `<section class="panel study-date-section study-placeai-activity" aria-labelledby="study-activity-title">
      <div class="study-section-heading"><div><span class="study-date-kicker">RECORDED LEARNING</span><h2 id="study-activity-title">PlaceAI Activity</h2></div>
        <strong class="study-active-total">${total ? e(duration(total)) : 'No active time'}</strong></div>
      ${content}<p class="study-activity-basis">${e(detail.activity_basis)}</p>
    </section>`;
  }

  function renderPage() {
    document.querySelector('#study-tracker').innerHTML = `${calendarMarkup()}<div id="study-selected-date" class="study-selected-date" aria-live="polite">${todoMarkup()}${activityMarkup()}</div><p id="study-status" role="status" aria-live="polite"></p>`;
  }

  async function loadDay(date, token, focus = false) {
    detail = await ctx.api(`/study-tracker/days/${encodeURIComponent(date)}`);
    if (!active(token) || date !== selectedDate) return;
    const region = document.querySelector('#study-selected-date');
    if (region) region.innerHTML = todoMarkup() + activityMarkup();
    document.querySelectorAll('[data-study-day]').forEach(button => {
      const chosen = button.dataset.studyDay === selectedDate;
      button.classList.toggle('is-selected', chosen); button.setAttribute('aria-pressed', String(chosen));
    });
    if (focus) document.querySelector('#study-todo-title')?.focus({preventScroll:true});
  }

  async function loadMonth(token, preferred = '') {
    calendar = await ctx.api(`/study-tracker/calendar?year=${view.year}&month=${view.month}`);
    if (!active(token)) return;
    selectedDate = calendar.days.some(item => item.date === preferred) ? preferred
      : calendar.days.some(item => item.date === calendar.today) ? calendar.today : calendar.days[0].date;
    detail = await ctx.api(`/study-tracker/days/${encodeURIComponent(selectedDate)}`);
    if (!active(token)) return;
    renderPage();
  }

  async function render(context) {
    ctx = context; const token = ++epoch;
    ctx.setPage('Study tracker'); ctx.setContextAction();
    const now = new Date(); view.year = now.getFullYear(); view.month = now.getMonth() + 1;
    document.querySelector('#app-content').innerHTML = '<section class="placeai-photo-hero placeai-study-photo" aria-label="Study Tracker"><div class="placeai-photo-heading"><h1>Study Tracker</h1><p>Plan your day. See what you actually studied.</p></div></section><div id="study-tracker"><p role="status">Loading your study calendar…</p></div>';
    try { await loadMonth(token); } catch (error) { if (active(token)) document.querySelector('#study-tracker').innerHTML = `<p role="alert">${e(error.message)}</p>`; }
  }

  function register() { return window.PlaceAIStudentViews?.register('study-tracker', render); }
  if (!register()) window.addEventListener('placeai:student-views-ready', register, {once:true});

  document.addEventListener('change', async event => {
    if (!active(epoch)) return;
    if (event.target.matches('#study-month,#study-year')) {
      view.month = Number(document.querySelector('#study-month').value);
      view.year = Number(document.querySelector('#study-year').value);
      const token = epoch;
      try { await loadMonth(token); } catch (error) { if (active(token)) document.querySelector('#study-status').textContent = error.message; }
      return;
    }
    if (event.target.matches('[data-study-task-toggle]')) {
      const checkbox = event.target; checkbox.disabled = true;
      try {
        await ctx.api(`/study-tracker/tasks/${encodeURIComponent(checkbox.dataset.studyTaskToggle)}`, {method:'PATCH', body:JSON.stringify({completed:checkbox.checked})});
        await loadDay(selectedDate, epoch);
      } catch (error) { checkbox.checked = !checkbox.checked; document.querySelector('#study-status').textContent = error.message; }
      finally { if (checkbox.isConnected) checkbox.disabled = false; }
    }
  });

  document.addEventListener('submit', async event => {
    if (!event.target.matches('#study-task-form') || !active(epoch)) return;
    event.preventDefault(); const form = event.target, button = form.querySelector('button'); button.disabled = true;
    try {
      const title = new FormData(form).get('title');
      await ctx.api('/study-tracker/tasks', {method:'POST', body:JSON.stringify({day:selectedDate,title})});
      await loadDay(selectedDate, epoch); document.querySelector('#study-status').textContent = 'Task saved.';
      document.querySelector('#study-task-title')?.focus();
    } catch (error) { form.querySelector('[role=status]').textContent = error.message; }
    finally { if (button.isConnected) button.disabled = false; }
  });

  document.addEventListener('click', async event => {
    const button = event.target.closest('[data-study-day],[data-study-task-delete]');
    if (!button || !active(epoch) || button.disabled) return;
    if (button.dataset.studyDay) {
      selectedDate = button.dataset.studyDay;
      try { await loadDay(selectedDate, epoch, true); } catch (error) { document.querySelector('#study-status').textContent = error.message; }
      return;
    }
    button.disabled = true;
    try {
      await ctx.api(`/study-tracker/tasks/${encodeURIComponent(button.dataset.studyTaskDelete)}`, {method:'DELETE'});
      await loadDay(selectedDate, epoch); document.querySelector('#study-status').textContent = 'Task deleted.';
    } catch (error) { document.querySelector('#study-status').textContent = error.message; }
    finally { if (button.isConnected) button.disabled = false; }
  });
})();
