document.addEventListener("DOMContentLoaded", function() {
  const albumGridCheck = document.getElementById('album-grid');
  if (!albumGridCheck) return;

  // The photo list lives in assets/data/gallery.json (editable in the admin editor).
  // Paths work from any site folder: the real site is at the domain root, a test copy can live in a sub-folder.
  const scriptTag = document.querySelector('script[src*="gallery.js"]');
  const siteBase = scriptTag ? scriptTag.src.split('/assets/js/')[0] : '';
  fetch(siteBase + '/assets/data/gallery.json', { cache: 'no-cache' })
    .then(r => r.json())
    .then(data => initGallery((data.photos || []).map(item => {
      let src = item.src || '';
      if (!/^https?:/.test(src)) src = siteBase + '/' + src.replace(/^\/+/, '');
      return Object.assign({}, item, {
        src: src,
        date: item.date || 'Unknown',
        place: item.place || 'Unknown',
        name: item.name || ''
      });
    })))
    .catch(err => console.error('Gallery data could not be loaded', err));

  function initGallery(galleryData) {

  // Group photos by Event (Album)
  const albums = {};
  galleryData.forEach(item => {
    const albumName = item.event;
    if (!albums[albumName]) {
      albums[albumName] = [];
    }
    albums[albumName].push(item);
  });

  const albumGrid = document.getElementById('album-grid');
  const albumView = document.getElementById('album-view');
  const btnBack = document.getElementById('back-to-albums');
  const albumTitle = document.getElementById('album-title');
  const heroImg = document.getElementById('hero-img');
  const heroCaption = document.getElementById('hero-caption');
  const thumbnailRow = document.getElementById('thumbnail-row');

  // Render the Album Grid
  function renderAlbumGrid() {
    albumGrid.style.display = 'grid';
    albumView.style.display = 'none';
    albumGrid.innerHTML = '';

    // Plain grid of albums, no section headings. Newest first, then by name.
    const dateOf = name => { const d = albums[name][0].date; return d === 'Unknown' ? '' : (d || ''); };
    const names = Object.keys(albums).sort((x, y) => dateOf(y).localeCompare(dateOf(x)) || x.localeCompare(y));

    names.forEach(albumName => {
      const photos = albums[albumName];
      const coverPhoto = photos[0]; // First photo as cover

      const card = document.createElement('div');
      card.className = 'album-card';
      
      let metaParts = [];
      if (coverPhoto.date !== 'Unknown') metaParts.push(coverPhoto.date);
      if (coverPhoto.place !== 'Unknown') metaParts.push(coverPhoto.place);
      
      let metaText = metaParts.join(' • ');
      if (metaText) {
        metaText += ` (${photos.length} photos)`;
      } else {
        metaText = `${photos.length} photos`;
      }

      card.innerHTML = `
        <img src="${coverPhoto.src}" alt="${albumName}" class="album-cover" loading="lazy">
        <div class="album-info">
          <h3 class="album-name">${albumName}</h3>
          <p class="album-meta">${metaText}</p>
        </div>
      `;

      card.addEventListener('click', () => openAlbum(albumName));
      albumGrid.appendChild(card);
    });
  }

  // Open specific album
  function openAlbum(albumName) {
    albumGrid.style.display = 'none';
    albumView.style.display = 'flex';
    albumTitle.textContent = albumName;
    
    const photos = albums[albumName];
    thumbnailRow.innerHTML = '';

    // Function to set Hero Image
    const setHero = (item, thumbEl) => {
      heroImg.src = item.src;
      let caption = item.name;
      
      let metaParts = [];
      if (item.date !== 'Unknown') metaParts.push(item.date);
      if (item.place !== 'Unknown') metaParts.push(item.place);
      if (metaParts.length > 0) {
         let metaStr = metaParts.join(' - ');
         if (caption) {
             caption += ` (${metaStr})`;
         } else {
             caption = metaStr;
         }
      }
      heroCaption.textContent = caption;

      // Update active thumbnail outline
      document.querySelectorAll('.thumbnail-row img').forEach(img => img.classList.remove('active'));
      if (thumbEl) thumbEl.classList.add('active');
    };

    // Render Thumbnails
    photos.forEach((item, index) => {
      const img = document.createElement('img');
      img.src = item.src;
      img.alt = item.name;
      img.loading = 'lazy';
      
      img.addEventListener('click', () => setHero(item, img));
      thumbnailRow.appendChild(img);

      // Set first image as default hero
      if (index === 0) {
        setHero(item, img);
      }
    });
  }

  btnBack.addEventListener('click', renderAlbumGrid);

  // Initialize
  renderAlbumGrid();
  }
});
