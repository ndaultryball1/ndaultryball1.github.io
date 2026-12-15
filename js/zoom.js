// Click a figure link with class="zoom" to see the image enlarged.
// Click again anywhere, or press Escape, to close it.
// Without JavaScript the link still opens the image on its own.

const viewer = document.createElement('dialog');
viewer.className = 'zoom_viewer';
const viewerImage = document.createElement('img');
viewer.appendChild(viewerImage);
document.body.appendChild(viewer);

viewer.addEventListener('click', () => viewer.close());

document.querySelectorAll('a.zoom').forEach(link => {
    link.addEventListener('click', event => {
        event.preventDefault();
        const thumbnail = link.querySelector('img');
        viewerImage.src = link.href;
        viewerImage.alt = thumbnail ? thumbnail.alt : '';
        viewer.showModal();
    });
});
