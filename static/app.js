const API = '/api';

const CATEGORY_LABELS = {
  prep: { label: 'Prep', class: 'bg-amber-100 text-amber-900' },
  cook: { label: 'Cook', class: 'bg-orange-100 text-orange-900' },
  serve: { label: 'Serve', class: 'bg-emerald-100 text-emerald-900' },
  cleanup: { label: 'Cleanup', class: 'bg-slate-200 text-slate-800' },
};

const els = {
  list: document.getElementById('todo-list'),
  empty: document.getElementById('empty-state'),
  addForm: document.getElementById('add-form'),
  titleInput: document.getElementById('title-input'),
  notesInput: document.getElementById('notes-input'),
  categoryInput: document.getElementById('category-input'),
  progressLabel: document.getElementById('progress-label'),
  progressFill: document.getElementById('progress-fill'),
  errorBanner: document.getElementById('error-banner'),
  aiBadge: document.getElementById('ai-badge'),
  aiToggle: document.getElementById('ai-toggle'),
  aiPanel: document.getElementById('ai-panel'),
  aiChevron: document.getElementById('ai-chevron'),
  recipeText: document.getElementById('recipe-text'),
  dishNameInput: document.getElementById('dish-name-input'),
  replaceIncomplete: document.getElementById('replace-incomplete'),
  aiPreview: document.getElementById('ai-preview'),
  aiImport: document.getElementById('ai-import'),
  aiPreviewOut: document.getElementById('ai-preview-out'),
};

let todos = [];
let errorTimer = null;

function showError(message) {
  els.errorBanner.textContent = message;
  els.errorBanner.classList.remove('hidden');
  clearTimeout(errorTimer);
  errorTimer = setTimeout(() => els.errorBanner.classList.add('hidden'), 5000);
}
window.showAppError = showError;
window.showAppNotice = (message) => {
  els.errorBanner.textContent = message;
  els.errorBanner.classList.remove('hidden', 'bg-kitchen-terracottaDark');
  els.errorBanner.classList.add('bg-kitchen-sage');
  clearTimeout(errorTimer);
  errorTimer = setTimeout(() => {
    els.errorBanner.classList.add('hidden');
    els.errorBanner.classList.remove('bg-kitchen-sage');
    els.errorBanner.classList.add('bg-kitchen-terracottaDark');
  }, 5000);
};

async function request(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || res.statusText);
    throw new Error(detail);
  }
  return data;
}

function updateProgress() {
  const total = todos.length;
  const done = todos.filter((t) => t.completed).length;
  els.progressLabel.textContent = `${done} / ${total} done`;
  const pct = total ? Math.round((done / total) * 100) : 0;
  els.progressFill.style.width = `${pct}%`;
}

function renderTodo(todo, index) {
  const cat = CATEGORY_LABELS[todo.category] || CATEGORY_LABELS.prep;
  const li = document.createElement('li');
  li.className = `todo-enter group flex gap-3 items-start rounded-xl border border-kitchen-parchment bg-white/90 px-4 py-3 shadow-sm hover:shadow-md transition-shadow ${todo.completed ? 'opacity-60' : ''}`;
  li.style.animationDelay = `${Math.min(index * 40, 400)}ms`;
  li.dataset.id = String(todo.id);

  li.innerHTML = `
    <label class="flex items-start gap-3 flex-1 cursor-pointer min-w-0">
      <input type="checkbox" class="check-pop mt-1 h-5 w-5 rounded border-kitchen-parchment text-kitchen-terracotta focus:ring-kitchen-terracotta" ${todo.completed ? 'checked' : ''} data-action="toggle" />
      <span class="flex-1 min-w-0">
        <span class="block font-medium ${todo.completed ? 'line-through text-kitchen-muted' : 'text-kitchen-ink'}">${escapeHtml(todo.title)}</span>
        ${todo.notes ? `<span class="block text-sm text-kitchen-muted mt-0.5">${escapeHtml(todo.notes)}</span>` : ''}
        <span class="inline-block mt-2 text-xs font-medium px-2 py-0.5 rounded-full ${cat.class}">${cat.label}</span>
      </span>
    </label>
    <button type="button" class="opacity-0 group-hover:opacity-100 focus:opacity-100 text-kitchen-muted hover:text-kitchen-terracotta text-sm px-2 py-1 transition-opacity" data-action="delete" aria-label="Delete">✕</button>
  `;

  li.querySelector('[data-action="toggle"]').addEventListener('change', () => toggleTodo(todo.id));
  li.querySelector('[data-action="delete"]').addEventListener('click', () => deleteTodo(todo.id));
  return li;
}

