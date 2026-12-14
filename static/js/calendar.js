(() => {
  const inputs = document.querySelectorAll('input[data-calendar]');
  if (!inputs.length || typeof HTMLElement.prototype.showPopover !== 'function') return;

  const today = document.body.dataset.calendarToday;
  const weekdays = ['T2', 'T3', 'T4', 'T5', 'T6', 'T7', 'CN'];
  const panel = document.createElement('div');
  panel.id = 'zone-calendar-panel';
  panel.className = 'zone-calendar-panel';
  panel.setAttribute('popover', 'auto');
  panel.setAttribute('role', 'dialog');
  panel.setAttribute('aria-labelledby', 'zone-calendar-heading');
  panel.innerHTML = `
    <div class="zone-calendar-panel__header">
      <button type="button" class="zone-calendar-panel__arrow" data-step="-1"><i class="fas fa-chevron-left" aria-hidden="true"></i></button>
      <button type="button" class="zone-calendar-panel__heading" id="zone-calendar-heading" aria-live="polite"></button>
      <button type="button" class="zone-calendar-panel__arrow" data-step="1"><i class="fas fa-chevron-right" aria-hidden="true"></i></button>
    </div>
    <div class="zone-calendar-panel__weekdays" aria-hidden="true"></div>
    <div class="zone-calendar-panel__options" role="group" aria-labelledby="zone-calendar-heading"></div>
    <div class="zone-calendar-panel__footer">
      <button type="button" data-action="clear">Xóa lựa chọn</button>
      <button type="button" data-action="today"></button>
    </div>`;

  const heading = panel.querySelector('.zone-calendar-panel__heading');
  const weekdayRow = panel.querySelector('.zone-calendar-panel__weekdays');
  const options = panel.querySelector('.zone-calendar-panel__options');
  const previous = panel.querySelector('[data-step="-1"]');
  const next = panel.querySelector('[data-step="1"]');
  const clearButton = panel.querySelector('[data-action="clear"]');
  const todayButton = panel.querySelector('[data-action="today"]');
  for (const weekday of weekdays) {
    const label = document.createElement('span');
    label.textContent = weekday;
    weekdayRow.append(label);
  }

  let active;
  let year;
  let month;
  let monthsVisible;

  function monthValue(calendarYear, calendarMonth) {
    return `${String(calendarYear).padStart(4, '0')}-${String(calendarMonth).padStart(2, '0')}`;
  }

  function dateAt(calendarYear, calendarMonth, day) {
    const date = new Date(0);
    date.setUTCFullYear(calendarYear, calendarMonth - 1, day);
    return date;
  }

  function displayValue(value) {
    const [valueYear, valueMonth, day] = value.split('-');
    return day ? `${day}/${valueMonth}/${valueYear}` : `Tháng ${Number(valueMonth)}/${valueYear}`;
  }

  function inRange(value, min, max) {
    return (!min || value >= min) && (!max || value <= max);
  }

  function monthInRange(calendarYear, calendarMonth) {
    const { min, max } = active.input;
    return calendarYear >= 1 && calendarYear <= 9999 &&
      inRange(monthValue(calendarYear, calendarMonth), min.slice(0, 7), max.slice(0, 7));
  }

  function adjacentMonth(step) {
    const date = dateAt(year, month + step, 1);
    return [date.getUTCFullYear(), date.getUTCMonth() + 1];
  }

  function yearInRange(calendarYear) {
    const { min, max } = active.input;
    return calendarYear >= 1 && calendarYear <= 9999 &&
      inRange(String(calendarYear).padStart(4, '0'), min.slice(0, 4), max.slice(0, 4));
  }

  function render() {
    const { input, isMonth } = active;
    heading.textContent = monthsVisible ? `Năm ${year}` : `Tháng ${month}, ${year}`;
    heading.disabled = monthsVisible;
    if (monthsVisible) heading.removeAttribute('aria-label');
    else heading.setAttribute('aria-label', `${heading.textContent}. Chọn tháng và năm`);
    previous.setAttribute('aria-label', monthsVisible ? 'Năm trước' : 'Tháng trước');
    next.setAttribute('aria-label', monthsVisible ? 'Năm sau' : 'Tháng sau');
    previous.disabled = monthsVisible ? !yearInRange(year - 1) : !monthInRange(...adjacentMonth(-1));
    next.disabled = monthsVisible ? !yearInRange(year + 1) : !monthInRange(...adjacentMonth(1));
    weekdayRow.hidden = monthsVisible;
    options.classList.toggle('zone-calendar-panel__options--months', monthsVisible);
    options.replaceChildren();

    const count = monthsVisible ? 12 : dateAt(year, month + 1, 0).getUTCDate();
    const offset = monthsVisible ? 0 : (dateAt(year, month, 1).getUTCDay() + 6) % 7;
    const currentValue = monthsVisible ? today.slice(0, 7) : today;
    const selectedValue = monthsVisible ? input.value.slice(0, 7) : input.value;
    for (let number = 1; number <= count; number++) {
      const choice = document.createElement('button');
      const value = monthsVisible ? monthValue(year, number) : `${monthValue(year, month)}-${String(number).padStart(2, '0')}`;
      choice.type = 'button';
      choice.dataset.value = value;
      choice.tabIndex = -1;
      choice.textContent = monthsVisible ? `Tháng ${number}` : number;
      choice.setAttribute('aria-label', displayValue(value));
      choice.setAttribute('aria-pressed', String(value === selectedValue));
      if (value === currentValue) choice.setAttribute('aria-current', monthsVisible ? 'true' : 'date');
      choice.disabled = monthsVisible ? !monthInRange(year, number) : !inRange(value, input.min, input.max);
      if (number === 1 && offset) choice.style.gridColumnStart = offset + 1;
      options.append(choice);
    }
    const focusChoice = options.querySelector('[aria-pressed="true"]:enabled') ||
      options.querySelector('[aria-current]:enabled') || options.querySelector('button:enabled');
    if (focusChoice) focusChoice.tabIndex = 0;

    const shortcut = isMonth ? today.slice(0, 7) : today;
    todayButton.textContent = isMonth ? 'Tháng này' : 'Hôm nay';
    todayButton.disabled = !inRange(shortcut, input.min, input.max);
    clearButton.hidden = input.required;
    clearButton.disabled = !input.value;
  }

  function positionPanel() {
    if (!panel.matches(':popover-open')) return;
    const anchor = active.trigger.getBoundingClientRect();
    const viewportWidth = document.documentElement.clientWidth;
    const viewportHeight = document.documentElement.clientHeight;
    if (anchor.bottom <= 0 || anchor.top >= viewportHeight || !anchor.width) {
      panel.hidePopover();
      return;
    }
    const gap = 8;
    const left = Math.max(gap, Math.min(anchor.left, viewportWidth - panel.offsetWidth - gap));
    const below = viewportHeight - anchor.bottom - gap;
    const above = anchor.top - gap;
    const top = below < panel.offsetHeight && above > below ? anchor.top - panel.offsetHeight - gap : anchor.bottom + gap;
    panel.style.left = `${left}px`;
    panel.style.top = `${Math.max(gap, Math.min(top, viewportHeight - panel.offsetHeight - gap))}px`;
  }

  function sync(field) {
    const label = field.input.labels[0]?.textContent.trim() || field.placeholder;
    const value = field.input.value ? displayValue(field.input.value) : field.placeholder;
    field.trigger.querySelector('span').textContent = value;
    field.trigger.setAttribute('aria-label', `${label}. ${value}`);
    field.trigger.classList.toggle('zone-calendar__trigger--empty', !field.input.value);
  }

  function commit(value) {
    const { input, trigger } = active;
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
    panel.hidePopover();
    trigger.focus();
  }

  function open(field) {
    const isOpen = panel.matches(':popover-open');
    if (isOpen) panel.hidePopover();
    if (isOpen && active === field) return;
    active?.trigger.setAttribute('aria-expanded', 'false');
    active = field;
    const { input, isMonth, wrapper, trigger } = active;
    const initial = input.value || today;
    const start = input.min && initial < input.min ? input.min : input.max && initial > input.max ? input.max : initial;
    [year, month] = start.split('-').map(Number);
    monthsVisible = isMonth;
    wrapper.append(panel);
    render();
    panel.showPopover();
    trigger.setAttribute('aria-expanded', 'true');
    positionPanel();
    (options.querySelector('[tabindex="0"]') || todayButton).focus({ preventScroll: true });
  }

  for (const input of inputs) {
    const isMonth = input.type === 'month';
    const wrapper = document.createElement('div');
    wrapper.className = 'zone-calendar';
    input.before(wrapper);
    wrapper.append(input);

    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = `zone-calendar__trigger ${input.classList.contains('form-control-sm') ? 'zone-calendar__trigger--small' : ''}`;
    trigger.setAttribute('aria-haspopup', 'dialog');
    trigger.setAttribute('aria-controls', panel.id);
    trigger.setAttribute('aria-expanded', 'false');
    trigger.setAttribute('popovertarget', panel.id);
    trigger.innerHTML = '<i class="far fa-calendar" aria-hidden="true"></i><span></span><i class="fas fa-chevron-down" aria-hidden="true"></i>';

    const error = document.createElement('small');
    error.id = `${input.id}-calendar-error`;
    error.className = 'zone-calendar__error';
    error.hidden = true;
    trigger.setAttribute('aria-describedby', error.id);
    wrapper.append(trigger, error);
    const field = { input, trigger, wrapper, isMonth, placeholder: isMonth ? 'Chọn tháng' : 'Chọn ngày' };
    sync(field);

    trigger.addEventListener('click', (event) => {
      event.preventDefault();
      open(field);
    });
    for (const label of input.labels) {
      label.addEventListener('click', (event) => {
        event.preventDefault();
        trigger.focus();
      });
    }
    input.addEventListener('input', () => {
      sync(field);
      error.hidden = true;
      trigger.removeAttribute('aria-invalid');
    });
    input.addEventListener('invalid', (event) => {
      event.preventDefault();
      error.textContent = input.validity.valueMissing ? `Vui lòng ${field.placeholder.toLowerCase()}.` : 'Giá trị nằm ngoài khoảng cho phép.';
      error.hidden = false;
      trigger.setAttribute('aria-invalid', 'true');
      trigger.focus();
    });
    input.form.addEventListener('reset', () => requestAnimationFrame(() => input.dispatchEvent(new Event('input'))));
  }

  heading.addEventListener('click', () => {
    monthsVisible = true;
    render();
    positionPanel();
    options.querySelector('[tabindex="0"]')?.focus();
  });

  panel.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    const { step, value, action } = button.dataset;
    if (step) {
      if (monthsVisible) year += Number(step);
      else [year, month] = adjacentMonth(Number(step));
      render();
      positionPanel();
      if (button.disabled) options.querySelector('[tabindex="0"]')?.focus();
    } else if (value) {
      if (monthsVisible && !active.isMonth) {
        [year, month] = value.split('-').map(Number);
        monthsVisible = false;
        render();
        positionPanel();
        options.querySelector('[tabindex="0"]')?.focus();
      } else commit(value);
    } else if (action === 'today') commit(active.isMonth ? today.slice(0, 7) : today);
    else if (action === 'clear') commit('');
  });

  panel.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      event.preventDefault();
      panel.hidePopover();
      active.trigger.focus();
      return;
    }
    const columns = monthsVisible ? 3 : 7;
    const steps = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -columns, ArrowDown: columns };
    const button = event.target.closest('[data-value]');
    const step = steps[event.key];
    if (!button || !step) return;
    event.preventDefault();
    const choices = [...options.children];
    let index = choices.indexOf(button) + step;
    while (choices[index]?.disabled) index += step;
    if (choices[index]) choices[index].focus();
  });

  options.addEventListener('focusin', (event) => {
    options.querySelector('[tabindex="0"]')?.setAttribute('tabindex', '-1');
    event.target.tabIndex = 0;
  });

  panel.addEventListener('toggle', () => {
    if (!panel.matches(':popover-open')) active.trigger.setAttribute('aria-expanded', 'false');
  });
  window.addEventListener('resize', positionPanel);
  document.addEventListener('scroll', positionPanel, true);
})();
