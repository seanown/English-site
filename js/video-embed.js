/* Click-to-play YouTube embeds: shows a thumbnail until the visitor asks for the video. */
(function () {
  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.vid-embed');
    if (!b || b.dataset.done) return;
    var id = b.dataset.id;
    if (!/^[\w-]{6,20}$/.test(id || '')) return;
    var f = document.createElement('iframe');
    f.src = 'https://www.youtube-nocookie.com/embed/' + id + '?autoplay=1&rel=0&modestbranding=1';
    f.title = b.getAttribute('aria-label') || 'YouTube video';
    f.allow = 'accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share';
    f.allowFullscreen = true;
    f.loading = 'lazy';
    f.className = 'vid-frame';
    b.dataset.done = '1';
    b.replaceWith(f);
  });
})();