function escapeHtml(str) {
  return str
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function renderList() {
  els.list.innerHTML = '';
  if (!todos.length) {
    els.empty.classList.remove('hidden');
    updateProgress();
    return;
  }
  els.empty.classList.add('hidden');
  todos.forEach((todo, i) => els.list.appendChild(renderTodo(todo, i)));
  updateProgress();
}

async function loadTodos() {
  todos = await request('/todos');
  renderList();
}
window.reloadKitchenTodos = loadTodos;

async function toggleTodo(id) {
  const todo = todos.find((t) => t.id === id);
  if (!todo) return;
  const updated = await request(`/todos/${id}`, {
    method: 'PATCH',
    body: JSON.stringify({ completed: !todo.completed }),
  });
  todos = todos.map((t) => (t.id === id ? updated : t));
  todos.sort((a, b) => {
    if (a.completed !== b.completed) return a.completed ? 1 : -1;
    return a.sort_order - b.sort_order || a.id - b.id;
  });
  renderList();
}

async function deleteTodo(id) {
  await request(`/todos/${id}`, { method: 'DELETE' });
  todos = todos.filter((t) => t.id !== id);
  renderList();
}

els.addForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const title = els.titleInput.value.trim();
  if (!title) return;
  try {
    const created = await request('/todos', {
      method: 'POST',
      body: JSON.stringify({
        title,
        notes: els.notesInput.value.trim(),
        category: els.categoryInput.value,
      }),
    });
    todos.push(created);
    todos.sort((a, b) => {
      if (a.completed !== b.completed) return a.completed ? 1 : -1;
      return a.sort_order - b.sort_order || a.id - b.id;
    });
    els.titleInput.value = '';
    els.notesInput.value = '';
    els.titleInput.focus();
    renderList();
  } catch (err) {
    showError(err.message);
  }
});

els.aiToggle.addEventListener('click', () => {
  const open = els.aiPanel.classList.toggle('hidden');
  els.aiChevron.style.transform = open ? '' : 'rotate(-180deg)';
});

async function loadAiStatus() {
  try {
    const status = await request('/ai/status');
    if (status.enabled) {
      els.aiBadge.textContent = `AI on · ${status.model}`;
      els.aiBadge.classList.add('text-kitchen-sage', 'bg-emerald-50');
    } else {
      els.aiBadge.textContent = 'AI off · line-by-line import fallback';
    }
  } catch {
    els.aiBadge.textContent = 'API unreachable';
  }
}

function recipePayload() {
  return {
    text: els.recipeText.value.trim(),
    dish_name: els.dishNameInput.value.trim() || null,
  };
}

els.aiPreview.addEventListener('click', async () => {
  const body = recipePayload();
  if (body.text.length < 3) {
    showError('Add at least a few characters of recipe text.');
    return;
  }
  try {
    els.aiPreview.disabled = true;
    const parsed = await request('/ai/parse', { method: 'POST', body: JSON.stringify(body) });
    els.aiPreviewOut.classList.remove('hidden');
    const lines = parsed.steps.map((s, i) => `${i + 1}. [${s.category}] ${s.title}${s.notes ? ` — ${s.notes}` : ''}`);
    els.aiPreviewOut.textContent = `${parsed.dish_name}\n\n${lines.join('\n')}`;
  } catch (err) {
    showError(err.message);
  } finally {
    els.aiPreview.disabled = false;
  }
});

els.aiImport.addEventListener('click', async () => {
  const body = {
    ...recipePayload(),
    replace_incomplete: els.replaceIncomplete.checked,
  };
  if (body.text.length < 3) {
    showError('Add recipe text before importing.');
    return;
  }
  try {
    els.aiImport.disabled = true;
    const imported = await request('/ai/import', { method: 'POST', body: JSON.stringify(body) });
    await loadTodos();
    if (imported.length) {
      els.dishNameInput.value = '';
      els.recipeText.value = '';
      els.aiPreviewOut.classList.add('hidden');
    }
  } catch (err) {
    showError(err.message);
  } finally {
    els.aiImport.disabled = false;
  }
});

loadAiStatus();
loadTodos().catch((err) => showError(err.message));
