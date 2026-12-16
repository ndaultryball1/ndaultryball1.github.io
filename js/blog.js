// Blog page: shows one post at a time, with a menu of every post grouped by
// category.
//
// Each post is its own file in blog/posts/, listed in POST_FILES in
// blog.html. A post file holds one <article> with a data-date (YYYY-MM-DD)
// and a data-category, and an <h2> title. Its address is
// blog.html#<file name without .html>. The post named in the address is
// shown; otherwise the newest.
//
// Browsers will not load the post files for a page opened straight from
// disk, so to preview locally, run  python3 -m http.server  in the site
// folder and open http://localhost:8000/blog.html

const narrowScreen = window.matchMedia('(max-width: 700px)');
const postsContainer = document.querySelector('.posts');
const menu = document.getElementById('blog_menu');

function formatDate(isoDate) {
    return new Date(isoDate + 'T00:00:00Z').toLocaleDateString('en-GB', {
        day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC'
    });
}

async function loadPost(file, order) {
    const response = await fetch('blog/posts/' + file);
    if (!response.ok) {
        throw new Error(`could not load blog/posts/${file} (${response.status})`);
    }
    const template = document.createElement('template');
    template.innerHTML = await response.text();
    const element = template.content.querySelector('article');
    element.classList.add('post');
    return {
        element,
        order,
        id: file.replace(/\.html$/, ''),
        date: element.dataset.date,
        category: element.dataset.category,
        title: element.querySelector('h2').textContent,
    };
}

function showError() {
    const message = document.createElement('p');
    message.textContent = 'Sorry, the blog posts could not be loaded.';
    if (location.protocol === 'file:') {
        message.textContent += ' To preview the blog on your own computer, run'
            + ' "python3 -m http.server" in the site folder and open'
            + ' http://localhost:8000/blog.html';
    }
    postsContainer.appendChild(message);
}

function buildMenu(posts) {
    const menuHeading = document.createElement('h2');
    menuHeading.textContent = 'Posts';
    menu.appendChild(menuHeading);

    // Categories ordered by their newest post, posts newest first
    const categories = [...new Set(posts.map(post => post.category))];
    for (const category of categories) {
        const heading = document.createElement('h3');
        heading.textContent = category;
        const list = document.createElement('ul');
        for (const post of posts.filter(p => p.category === category)) {
            const link = document.createElement('a');
            link.href = '#' + post.id;
            const date = document.createElement('time');
            date.dateTime = post.date;
            date.textContent = formatDate(post.date);
            link.append(post.title, date);
            const item = document.createElement('li');
            item.appendChild(link);
            list.appendChild(item);
            post.link = link;
        }
        menu.append(heading, list);
    }
}

function showPost(posts) {
    const wanted = posts.find(post => post.id === location.hash.slice(1)) || posts[0];
    for (const post of posts) {
        post.element.hidden = post !== wanted;
        if (post === wanted) {
            post.link.setAttribute('aria-current', 'page');
        } else {
            post.link.removeAttribute('aria-current');
        }
    }
    document.title = `${wanted.title} | Blog`;
    return wanted;
}

async function main() {
    if (POST_FILES.length === 0) {
        const message = document.createElement('p');
        message.textContent = 'No posts yet. Check back soon!';
        postsContainer.appendChild(message);
        return;
    }

    const results = await Promise.allSettled(POST_FILES.map(loadPost));
    for (const result of results) {
        if (result.status === 'rejected') {
            console.error('Blog:', result.reason);
        }
    }
    // Newest first; posts with the same date keep their order in POST_FILES
    const posts = results
        .filter(result => result.status === 'fulfilled')
        .map(result => result.value)
        .sort((a, b) => b.date.localeCompare(a.date) || a.order - b.order);

    if (posts.length === 0) {
        showError();
        return;
    }

    for (const post of posts) {
        // Date and category line under the title
        const meta = document.createElement('p');
        meta.className = 'meta';
        meta.textContent = `${formatDate(post.date)} · ${post.category}`;
        post.element.querySelector('h2').after(meta);
        postsContainer.appendChild(post.element);
    }

    buildMenu(posts);
    showPost(posts);

    // Render any LaTeX in the posts (MathJax is loaded in blog.html)
    if (window.MathJax && MathJax.startup) {
        MathJax.startup.promise
            .then(() => MathJax.typesetPromise([postsContainer]))
            .catch(error => console.error('MathJax:', error));
    }

    window.addEventListener('hashchange', () => {
        const post = showPost(posts);
        // On a phone the menu sits above the post, so jump down to the post;
        // otherwise go back to the top of the page.
        if (narrowScreen.matches) {
            post.element.scrollIntoView();
        } else {
            window.scrollTo(0, 0);
        }
    });
}

main();
