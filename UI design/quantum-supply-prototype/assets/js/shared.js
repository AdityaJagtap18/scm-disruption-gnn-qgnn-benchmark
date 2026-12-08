/* Shared shell behavior: icons, dropdowns, tabs, drawers, modals, mobile nav. */

const QSC = (() => {
  function initIcons() {
    if (window.lucide) window.lucide.createIcons();
  }

  /* ---------- Generic popover/dropdown toggler ----------
     Usage: <button data-menu-toggle="workspaceMenu">...</button>
            <div class="menu" id="workspaceMenu" data-menu hidden>...</div> */
  function initMenus() {
    document.querySelectorAll('[data-menu-toggle]').forEach((trigger) => {
      const id = trigger.getAttribute('data-menu-toggle');
      const menu = document.getElementById(id);
      if (!menu) return;
      trigger.addEventListener('click', (e) => {
        e.stopPropagation();
        const isOpen = !menu.hidden;
        closeAllMenus();
        if (!isOpen) {
          positionMenu(trigger, menu);
          menu.hidden = false;
        }
      });
    });
    document.addEventListener('click', (e) => {
      if (!e.target.closest('[data-menu]')) closeAllMenus();
    });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape') closeAllMenus();
    });
  }

  function positionMenu(trigger, menu) {
    const r = trigger.getBoundingClientRect();
    menu.style.position = 'fixed';
    menu.style.top = (r.bottom + 6) + 'px';
    const align = menu.getAttribute('data-align') || 'left';
    if (align === 'right') {
      menu.style.left = 'auto';
      menu.style.right = Math.max(8, window.innerWidth - r.right) + 'px';
    } else {
      menu.style.left = r.left + 'px';
      menu.style.right = 'auto';
    }
  }

  function closeAllMenus() {
    document.querySelectorAll('[data-menu]').forEach((m) => (m.hidden = true));
  }

  /* ---------- Tabs ----------
     Usage: <div class="tabs" data-tabs>
              <div class="tab active" data-tab-target="panelA">A</div>
              <div class="tab" data-tab-target="panelB">B</div>
            </div>
            <div data-tab-panel="panelA">...</div>
            <div data-tab-panel="panelB" hidden>...</div> */
  function initTabs() {
    document.querySelectorAll('[data-tabs]').forEach((group) => {
      const tabs = group.querySelectorAll('.tab');
      tabs.forEach((tab) => {
        tab.addEventListener('click', () => {
          const target = tab.getAttribute('data-tab-target');
          tabs.forEach((t) => t.classList.remove('active'));
          tab.classList.add('active');
          const scope = group.getAttribute('data-tabs-scope');
          const root = scope ? document.getElementById(scope) : document;
          root.querySelectorAll('[data-tab-panel]').forEach((p) => {
            p.hidden = p.getAttribute('data-tab-panel') !== target;
          });
          window.dispatchEvent(new CustomEvent('qsc:tab-change', { detail: { group: group.id, target } }));
        });
      });
    });
  }

  /* ---------- Segmented control ---------- */
  function initSegmented() {
    document.querySelectorAll('.segmented').forEach((seg) => {
      seg.querySelectorAll('button').forEach((btn) => {
        btn.addEventListener('click', () => {
          seg.querySelectorAll('button').forEach((b) => b.classList.remove('active'));
          btn.classList.add('active');
          const target = btn.getAttribute('data-seg-target');
          if (target) {
            window.dispatchEvent(new CustomEvent('qsc:segment-change', { detail: { group: seg.id, target, value: btn.getAttribute('data-seg-value') } }));
          }
        });
      });
    });
  }

  /* ---------- Drawers ---------- */
  function openDrawer(id) {
    const d = document.getElementById(id);
    if (d) d.classList.add('open');
  }
  function closeDrawer(id) {
    const d = document.getElementById(id);
    if (d) d.classList.remove('open');
  }
  function initDrawers() {
    document.querySelectorAll('[data-drawer-open]').forEach((btn) => {
      btn.addEventListener('click', () => openDrawer(btn.getAttribute('data-drawer-open')));
    });
    document.querySelectorAll('[data-drawer-close]').forEach((btn) => {
      btn.addEventListener('click', () => closeDrawer(btn.getAttribute('data-drawer-close')));
    });
  }

  /* ---------- Modals ---------- */
  function openModal(id) {
    const o = document.getElementById(id);
    if (o) o.classList.add('open');
  }
  function closeModal(id) {
    const o = document.getElementById(id);
    if (o) o.classList.remove('open');
  }
  function initModals() {
    document.querySelectorAll('[data-modal-open]').forEach((btn) => {
      btn.addEventListener('click', () => openModal(btn.getAttribute('data-modal-open')));
    });
    document.querySelectorAll('[data-modal-close]').forEach((btn) => {
      btn.addEventListener('click', () => closeModal(btn.getAttribute('data-modal-close')));
    });
    document.querySelectorAll('.overlay').forEach((ov) => {
      ov.addEventListener('click', (e) => { if (e.target === ov) ov.classList.remove('open'); });
    });
  }

  /* ---------- Mobile sidebar ---------- */
  function initMobileNav() {
    const toggle = document.querySelector('[data-sidebar-toggle]');
    const sidebar = document.querySelector('.shell-sidebar');
    if (toggle && sidebar) {
      toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    }
  }

  /* ---------- Stepper (+/- numeric inputs) ----------
     <div class="stepper" data-stepper data-min="1" data-max="20" data-value="6" data-step="1">
       <button data-step-down>-</button><span class="stepper-value"></span><button data-step-up>+</button>
     </div> */
  function initSteppers() {
    document.querySelectorAll('[data-stepper]').forEach((el) => {
      const min = parseFloat(el.getAttribute('data-min') ?? '-Infinity');
      const max = parseFloat(el.getAttribute('data-max') ?? 'Infinity');
      const step = parseFloat(el.getAttribute('data-step') ?? '1');
      let value = parseFloat(el.getAttribute('data-value') ?? '0');
      const valueEl = el.querySelector('.stepper-value');
      const render = () => {
        valueEl.textContent = value;
        el.setAttribute('data-value', value);
        window.dispatchEvent(new CustomEvent('qsc:stepper-change', { detail: { id: el.id, value } }));
      };
      el.querySelector('[data-step-down]')?.addEventListener('click', () => { value = Math.max(min, value - step); render(); });
      el.querySelector('[data-step-up]')?.addEventListener('click', () => { value = Math.min(max, value + step); render(); });
      render();
    });
  }

  /* ---------- Notifications panel demo data toggler ---------- */
  function initNotifBadge() {
    document.querySelectorAll('[data-notif-clear]').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.notif-dot').forEach((d) => (d.style.display = 'none'));
      });
    });
  }

  function init() {
    initIcons();
    initMenus();
    initTabs();
    initSegmented();
    initDrawers();
    initModals();
    initMobileNav();
    initSteppers();
    initNotifBadge();
    markActiveSidebarItem();
  }

  function markActiveSidebarItem() {
    const current = document.body.getAttribute('data-page');
    if (!current) return;
    document.querySelectorAll('.sidebar-item[data-page]').forEach((item) => {
      item.classList.toggle('active', item.getAttribute('data-page') === current);
    });
  }

  document.addEventListener('DOMContentLoaded', init);

  return { openDrawer, closeDrawer, openModal, closeModal, closeAllMenus, initIcons };
})();
