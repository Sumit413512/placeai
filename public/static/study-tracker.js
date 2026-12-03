/* Date-based private study tracker. Activity is server-derived; tasks are student-authored. */
(() => {
  'use strict';
  const months = ['January','February','March','April','May','June','July','August','September','October','November','December'];
  const statusText = {
    active: 'PlaceAI activity recorded', inactive: 'No PlaceAI activity recorded',
    untracked: 'Activity was not tracked', future: 'Future date', 'today-empty': 'Today · no activity yet'
  };
  const dialogTitles = {choices: 'Choose an option', tasks: 'To-do Tasks', activity: 'PlaceAI Activity'};
  const dateLabel = value => new Intl.DateTimeFormat(undefined, {
    weekday: 'long', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'
  }).format(new Date(value + 'T12:00:00Z'));
  const duration = seconds => {
    const total = Math.max(0, Number(seconds) || 0);
    if (!total) return '';
    const minutes = Math.floor(total / 60), remainder = total % 60;
    return minutes ? `${minutes} min${remainder ? ` ${remainder} sec` : ''} active` : `${remainder} sec active`;
  };

  async function render(ctx) {
    const e = value => ctx.esc(String(value ?? ''));
    ctx.setPage('Study tracker');
    ctx.setContextAction();
    document.querySelector('#app-content').innerHTML = `<div id="study-tracker">
      <div id="study-minimized" hidden>
        <button type="button" data-study-action="restore"></button>
        <button type="button" class="study-window-control" data-study-action="close" aria-label="Close minimized dialog">×</button>
      </div>
      <div id="study-calendar-view"><p role="status">Loading your study calendar…</p></div>
      <p id="study-status" role="status"></p>
      <dialog id="study-day-dialog" aria-labelledby="study-dialog-title" aria-describedby="study-dialog-date">
        <header class="study-dialog-header">
          <div><h2 id="study-dialog-title" tabindex="-1"></h2><p id="study-dialog-date"></p></div>
          <div class="study-window-actions">
            <button type="button" class="study-window-control" data-study-action="minimize" aria-label="Minimize dialog" title="Minimize" hidden>−</button>
            <button type="button" class="study-window-control" data-study-action="close" aria-label="Close dialog" title="Close">×</button>
          </div>
        </header>
        <div id="study-dialog-body"></div>
      </dialog>
    </div>`;

    const root = document.querySelector('#study-tracker');
    const calendarView = root.querySelector('#study-calendar-view');
    const monthStatus = root.querySelector('#study-status');
    const dialog = root.querySelector('#study-day-dialog');
    const title = dialog.querySelector('#study-dialog-title');
    const dialogBody = dialog.querySelector('#study-dialog-body');
    const minimized = root.querySelector('#study-minimized');
    const restoreButton = minimized.querySelector('[data-study-action="restore"]');
    let calendar, monthRequest = 0, currentDay;
    const isCurrent = day => root.isConnected && currentDay === day;

    function yearOptions() {
      const values = [];
      for (let year = calendar.min_year; year <= calendar.max_year; year++) values.push(year);
      return values.map(year => `<option value="${year}" ${year === calendar.year ? 'selected' : ''}>${year}</option>`).join('');
    }

    function calendarMarkup() {
      const firstWeekday = new Date(Date.UTC(calendar.year, calendar.month - 1, 1)).getUTCDay();
      const blanks = Array.from({length:firstWeekday}, () => '<li class="study-calendar-blank" aria-hidden="true"></li>').join('');
      const days = calendar.days.map(item => {
        const number = Number(item.date.slice(-2));
        const selected = item.date === currentDay?.date;
        const label = `${dateLabel(item.date)} · ${statusText[item.status]}`;
        return `<li><button type="button" class="study-calendar-day is-${e(item.status)} ${selected ? 'is-selected' : ''}"
          data-study-day="${e(item.date)}" aria-pressed="${selected}" aria-haspopup="dialog" aria-label="${e(label)}">
          <span class="study-calendar-number">${number}</span><span class="study-calendar-dot" aria-hidden="true"></span>
          </button></li>`;
      }).join('');
      return `<section class="panel study-calendar-panel" aria-labelledby="study-calendar-title">
        <header class="study-calendar-header"><div>
          <h1 id="study-calendar-title">Study Tracker</h1>
          <p>Select a date to get started.</p></div>
          <div class="study-calendar-controls">
            <label><span>Month</span><select id="study-month">${months.map((name,index) => `<option value="${index+1}" ${index+1 === calendar.month ? 'selected' : ''}>${name}</option>`).join('')}</select></label>
            <label><span>Year</span><select id="study-year">${yearOptions()}</select></label>
          </div></header>
        <div class="study-calendar-key" aria-label="Calendar status key">
          <span><i class="is-active" aria-hidden="true"></i>Activity recorded</span>
        </div>
        <ol class="study-weekdays" aria-hidden="true"><li>Sun</li><li>Mon</li><li>Tue</li><li>Wed</li><li>Thu</li><li>Fri</li><li>Sat</li></ol>
        <ol class="study-calendar" aria-label="${e(months[calendar.month-1])} ${calendar.year}">${blanks}${days}</ol>
      </section>`;
    }

    function taskMarkup(task) {
      return `<li data-task="${e(task.id)}">
        <label><input type="checkbox" data-study-task-toggle ${task.completed ? 'checked' : ''}>
          <span class="${task.completed ? 'is-complete' : ''}">${e(task.title)}</span></label>
        <button type="button" class="study-task-delete" data-study-task-delete aria-label="Delete task: ${e(task.title)}">Delete</button>
      </li>`;
    }

    function todoMarkup(tasks) {
      return `<section class="study-todo" aria-label="Tasks for the selected date">
        <form id="study-task-form"><label for="study-task-title">Add a task</label>
          <div><input id="study-task-title" name="title" maxlength="240" required autocomplete="off" placeholder="What do you want to get done?">
          <button class="button button-primary" type="submit">Save task</button></div></form>
        <p class="study-empty" ${tasks.length ? 'hidden' : ''}>No tasks saved for this date.</p>
        <ul class="study-task-list">${tasks.map(taskMarkup).join('')}</ul>
        <p class="study-task-status" role="status"></p>
      </section>`;
    }

    function activityMarkup(detail) {
      let content;
      if (detail.activities.length) {
        content = `<ul class="study-activity-list">${detail.activities.map(item => `<li><span class="study-activity-icon" data-kind="${e(item.kind)}" aria-hidden="true"></span>
          <div><strong>${e(item.title)}</strong>${item.detail ? `<span>${e(item.detail)}</span>` : ''}
          ${item.captured_at ? `<time datetime="${e(item.captured_at)}">${e(new Intl.DateTimeFormat(undefined,{hour:'numeric',minute:'2-digit',timeZone:detail.timezone}).format(new Date(item.captured_at)))}</time>` : '<small>Daily aggregate</small>'}</div>
          ${item.active_seconds ? `<b>${e(duration(item.active_seconds))}</b>` : ''}</li>`).join('')}</ul>`;
      } else if (!detail.activity_available) {
        content = `<p class="study-empty">${detail.date > detail.today ? 'This is a future date. Activity will appear here when recorded.' : 'Activity tracking was not available for this date.'}</p>`;
      } else {
        content = '<p class="study-empty">No PlaceAI learning activity was recorded for this date.</p>';
      }
      return `<section class="study-placeai-activity" aria-label="Recorded activity">${content}</section>`;
    }

    function markSelectedDate() {
      calendarView.querySelectorAll('[data-study-day]').forEach(button => {
        const selected = button.dataset.studyDay === currentDay?.date;
        button.classList.toggle('is-selected', selected);
        button.setAttribute('aria-pressed', String(selected));
      });
    }

    function focusCalendar() {
      const date = currentDay?.date;
      const target = (date && calendarView.querySelector(`[data-study-day="${CSS.escape(date)}"]`))
        || calendarView.querySelector('#study-month');
      target?.focus({preventScroll:true});
    }

    function dismissDialog() {
      if (!currentDay) return;
      if (dialog.open) dialog.close();
      focusCalendar();
      currentDay = undefined;
      minimized.hidden = true;
      dialogBody.replaceChildren();
      markSelectedDate();
    }

    function openChoices(date) {
      currentDay = {date, panel:'choices'};
      minimized.hidden = true;
      markSelectedDate();
      title.textContent = dialogTitles.choices;
      dialog.querySelector('#study-dialog-date').textContent = dateLabel(date);
      dialog.querySelector('[data-study-action="minimize"]').hidden = true;
      dialogBody.innerHTML = `<div class="study-dialog-choices">
        <button type="button" data-study-action="tasks">To-do Tasks <span aria-hidden="true">›</span></button>
        <button type="button" data-study-action="activity">PlaceAI Activity <span aria-hidden="true">›</span></button>
      </div>`;
      dialog.showModal();
      dialogBody.querySelector('button').focus({preventScroll:true});
    }

    async function openPanel(day, panel) {
      day.panel = panel;
      title.textContent = dialogTitles[panel];
      dialog.querySelector('[data-study-action="minimize"]').hidden = false;
      dialogBody.innerHTML = '<p role="status">Loading…</p>';
      title.focus({preventScroll:true});
      try {
        const detail = await ctx.api(`/study-tracker/days/${encodeURIComponent(day.date)}`);
        if (!isCurrent(day)) return;
        dialogBody.innerHTML = panel === 'tasks' ? todoMarkup(detail.tasks) : activityMarkup(detail);
      } catch (error) {
        if (isCurrent(day)) dialogBody.innerHTML = `<p role="alert">${e(error.message)}</p>
          <button type="button" class="button button-secondary" data-study-action="retry">Try again</button>`;
      }
    }

    async function loadMonth(year, month, control = '') {
      const request = ++monthRequest;
      monthStatus.textContent = '';
      try {
        const result = await ctx.api(`/study-tracker/calendar?year=${year}&month=${month}`);
        if (!root.isConnected || request !== monthRequest) return;
        const restoreFocus = document.activeElement?.id === control;
        calendar = result;
        calendarView.innerHTML = calendarMarkup();
        if (restoreFocus) root.querySelector(`#${control}`)?.focus({preventScroll:true});
      } catch (error) {
        if (!root.isConnected || request !== monthRequest) return;
        if (calendar) {
          root.querySelector('#study-month').value = calendar.month;
          root.querySelector('#study-year').value = calendar.year;
        } else calendarView.replaceChildren();
        monthStatus.textContent = error.message;
      }
    }

    function setTaskStatus(message) {
      dialogBody.querySelector('.study-task-status').textContent = message;
    }

    root.addEventListener('change', async event => {
      const control = event.target;
      if (control.matches('#study-month,#study-year')) {
        await loadMonth(Number(root.querySelector('#study-year').value), Number(root.querySelector('#study-month').value), control.id);
      } else if (control.matches('[data-study-task-toggle]')) {
        const day = currentDay;
        const row = control.closest('[data-task]');
        const checked = control.checked;
        control.disabled = true;
        row.querySelector('[data-study-task-delete]').disabled = true;
        try {
          const task = await ctx.api(`/study-tracker/tasks/${encodeURIComponent(row.dataset.task)}`, {
            method:'PATCH', body:JSON.stringify({completed:checked})
          });
          control.checked = task.completed;
          row.querySelector('label span').classList.toggle('is-complete', task.completed);
        } catch (error) {
          control.checked = !checked;
          if (isCurrent(day)) setTaskStatus(error.message);
        } finally {
          control.disabled = false;
          row.querySelector('[data-study-task-delete]').disabled = false;
        }
      }
    });

    root.addEventListener('submit', async event => {
      if (event.target.id !== 'study-task-form') return;
      event.preventDefault();
      const day = currentDay, form = event.target, button = form.querySelector('button');
      const input = form.elements.title;
      const taskTitle = input.value.trim();
      if (!taskTitle) {
        setTaskStatus('Enter a task first.');
        input.focus();
        return;
      }
      input.readOnly = true;
      button.disabled = true;
      try {
        const task = await ctx.api('/study-tracker/tasks', {method:'POST', body:JSON.stringify({day:day.date,title:taskTitle})});
        if (!isCurrent(day)) return;
        dialogBody.querySelector('.study-task-list').insertAdjacentHTML('beforeend', taskMarkup(task));
        dialogBody.querySelector('.study-empty').hidden = true;
        form.reset();
        setTaskStatus('Task saved.');
        if (dialog.open) input.focus({preventScroll:true});
      } catch (error) {
        if (isCurrent(day)) setTaskStatus(error.message);
      } finally {
        input.readOnly = false;
        button.disabled = false;
      }
    });

    root.addEventListener('click', async event => {
      const button = event.target.closest('button');
      if (!button || button.disabled) return;
      if (button.dataset.studyDay) {
        openChoices(button.dataset.studyDay);
        return;
      }
      const day = currentDay;
      if (!day) return;
      const action = button.dataset.studyAction;
      if (action === 'tasks' || action === 'activity') await openPanel(day, action);
      else if (action === 'retry') await openPanel(day, day.panel);
      else if (action === 'close') dismissDialog();
      else if (action === 'minimize') {
        dialog.close();
        restoreButton.textContent = `Resume ${dialogTitles[day.panel]} · ${dateLabel(day.date)}`;
        minimized.hidden = false;
        restoreButton.focus({preventScroll:true});
      } else if (action === 'restore') {
        minimized.hidden = true;
        dialog.showModal();
        title.focus({preventScroll:true});
      } else if (button.matches('[data-study-task-delete]')) {
        const row = button.closest('[data-task]');
        const checkbox = row.querySelector('input');
        button.disabled = checkbox.disabled = true;
        try {
          await ctx.api(`/study-tracker/tasks/${encodeURIComponent(row.dataset.task)}`, {method:'DELETE'});
          if (!isCurrent(day)) return;
          const next = row.nextElementSibling || row.previousElementSibling;
          row.remove();
          dialogBody.querySelector('.study-empty').hidden = Boolean(next);
          setTaskStatus('Task deleted.');
          if (dialog.open) (next?.querySelector('button') || root.querySelector('#study-task-title')).focus({preventScroll:true});
        } catch (error) {
          if (isCurrent(day)) setTaskStatus(error.message);
        } finally {
          button.disabled = checkbox.disabled = false;
        }
      }
    });

    dialog.addEventListener('cancel', event => {
      event.preventDefault();
      dismissDialog();
    });

    const now = new Date();
    await loadMonth(now.getFullYear(), now.getMonth() + 1);
    if (root.isConnected && calendar) {
      const [year, month] = calendar.today.split('-').map(Number);
      if (year !== calendar.year || month !== calendar.month) await loadMonth(year, month);
    }
  }

  function register() { return window.PlaceAIStudentViews?.register('study-tracker', render); }
  if (!register()) window.addEventListener('placeai:student-views-ready', register, {once:true});
})();
