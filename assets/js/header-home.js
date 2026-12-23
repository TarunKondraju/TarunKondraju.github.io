/* Make the site name in the top bar a link to the home page. */
(function () {
  function link() {
    var title = document.querySelector('.md-header__title .md-ellipsis');
    var logo = document.querySelector('a.md-header__button.md-logo');
    if (!title || !logo || title.dataset.homeLink) return;
    title.dataset.homeLink = '1';
    title.style.cursor = 'pointer';
    title.addEventListener('click', function () { window.location.href = logo.href; });
  }
  if (window.document$) { window.document$.subscribe(link); } else { document.addEventListener('DOMContentLoaded', link); }
})();
