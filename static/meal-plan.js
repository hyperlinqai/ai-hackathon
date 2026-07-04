(() => {
  const API = '/api/meal-plan';

  const BUDGET_STYLES = {
    comfortable: 'bg-emerald-50 border-emerald-200 text-emerald-900',
    within_budget: 'bg-kitchen-cream border-kitchen-sage/40 text-kitchen-ink',
    tight: 'bg-amber-50 border-amber-200 text-amber-950',
    over_budget: 'bg-red-50 border-red-200 text-red-950',
  };

  const els = {
    tabKitchen: document.getElementById('tab-kitchen'),
    tabMealPlan: document.getElementById('tab-meal-plan'),
    viewKitchen: document.getElementById('view-kitchen'),
    viewMealPlan: document.getElementById('view-meal-plan'),
    form: document.getElementById('meal-plan-form'),
    date: document.getElementById('mp-date'),
    household: document.getElementById('mp-household'),
    budget: document.getElementById('mp-budget'),
    diet: document.getElementById('mp-diet'),
    prefs: document.getElementById('mp-prefs'),
    pantry: document.getElementById('mp-pantry'),
    generate: document.getElementById('mp-generate'),
    loadLatest: document.getElementById('mp-load-latest'),
    results: document.getElementById('meal-plan-results'),
    title: document.getElementById('mp-title'),
    meta: document.getElementById('mp-meta'),
    budgetBadge: document.getElementById('mp-budget-badge'),
    mealsGrid: document.getElementById('mp-meals-grid'),
    grocery: document.getElementById('mp-grocery'),
    groceryTotal: document.getElementById('mp-grocery-total'),
    subs: document.getElementById('mp-subs'),
    budgetTips: document.getElementById('mp-budget-tips'),
    tips: document.getElementById('mp-tips'),
    save: document.getElementById('mp-save'),
    importKitchen: document.getElementById('mp-import-kitchen'),
  };

  let currentPlan = null;
  let lastRequest = null;

  function todayIso() {
    return new Date().toISOString().slice(0, 10);
  }

  els.date.value = todayIso();

  function showError(message) {
    if (typeof window.showAppError === 'function') window.showAppError(message);
    else alert(message);
  }

  function showNotice(message) {
    if (typeof window.showAppNotice === 'function') window.showAppNotice(message);
    else alert(message);
  }

  async function request(path, options = {}) {
    const res = await fetch(`${API}${path}`, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const detail = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail || res.statusText);
      throw new Error(detail);
    }
    return data;
  }

  function buildRequest() {
    return {
      plan_for_date: els.date.value || null,
      household_size: Number(els.household.value) || 2,
      daily_budget: Number(els.budget.value) || 25,
      dietary_notes: els.diet.value.trim(),
      preferences: els.prefs.value.trim(),
      pantry_staples: els.pantry.value.trim(),
      save: false,
    };
  }

  function escapeHtml(str) {
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

  function renderMealCard(label, meal, accent) {
    return `
      <article class="rounded-2xl border border-kitchen-parchment bg-white/90 p-4 ${accent}">
        <p class="text-xs font-semibold uppercase tracking-wide text-kitchen-muted">${escapeHtml(label)}</p>
        <h4 class="font-display text-lg font-semibold mt-1">${escapeHtml(meal.name)}</h4>
        <p class="text-sm text-kitchen-muted mt-2">${escapeHtml(meal.summary)}</p>
        <p class="mt-3 text-xs text-kitchen-muted">${meal.prep_minutes} min · ~$${meal.estimated_cost.toFixed(2)}</p>
      </article>`;
  }

  function renderPlan(plan) {
    currentPlan = plan;
    els.results.classList.remove('hidden');
    els.title.textContent = plan.title;
    els.meta.textContent = `${plan.plan_for_date} · ${plan.source === 'ai' ? 'AI plan' : 'Template plan'}`;

    const b = plan.budget;
    const style = BUDGET_STYLES[b.status] || BUDGET_STYLES.within_budget;
    els.budgetBadge.className = `rounded-xl px-4 py-3 text-sm max-w-xs border ${style}`;
    els.budgetBadge.innerHTML = `
      <p class="font-semibold capitalize">${b.status.replace('_', ' ')}</p>
      <p class="mt-1">${escapeHtml(b.summary)}</p>
      <p class="mt-2 text-xs opacity-80">Est. $${b.estimated_day_total.toFixed(2)} / $${b.daily_budget.toFixed(2)} budget</p>`;

    const m = plan.meals;
    els.mealsGrid.innerHTML = [
      renderMealCard('Breakfast', m.breakfast, 'border-t-4 border-t-amber-300'),
      renderMealCard('Lunch', m.lunch, 'border-t-4 border-t-orange-300'),
      renderMealCard('Dinner', m.dinner, 'border-t-4 border-t-kitchen-terracotta'),
    ].join('');

    els.grocery.innerHTML = plan.grocery_list
      .map(
        (g) => `
      <li class="flex flex-wrap justify-between gap-2 rounded-lg bg-kitchen-cream/40 px-3 py-2 text-sm">
        <span><strong>${escapeHtml(g.item)}</strong> <span class="text-kitchen-muted">${escapeHtml(g.quantity)}</span></span>
        <span class="text-kitchen-muted">${escapeHtml(g.aisle)} · $${g.estimated_cost.toFixed(2)}</span>
      </li>`
      )
      .join('');
    els.groceryTotal.textContent = `Grocery subtotal: $${b.grocery_total.toFixed(2)}`;

    els.subs.innerHTML = plan.substitutions.length
      ? plan.substitutions
          .map(
            (s) => `
        <li class="text-sm border-l-2 border-kitchen-sage pl-3">
          <p><strong>${escapeHtml(s.original_item)}</strong> → ${escapeHtml(s.substitute)}</p>
          <p class="text-kitchen-muted mt-0.5">${escapeHtml(s.reason)}${s.estimated_savings ? ` · save ~$${s.estimated_savings.toFixed(2)}` : ''}</p>
        </li>`
          )
          .join('')
      : '<li class="text-sm text-kitchen-muted">No substitutions suggested.</li>';

    if (b.tips && b.tips.length) {
      els.budgetTips.classList.remove('hidden');
      els.tips.innerHTML = b.tips.map((t) => `<li>${escapeHtml(t)}</li>`).join('');
    } else {
      els.budgetTips.classList.add('hidden');
    }
  }

  function setTab(which) {
    const meal = which === 'meal';
    els.viewKitchen.classList.toggle('hidden', meal);
    els.viewMealPlan.classList.toggle('hidden', !meal);
    els.tabKitchen.classList.toggle('bg-white', !meal);
    els.tabKitchen.classList.toggle('shadow-sm', !meal);
    els.tabKitchen.classList.toggle('text-kitchen-muted', meal);
    els.tabMealPlan.classList.toggle('bg-white', meal);
    els.tabMealPlan.classList.toggle('shadow-sm', meal);
    els.tabMealPlan.classList.toggle('text-kitchen-muted', !meal);
  }

  els.tabKitchen.addEventListener('click', () => setTab('kitchen'));
  els.tabMealPlan.addEventListener('click', () => setTab('meal'));

  els.form.addEventListener('submit', async (e) => {
    e.preventDefault();
    lastRequest = buildRequest();
    try {
      els.generate.disabled = true;
      const plan = await request('/generate', { method: 'POST', body: JSON.stringify(lastRequest) });
      renderPlan(plan);
    } catch (err) {
      showError(err.message);
    } finally {
      els.generate.disabled = false;
    }
  });

  els.loadLatest.addEventListener('click', async () => {
    try {
      const record = await request('/latest');
      lastRequest = record.request;
      renderPlan(record.result);
    } catch (err) {
      showError(err.message);
    }
  });

  els.save.addEventListener('click', async () => {
    if (!lastRequest || !currentPlan) {
      showError('Generate a plan first.');
      return;
    }
    try {
      els.save.disabled = true;
      const record = await request('/generate/save', { method: 'POST', body: JSON.stringify(lastRequest) });
      renderPlan(record.result);
      showNotice(`Saved as plan #${record.id}`);
    } catch (err) {
      showError(err.message);
    } finally {
      els.save.disabled = false;
    }
  });

  els.importKitchen.addEventListener('click', async () => {
    if (!currentPlan) {
      showError('Generate a plan first.');
      return;
    }
    try {
      els.importKitchen.disabled = true;
      const res = await request('/import-prep', {
        method: 'POST',
        body: JSON.stringify({ plan: currentPlan, include_cleanup: true }),
      });
      setTab('kitchen');
      if (typeof window.reloadKitchenTodos === 'function') await window.reloadKitchenTodos();
      showNotice(`Added ${res.imported} steps to kitchen list`);
    } catch (err) {
      showError(err.message);
    } finally {
      els.importKitchen.disabled = false;
    }
  });
})();
