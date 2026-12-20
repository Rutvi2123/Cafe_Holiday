document.addEventListener('DOMContentLoaded', () => {
  // Never leave a broken or missing food photo as an empty image box.
  document.querySelectorAll('img').forEach((img) => {
    img.addEventListener('error', () => {
      if (img.dataset.fallbackApplied) return;
      img.dataset.fallbackApplied = 'true';
      img.src = '/static/images/food-placeholder.svg';
    });
  });
  const toggle = document.querySelector('.nav-toggle');
  const nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', () => {
      const open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', String(open));
    });
  }
  document.querySelectorAll('.flash-close').forEach((button) => {
    button.addEventListener('click', () => button.closest('.flash')?.remove());
  });
  document.querySelectorAll('.edit-menu-item').forEach((button) => {
    button.addEventListener('click', () => {
      const fields = {
        'item-id': button.dataset.id,
        'item-name': button.dataset.name,
        'item-category': button.dataset.category,
        'item-price': button.dataset.price,
        'item-description': button.dataset.description,
        'item-image': button.dataset.image,
      };
      Object.entries(fields).forEach(([id, value]) => {
        const element = document.getElementById(id);
        if (element) element.value = value ?? '';
      });
      const available = document.getElementById('item-available');
      if (available) available.checked = button.dataset.available === '1';
      document.querySelector('.admin-form')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    });
  });
});
