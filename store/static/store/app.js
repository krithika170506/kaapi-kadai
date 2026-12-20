// Add to cart without a page reload. If JS is off, the forms still post normally.
(function () {
  const toast = document.getElementById('toast');
  const badge = document.getElementById('cart-count');
  let timer;

  function showToast(text, isError) {
    toast.textContent = text;
    toast.className = 'toast' + (isError ? ' error' : '');
    toast.hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => { toast.hidden = true; }, 2600);
  }

  function setCount(n) {
    badge.textContent = n;
    badge.hidden = !n;
  }

  document.querySelectorAll('form.js-add').forEach((form) => {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const btn = form.querySelector('button');
      btn.disabled = true;
      try {
        const res = await fetch(form.action, {
          method: 'POST',
          body: new FormData(form),            // includes the CSRF token
          headers: { 'X-Requested-With': 'fetch' },
          credentials: 'same-origin',
        });
        const data = await res.json();
        if (typeof data.count === 'number') setCount(data.count);
        showToast(data.message, !data.ok);
      } catch (err) {
        form.submit();                         // fall back to a normal post
      } finally {
        btn.disabled = false;
      }
    });
  });
})();
